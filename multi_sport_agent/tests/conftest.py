import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# isolate tests from the user's real data / database
_TMP = tempfile.mkdtemp(prefix="msa_test_")
os.environ.setdefault("MSA_DATA_DIR", _TMP)
os.environ.setdefault("MSA_REPORTS_DIR", os.path.join(_TMP, "reports"))


def make_football_league(n_teams=12, seasons=("2223", "2324", "2425"), seed=0, league="TST"):
    """Double round-robin seasons with known attack/defence strengths."""
    rng = np.random.default_rng(seed)
    teams = [f"Team{i:02d}" for i in range(n_teams)]
    att = rng.normal(0, 0.3, n_teams)
    de = rng.normal(0, 0.3, n_teams)
    rows = []
    start = pd.Timestamp("2022-08-06", tz="UTC")
    for si, s in enumerate(seasons):
        day = start + pd.Timedelta(days=365 * si)
        fixtures = [(h, a) for h in range(n_teams) for a in range(n_teams) if h != a]
        rng.shuffle(fixtures)
        for k, (h, a) in enumerate(fixtures):
            d = day + pd.Timedelta(days=3 * (k // (n_teams // 2)), hours=15)
            lh = np.exp(0.2 + 0.25 + att[h] - de[a])
            la = np.exp(0.2 + att[a] - de[h])
            h1, a1 = rng.poisson(lh * 0.45), rng.poisson(la * 0.45)
            h2, a2 = rng.poisson(lh * 0.55), rng.poisson(la * 0.55)
            hs = rng.poisson(lh * 9) + h1 + h2
            as_ = rng.poisson(la * 9) + a1 + a2
            hst = min(hs, rng.poisson(lh * 3) + h1 + h2)
            ast = min(as_, rng.poisson(la * 3) + a1 + a2)
            fair = np.array([0.45, 0.27, 0.28])
            rows.append({
                "match_id": f"{league}-{s}-{k}", "league": league, "season": s, "date": d,
                "home": teams[h], "away": teams[a], "neutral": False, "status": "final",
                "fthg": float(h1 + h2), "ftag": float(a1 + a2), "hthg": float(h1), "htag": float(a1),
                "hs": float(hs), "as_": float(as_), "hst": float(hst), "ast": float(ast),
                "hxg": np.nan, "axg": np.nan, "hposs": np.nan, "aposs": np.nan,
                "odds_h": 1 / fair[0] * 0.95, "odds_d": 1 / fair[1] * 0.95, "odds_a": 1 / fair[2] * 0.95,
                "close_h": 1 / fair[0] * 0.95, "close_d": 1 / fair[1] * 0.95, "close_a": 1 / fair[2] * 0.95,
                "odds_o25": 1.9, "odds_u25": 1.9, "close_o25": 1.9, "close_u25": 1.9,
                "source": "synthetic", "source_url": "synthetic://", "retrieved_at": "2025-01-01T00:00:00+00:00",
            })
    from src.data_collection.schema import FOOTBALL_COLUMNS, conform
    return conform(pd.DataFrame(rows), FOOTBALL_COLUMNS), dict(zip(teams, att)), dict(zip(teams, de))


def make_basketball_league(n_teams=10, n_days=400, seed=1, league="NBA"):
    rng = np.random.default_rng(seed)
    teams = [f"Club{i:02d}" for i in range(n_teams)]
    strength = dict(zip(teams, rng.normal(0, 5, n_teams)))
    rows = []
    start = pd.Timestamp("2024-10-22T00:00Z")
    gid = 0
    for d in range(n_days):
        if d % 365 > 200:  # off-season gap
            continue
        order = rng.permutation(n_teams)
        for i in range(0, n_teams - 1, 2):
            h, a = teams[order[i]], teams[order[i + 1]]
            margin = strength[h] - strength[a] + 3 + rng.normal(0, 12)
            total = 225 + rng.normal(0, 18)
            hp, ap = round((total + margin) / 2), round((total - margin) / 2)
            if hp == ap:
                hp += 1
            q = rng.dirichlet([20] * 4)
            hq = np.round(hp * q)
            aq = np.round(ap * rng.dirichlet([20] * 4))
            hq[-1] += hp - hq.sum()
            aq[-1] += ap - aq.sum()
            rows.append({
                "game_id": f"g{gid}", "league": league, "season": "2024-25" if d < 365 else "2025-26",
                "date": start + pd.Timedelta(days=d, hours=1), "home": h, "away": a, "home_id": h, "away_id": a,
                "neutral": False, "status": "final", "home_pts": float(hp), "away_pts": float(ap), "periods": 4,
                **{f"home_q{k + 1}": float(hq[k]) for k in range(4)}, **{f"away_q{k + 1}": float(aq[k]) for k in range(4)},
                "home_h1": float(hq[0] + hq[1]), "away_h1": float(aq[0] + aq[1]),
                "home_fga": 88.0 + rng.normal(0, 4), "away_fga": 88.0 + rng.normal(0, 4),
                "home_fta": 22.0, "away_fta": 22.0, "home_fgm": 41.0, "away_fgm": 41.0, "home_ftm": 17.0, "away_ftm": 17.0,
                "home_3pa": 35.0, "away_3pa": 35.0, "home_3pm": 13.0, "away_3pm": 13.0, "home_reb": 44.0, "away_reb": 44.0,
                "home_ast": 25.0, "away_ast": 25.0, "source": "synthetic", "source_url": "synthetic://",
                "retrieved_at": "2025-01-01T00:00:00+00:00",
            })
            gid += 1
    from src.data_collection.schema import BASKETBALL_COLUMNS, conform
    return conform(pd.DataFrame(rows), BASKETBALL_COLUMNS), strength


@pytest.fixture(scope="session")
def football_league():
    return make_football_league()


@pytest.fixture(scope="session")
def basketball_league():
    return make_basketball_league()
