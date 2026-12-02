import numpy as np
import pandas as pd

import config
from src.common import metrics as M
from src.common.ensemble import Ensemble, weights_from_scores
from src.common.probability_calibration import BinaryCalibrator, MarketCalibrators
from src.common.types import ModelOutput


def test_metrics_basic():
    p = np.array([0.8, 0.3, 0.6])
    y = np.array([1, 0, 0])
    assert abs(M.brier(p, y) - np.mean((p - y) ** 2)) < 1e-12
    assert M.log_loss([0.5] * 4, [1, 0, 1, 0]) == np.log(2)
    fair = M.devig(np.array([[2.0, 3.5, 4.0]]))
    assert abs(fair.sum() - 1) < 1e-12
    r = M.betting_returns([0.6, 0.6], [1, 0], [2.0, 2.0], 0.02, [1.9, 2.1])
    assert r["bets"] == 2 and abs(r["profit"]) < 1e-12
    assert M.betting_returns([0.4], [1], [2.0])["bets"] == 0


def test_calibration_table_and_ece():
    rng = np.random.default_rng(0)
    p = rng.uniform(0, 1, 5000)
    y = (rng.uniform(0, 1, 5000) < p).astype(float)
    assert M.ece(p, y) < 0.03
    t = M.calibration_table(p, y)
    assert (t["n"] > 0).all()


def test_ensemble_family_voting_and_neff():
    ens = Ensemble(config.FOOTBALL_MODEL_FAMILIES)
    outs = [ModelOutput("poisson", "goal-rate", {"1X2:home": 0.6, "1X2:draw": 0.25, "1X2:away": 0.15}),
            ModelOutput("dixon_coles", "goal-rate", {"1X2:home": 0.6, "1X2:draw": 0.25, "1X2:away": 0.15}),
            ModelOutput("elo", "rating", {"1X2:home": 0.4, "1X2:draw": 0.3, "1X2:away": 0.3})]
    c = ens.combine(outs)
    # two goal-rate models count as ONE family vote -> 0.5, not 0.533
    assert abs(c["1X2:home"].probability - 0.5) < 1e-9
    assert c["1X2:home"].n_families == 2
    assert 1.0 < c["1X2:home"].n_eff < 2.0   # three models but far fewer independent ones
    assert abs(sum(c[k].probability for k in ("1X2:home", "1X2:draw", "1X2:away")) - 1) < 1e-9
    assert ens.n_eff(["poisson", "dixon_coles"]) < ens.n_eff(["poisson", "elo"])


def test_weights_from_scores():
    w = weights_from_scores({"a": 0.60, "b": 0.62})
    assert w["a"] > w["b"] and abs(sum(w.values()) - 2) < 1e-9


def test_calibrator_selection_rejects_useless_calibration():
    rng = np.random.default_rng(1)
    p = rng.uniform(0.2, 0.8, 2000)
    y = (rng.uniform(0, 1, 2000) < p).astype(float)  # already calibrated
    df = pd.DataFrame({"market": "X", "prob": p, "outcome": y, "date": pd.date_range("2020", periods=2000, freq="D")})
    mc = MarketCalibrators().fit(df)
    assert "X" not in mc.calibrators or mc.diagnostics["X"]["kept"]
    # strongly over-confident forecasts SHOULD be corrected
    p2 = np.clip(0.5 + (p - 0.5) * 2.5, 0.01, 0.99)
    df2 = df.assign(prob=p2, market="Y")
    mc2 = MarketCalibrators().fit(df2)
    assert "Y" in mc2.calibrators
    fixed, done = mc2.apply("Y", 0.95)
    assert done and fixed < 0.9


def test_binary_calibrator_needs_samples():
    c = BinaryCalibrator().fit([0.6] * 50, [1] * 25 + [0] * 25)
    assert not c.fitted
    assert c.transform([0.7])[0] == 0.7
