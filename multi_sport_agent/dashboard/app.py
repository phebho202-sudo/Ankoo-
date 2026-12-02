"""Streamlit dashboard for the Multi-Sport Prediction Agent.

Run with:  streamlit run dashboard/app.py   (or: python main.py dashboard)
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

import config  # noqa: E402
from src.common.opportunities import find_opportunities  # noqa: E402
from src.common.types import MatchPrediction  # noqa: E402

st.set_page_config(page_title="Multi-Sport Prediction Agent", page_icon="📊", layout="wide")

PAGES = ["Overview", "Football predictions", "Basketball predictions", "Best opportunities", "Match research",
         "Player statistics", "Model comparison", "Backtesting", "Historical predictions", "Performance tracking",
         "Settings"]
DISCLAIMER = ("Probabilities are model estimates, not guarantees. Backtests show the models roughly match — and on some "
              "markets trail — bookmaker prices. Bet responsibly.")


# ----------------------------------------------------------------------------
# data loading helpers
# ----------------------------------------------------------------------------
def analysis_dates() -> list[str]:
    if not config.ANALYSES_DIR.exists():
        return []
    return sorted([p.name for p in config.ANALYSES_DIR.iterdir() if p.is_dir() and any(p.glob("*.json"))], reverse=True)


@st.cache_data(ttl=120)
def load_day(day: str) -> list[dict]:
    out = []
    for f in sorted((config.ANALYSES_DIR / day).glob("*.json")):
        try:
            out.append(json.loads(f.read_text()))
        except json.JSONDecodeError:
            continue
    return out


def as_predictions(rows: list[dict]) -> list[MatchPrediction]:
    fields = MatchPrediction.__dataclass_fields__
    return [MatchPrediction(**{k: v for k, v in r.items() if k in fields}) for r in rows]


@st.cache_data(ttl=60)
def load_report(day: str) -> dict | None:
    p = config.REPORTS_DIR / day / "report.json"
    return json.loads(p.read_text()) if p.exists() else None


@st.cache_data(ttl=60)
def load_db_predictions() -> pd.DataFrame:
    try:
        from src.common import performance_tracker as PT
        return PT.load_predictions(include_superseded=True)
    except Exception as exc:  # database not created yet
        st.warning(f"Prediction database unavailable: {exc}")
        return pd.DataFrame()


def backtest_runs() -> list[str]:
    d = config.REPORTS_DIR / "backtests"
    return sorted([p.name.replace("_info.json", "") for p in d.glob("*_info.json")]) if d.exists() else []


def describe(sport, mk, h, a):
    from src.research.agent import describe as D
    return D(sport, mk, h, a)


def pct(x) -> str:
    return "–" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{100 * x:.1f}%"


def thresholds() -> config.OpportunityThresholds:
    if "th" not in st.session_state:
        st.session_state.th = config.OpportunityThresholds()
    return st.session_state.th


def freshness_badge(iso: str | None) -> str:
    if not iso:
        return "unknown"
    h = (datetime.now(timezone.utc) - pd.Timestamp(iso)).total_seconds() / 3600
    return f"{h:.1f} h old" if h < 48 else f"{h / 24:.1f} days old"


# ----------------------------------------------------------------------------
# sidebar
# ----------------------------------------------------------------------------
st.sidebar.title("📊 Prediction Agent")
page = st.sidebar.radio("Section", PAGES, key="page")
dates = analysis_dates()
day = st.sidebar.selectbox("Analysis date", dates, index=0, key="day") if dates else None
st.sidebar.caption(DISCLAIMER)

rows = load_day(day) if day else []
preds = as_predictions(rows)


def no_data():
    st.info("No analyses yet. Run a scan first: `python main.py scan --date today` "
            "or use **Settings → Run a scan**.")


def match_label(p: MatchPrediction) -> str:
    return f"{p.start_time[11:16]} · {p.league} · {p.home} v {p.away}"


# ----------------------------------------------------------------------------
# pages
# ----------------------------------------------------------------------------
def page_overview():
    st.title("Overview")
    st.caption(DISCLAIMER)
    if not preds:
        no_data()
        return
    rep = load_report(day) or {}
    fb = [p for p in preds if p.sport == "football"]
    bb = [p for p in preds if p.sport == "basketball"]
    opps = find_opportunities(preds, thresholds(), describe=describe)
    c = st.columns(5)
    c[0].metric("Football fixtures", len(fb))
    c[1].metric("Basketball games", len(bb))
    c[2].metric("Opportunities", len(opps))
    c[3].metric("Avg data quality", pct(np.mean([p.data_quality.get("score", 0) for p in preds])))
    c[4].metric("Generated", (rep.get("finished_at") or "")[:16].replace("T", " "))
    st.subheader("Top opportunities")
    if opps:
        st.dataframe(opp_frame(opps[:10]), hide_index=True, width="stretch")
    else:
        st.success("No prediction met the reliability filters for this date – none is forced.")
    db = load_db_predictions()
    if not db.empty:
        st.subheader("Live tracking snapshot")
        settled = db[(db["status"] == "settled") & ~db["superseded"]]
        c = st.columns(4)
        c[0].metric("Stored predictions", len(db))
        c[1].metric("Settled", len(settled))
        if len(settled):
            c[2].metric("Brier (settled)", f"{np.mean((settled['probability'] - settled['outcome']) ** 2):.4f}")
            o = settled[settled["is_opportunity"]]
            c[3].metric("Opportunity hit rate", pct(o["outcome"].mean()) if len(o) else "–", f"n={len(o)}")
    with st.expander("Data limitations reported by the agent"):
        for l in rep.get("limitations", []):
            st.write("•", l)
    with st.expander("Agent log"):
        for s in rep.get("steps", []):
            st.write(f"`{s['time'][11:19]}` **{s['step']}** {s['detail']}")


def opp_frame(opps) -> pd.DataFrame:
    return pd.DataFrame([{
        "Kick-off (UTC)": o.start_time[:16].replace("T", " "), "Sport": o.sport, "League": o.league,
        "Match": f"{o.home} v {o.away}", "Selection": o.description, "Probability": round(o.probability, 3),
        "90% interval": f"{pct(o.interval[0])}–{pct(o.interval[1])}" if o.interval and o.interval[0] is not None else "",
        "Category": o.category, "Reliability": o.reliability_score, "Data quality": round(o.data_quality, 2),
        "Family SD": None if o.family_sd is None else round(o.family_sd, 3), "Eff. models": round(o.n_eff, 2),
        "Odds": o.odds, "Edge": None if o.edge is None else round(o.edge, 3), "Backtest": o.backtest_support,
        "Warnings": " | ".join(o.warnings),
    } for o in opps])


def page_sport(sport: str):
    st.title(f"{sport.title()} predictions")
    ps = [p for p in preds if p.sport == sport]
    if not ps:
        no_data() if not preds else st.info(f"No {sport} fixtures analysed for {day}.")
        return
    leagues = sorted({p.league for p in ps})
    sel = st.multiselect("Leagues", leagues, default=leagues)
    ps = [p for p in ps if p.league in sel]
    recs = []
    for p in sorted(ps, key=lambda x: x.start_time):
        c, e = p.consensus, p.expected
        g = lambda k: c.get(k, {}).get("probability")
        if sport == "football":
            recs.append({"Kick-off": p.start_time[:16].replace("T", " "), "League": p.league, "Home": p.home, "Away": p.away,
                         "xG home": round(e.get("goals_home", np.nan), 2), "xG away": round(e.get("goals_away", np.nan), 2),
                         "Likely score": e.get("most_likely_score"), "Home": pct(g("1X2:home")), "Draw": pct(g("1X2:draw")),
                         "Away win": pct(g("1X2:away")), "Over 2.5": pct(g("OU:over_2.5")), "BTTS": pct(g("BTTS:yes")),
                         "HT draw": pct(g("HT:draw")), "Data quality": pct(p.data_quality.get("score"))})
        else:
            recs.append({"Tip-off": p.start_time[:16].replace("T", " "), "League": p.league, "Home": p.home, "Away": p.away,
                         "Proj. home": round(e.get("home_pts", np.nan), 1), "Proj. away": round(e.get("away_pts", np.nan), 1),
                         "Margin": round(e.get("margin", np.nan), 1), "Total": round(e.get("total", np.nan), 1),
                         "Home win": pct(g("ML:home")), "1H home": pct(g("1H_ML:home")),
                         "Data quality": pct(p.data_quality.get("score"))})
    df = pd.DataFrame(recs)
    df = df.loc[:, ~df.columns.duplicated()]
    st.dataframe(df, hide_index=True, width="stretch")
    st.caption("Open **Match research** for the full analysis of any game.")


def page_opportunities():
    st.title("Best opportunities")
    st.caption("Categories are filtering bands, not guarantees. Warnings appear when the backtest does not support a label.")
    if not preds:
        no_data()
        return
    th = thresholds()
    c = st.columns(5)
    th.minimum = c[0].slider("Min probability", 0.5, 0.95, float(th.minimum), 0.01)
    th.min_data_quality = c[1].slider("Min data quality", 0.0, 1.0, float(th.min_data_quality), 0.05)
    th.max_model_disagreement = c[2].slider("Max family disagreement", 0.02, 0.3, float(th.max_model_disagreement), 0.01)
    min_rel = c[3].slider("Min reliability score", 0, 100, 0, 5)
    th.max_per_match = c[4].number_input("Max per match", 1, 10, int(th.max_per_match))
    th.require_backtest = not st.checkbox("Include leagues without a backtest (labels unverified)", value=not th.require_backtest)
    sports = st.multiselect("Sport", ["football", "basketball"], default=["football", "basketball"])
    groups = sorted({k.split(":")[0] for p in preds for k in p.consensus})
    mk = st.multiselect("Market groups (empty = all validated)", groups)
    leagues = sorted({p.league for p in preds})
    lg = st.multiselect("Leagues", leagues, default=leagues)
    ps = [p for p in preds if p.sport in sports and p.league in lg]
    opps = find_opportunities(ps, th, mk or None, min_rel, describe=describe)
    cat = st.multiselect("Category", ["very-high-probability (85%+)", "high-probability (75-85%)", "preferred (65-75%)", "minimum (60-65%)"],
                         default=["very-high-probability (85%+)", "high-probability (75-85%)", "preferred (65-75%)", "minimum (60-65%)"])
    opps = [o for o in opps if o.category in cat]
    if not opps:
        st.success("No prediction meets these filters. Nothing is forced.")
        return
    st.dataframe(opp_frame(opps), hide_index=True, width="stretch")
    st.download_button("Download CSV", opp_frame(opps).to_csv(index=False), f"opportunities_{day}.csv", "text/csv")
    with st.expander("How the reliability score is built"):
        st.write("Weighted: probability 20%, backtest evidence for this market & band 20%, data quality 15%, agreement "
                 "between model families 15%, specificity vs the league base rate 15%, injury certainty 10%, interval "
                 "width 5%; +5 if the price shows ≥2% edge, −10 if bookmakers are clearly more pessimistic, −15 if the "
                 "backtest contradicts the label.")


def page_match():
    st.title("Detailed match research")
    if not preds:
        no_data()
        return
    labels = {match_label(p): p for p in sorted(preds, key=lambda x: (x.sport, x.start_time))}
    default = st.session_state.get("match_sel")
    key = st.selectbox("Match", list(labels), index=list(labels).index(default) if default in labels else 0)
    st.session_state.match_sel = key
    p = labels[key]
    st.subheader(f"{p.home} v {p.away}")
    st.caption(f"{p.sport} · {p.league} · {p.start_time} · generated {p.generated_at[:16]} UTC · model v{p.model_version}")
    e = p.expected
    c = st.columns(5)
    if p.sport == "football" and e:
        c[0].metric("Expected goals", f"{e['goals_home']:.2f} – {e['goals_away']:.2f}")
        c[1].metric("Most likely score", e["most_likely_score"], pct(e["most_likely_score_prob"]))
    elif e:
        c[0].metric("Projected score", f"{e['home_pts']:.0f} – {e['away_pts']:.0f}")
        c[1].metric("Margin / total", f"{e['margin']:+.1f} / {e['total']:.1f}")
    c[2].metric("Data quality", pct(p.data_quality.get("score")))
    n_av = sum(1 for o in p.model_outputs if o["available"] and o["model"] != "monte_carlo")
    c[3].metric("Models available", n_av)
    c[4].metric("Injury uncertainty", pct(p.research.get("injury_uncertainty")) if p.research else "–")
    tabs = st.tabs(["Probabilities", "Model agreement", "Team statistics", "Head-to-head & table", "Team news",
                    "Data quality & notes"] + (["Score matrix"] if p.sport == "football" else []))
    with tabs[0]:
        groups = sorted({k.split(":")[0] for k in p.consensus})
        g = st.selectbox("Market group", groups, index=groups.index("1X2") if "1X2" in groups else (groups.index("ML") if "ML" in groups else 0))
        rows = []
        for k, c_ in p.consensus.items():
            if k.split(":")[0] != g:
                continue
            iv = c_.get("interval")
            rows.append({"Market": describe(p.sport, k, p.home, p.away), "Probability": round(c_["probability"], 4),
                         "Raw (uncalibrated)": round(c_.get("raw_probability", c_["probability"]), 4),
                         "Calibrated": c_.get("calibrated", False),
                         "90% interval": f"{pct(iv[0])}–{pct(iv[1])}" if iv and iv[0] is not None else "",
                         "Fair odds": round(1 / c_["probability"], 2) if c_["probability"] > 0 else None,
                         "Market odds": p.market_prices.get(k), "Family SD": c_.get("family_sd"), "Eff. models": c_.get("n_eff"),
                         **{f"{m}": round(v, 3) for m, v in c_["model_probs"].items()}})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    with tabs[1]:
        key_m = [k for k in ("1X2:home", "1X2:draw", "1X2:away", "OU:over_2.5", "BTTS:yes", "ML:home") if k in p.consensus]
        key_m += [k for k in p.consensus if k.startswith(("SPREAD:home", "TOTAL:over"))][:3]
        recs = [{"market": k, "model": m, "probability": v} for k in key_m for m, v in p.consensus[k]["model_probs"].items()]
        mc = next((o for o in p.model_outputs if o["model"] == "monte_carlo"), None)
        if mc:
            recs += [{"market": k, "model": "monte_carlo (derived)", "probability": mc["markets"][k]} for k in key_m if k in mc["markets"]]
        if recs:
            fig = px.bar(pd.DataFrame(recs), x="market", y="probability", color="model", barmode="group", height=420)
            fig.update_layout(yaxis_tickformat=".0%")
            st.plotly_chart(fig, width="stretch")
        st.write("**Effective number of independent models** accounts for correlation (models in the same family "
                 "share inputs). Agreement among correlated models is not independent confirmation.")
        st.dataframe(pd.DataFrame([{"market": k, "consensus": round(p.consensus[k]["probability"], 3),
                                    "families": p.consensus[k]["n_families"], "family SD": p.consensus[k]["family_sd"],
                                    "range across models": p.consensus[k]["model_range"], "effective models": p.consensus[k]["n_eff"]}
                                   for k in key_m]), hide_index=True)
        summ_file = config.REPORTS_DIR / "backtests" / f"{p.sport}_{p.league}_summary.csv"
        if summ_file.exists():
            hist = pd.read_csv(summ_file)
            hm = st.selectbox("Historical accuracy for market", key_m, key="hist_mk") if key_m else None
            h = hist[hist["market"] == hm].sort_values("brier") if hm else pd.DataFrame()
            if not h.empty:
                st.write(f"**Backtest record (TEST period) – {hm}** · lower Brier/log loss is better")
                st.dataframe(h[["model", "n", "brier", "log_loss", "accuracy", "ece", "mean_pred", "hit_rate"]],
                             hide_index=True, width="stretch")
        else:
            st.info(f"No backtest for {p.sport} {p.league} yet – historical accuracy unavailable.")
        with st.expander("Model notes"):
            for o in p.model_outputs:
                st.write(f"**{o['model']}** ({o['family']}) – {'available' if o['available'] else 'NOT available'}: {'; '.join(o['notes'])}")
                if o.get("expected"):
                    st.json({k: (round(v, 3) if isinstance(v, float) else v) for k, v in o["expected"].items()}, expanded=False)
    with tabs[2]:
        r = p.research or {}
        for side in ("home", "away"):
            t = r.get("teams", {}).get(side)
            if not t:
                continue
            st.markdown(f"#### {t['name']}")
            recs = []
            for w in (5, 10, 15):
                blk = t.get(f"last_{w}")
                if not blk:
                    continue
                for stat, v in blk.items():
                    recs.append({"window": f"last {w}", "stat": stat, "value": v.get("value"), "source": v.get("source"),
                                 "retrieved": (v.get("retrieved_at") or "")[:16], "freshness": freshness_badge(v.get("retrieved_at")),
                                 "note": v.get("note", "")})
            if recs:
                df = pd.DataFrame(recs)
                wide = df.pivot_table(index="stat", columns="window", values="value", aggfunc="first")
                st.dataframe(wide, width="stretch")
                st.caption(f"Source: {df['source'].dropna().iloc[0] if df['source'].notna().any() else 'n/a'} · "
                           f"retrieved {df['retrieved'].iloc[0]} UTC ({df['freshness'].iloc[0]})")
            extras = {k: v for k, v in t.items() if not k.startswith("last_") and k not in ("name",)}
            if extras:
                st.json(extras, expanded=False)
    with tabs[3]:
        r = p.research or {}
        st.write("**Head-to-head (most recent last)**")
        st.dataframe(pd.DataFrame(r.get("head_to_head", [])), hide_index=True)
        if r.get("standings"):
            st.write("**League position (computed from results)**")
            st.json(r["standings"])
        if r.get("standings_table"):
            with st.expander("Full table"):
                st.dataframe(pd.DataFrame(r["standings_table"]), hide_index=True)
    with tabs[4]:
        r = p.research or {}
        if p.sport == "basketball":
            for side in ("home", "away"):
                inj = (r.get("injuries") or {}).get(side)
                st.write(f"**{getattr(p, side)} injuries** – "
                         + (f"source {inj['source']}, retrieved {inj['retrieved_at'][:16]} UTC" if inj else "not available"))
                if inj and inj["players"]:
                    st.dataframe(pd.DataFrame(inj["players"]), hide_index=True)
                elif inj:
                    st.write("No players listed.")
        else:
            for k in ("injuries", "lineups", "formations", "weather"):
                st.write(f"**{k.title()}**")
                st.write(r.get(k) or "not available – see limitations")
    with tabs[5]:
        dq = p.data_quality or {}
        if dq.get("components"):
            st.bar_chart(pd.Series(dq["components"]))
        st.write("**Notes & limitations**")
        for n in p.notes + (p.research or {}).get("limitations", []):
            st.write("•", n)
    if p.sport == "football" and e:
        with tabs[6]:
            from src.football.markets import dixon_coles_matrix
            rho = next((o["expected"].get("rho", 0) for o in p.model_outputs if o["model"] == "dixon_coles" and o["available"]), 0)
            m = dixon_coles_matrix(e["goals_home"], e["goals_away"], rho)[:6, :6]
            fig = go.Figure(go.Heatmap(z=m, x=[str(i) for i in range(6)], y=[str(i) for i in range(6)], colorscale="Blues",
                                       text=[[f"{v:.1%}" for v in row] for row in m], texttemplate="%{text}"))
            fig.update_layout(xaxis_title=f"{p.away} goals", yaxis_title=f"{p.home} goals", height=450)
            st.plotly_chart(fig, width="stretch")


def page_players():
    st.title("Player statistics & projections")
    bb = [p for p in preds if p.sport == "basketball" and p.player_props]
    if not bb:
        st.info("No player projections for this date (player props need an injury feed: NBA/WNBA via ESPN).")
        return
    recs = []
    for p in bb:
        for pp in p.player_props:
            base = {"Game": f"{p.away} @ {p.home}", "Player": pp["player"], "Team": pp["team"], "Status": pp["status"],
                    "Availability": pp["availability"], "Exp. min": pp["exp_minutes"], "Games used": pp["games_used"],
                    "Reason / warnings": pp["reason"] or "; ".join(pp["warnings"])}
            for s, v in (pp.get("projections") or {}).items():
                base[f"{s} mean"] = v["mean"]
                base[f"{s} p10–p90"] = f"{v['p10']:.0f}–{v['p90']:.0f}"
            recs.append(base)
    df = pd.DataFrame(recs)
    show_all = st.checkbox("Include players not projected (and why)", value=False)
    if not show_all:
        df = df[df["Status"] == "projected"]
    st.dataframe(df, hide_index=True, width="stretch")
    names = sorted({pp["player"] for p in bb for pp in p.player_props if pp["status"] == "projected"})
    if names:
        who = st.selectbox("Player detail", names)
        pp = next(pp for p in bb for pp in p.player_props if pp["player"] == who)
        st.caption(f"Injury report checked {str(pp['injury_checked_at'])[:16]} UTC · source {pp['source']}")
        for s, v in pp["projections"].items():
            st.write(f"**{v['label']}** – mean {v['mean']}, median {v['p50']}, 80% range {v['p10']}–{v['p90']}")
            st.dataframe(pd.DataFrame([{"line": k, "P(over)": round(pv, 3)} for k, pv in v["lines"].items()]), hide_index=True)


def page_models():
    st.title("Model comparison")
    runs = backtest_runs()
    if runs:
        r = st.selectbox("Backtest", runs)
        summ = config.REPORTS_DIR / "backtests" / f"{r}_summary.csv"
        if summ.exists():
            s = pd.read_csv(summ)
            g = st.selectbox("Market", sorted(s["market"].unique()))
            d = s[s["market"] == g].sort_values("brier")
            fig = px.bar(d, x="model", y="brier", color="model", title=f"Brier score on TEST period – {g} (lower is better)")
            st.plotly_chart(fig, width="stretch")
            st.dataframe(d, hide_index=True, width="stretch")
        info = json.loads((config.REPORTS_DIR / "backtests" / f"{r}_info.json").read_text())
        if info.get("correlations"):
            corr = pd.DataFrame(info["correlations"])
            st.write("**Correlation of model predictions (validation period)** – high correlation = not independent evidence")
            st.plotly_chart(px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1), width="stretch")
        if info.get("weights"):
            st.write("**Learned ensemble weights** (from validation log loss)")
            st.bar_chart(pd.Series(info["weights"]))
    else:
        st.info("No backtests yet – run one in **Backtesting**.")
    if preds:
        st.subheader("Model disagreement on this date")
        recs = []
        for p in preds:
            k = "1X2:home" if p.sport == "football" else "ML:home"
            c = p.consensus.get(k)
            if c:
                recs.append({"match": f"{p.home} v {p.away}", "market": k, "consensus": c["probability"],
                             "family SD": c["family_sd"], "range": c["model_range"], **c["model_probs"]})
        st.dataframe(pd.DataFrame(recs).sort_values("family SD", ascending=False), hide_index=True, width="stretch")


def page_backtest():
    st.title("Backtesting")
    st.caption("Walk-forward: models refitted weekly on data before each prediction window; weights & calibration learned "
               "on the validation part only; metrics below are for the later TEST part.")
    runs = backtest_runs()
    with st.expander("Run a new backtest"):
        c = st.columns(4)
        sport = c[0].selectbox("Sport", ["football", "basketball"])
        lg = c[1].selectbox("League", list(config.FOOTBALL_LEAGUES if sport == "football" else config.BASKETBALL_LEAGUES))
        start = c[2].date_input("Predict from", date.today() - timedelta(days=550))
        no_ml = c[3].checkbox("Skip ML (faster)", value=False)
        if st.button("Run backtest (can take several minutes)"):
            from src.data_collection import repository
            bar = st.progress(0.0)
            with st.spinner("Running walk-forward backtest…"):
                if sport == "football":
                    from src.football import backtest as B
                    hist = repository.load_football_history(lg).data
                else:
                    from src.basketball import backtest as B
                    hist = repository.load_basketball_history(lg).data
                res = B.run(lg, hist, str(start), use_ml=not no_ml, progress=lambda f: bar.progress(float(f)))
                res.save(config.REPORTS_DIR / "backtests")
            st.success("Done")
            runs = backtest_runs()
    if not runs:
        st.info("No backtests yet.")
        return
    r = st.selectbox("Backtest result", runs, key="bt_sel")
    base = config.REPORTS_DIR / "backtests"
    info = json.loads((base / f"{r}_info.json").read_text())
    i = info["info"]
    c = st.columns(4)
    c[0].metric("Matches predicted", i.get("n_matches"))
    c[1].metric("Validation", f"{i.get('val_start')} → {i.get('val_end')}")
    c[2].metric("Test", f"{i.get('test_start')} → {i.get('test_end')}")
    c[3].metric("Runtime", f"{i.get('runtime_s', 0):.0f}s")
    for name, title in (("by_group", "Key markets – Brier score on TEST (lower is better)"),
                        ("buckets", "Confidence bands – calibrated ensemble"), ("betting", "Betting simulation (opening prices, flat stakes)"),
                        ("by_period", "By period")):
        f = base / f"{r}_{name}.csv"
        if f.exists() and f.stat().st_size > 5:
            st.subheader(title)
            st.dataframe(pd.read_csv(f), hide_index=True, width="stretch")
    f = base / f"{r}_calibration.csv"
    if f.exists() and f.stat().st_size > 5:
        cal = pd.read_csv(f)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="perfect", line=dict(dash="dash")))
        fig.add_trace(go.Scatter(x=cal["mean_pred"], y=cal["hit_rate"], mode="markers+lines", name="calibrated ensemble",
                                 error_y=dict(type="data", symmetric=False, array=cal["hit_hi"] - cal["hit_rate"],
                                              arrayminus=cal["hit_rate"] - cal["hit_lo"]), text=cal["n"]))
        fig.update_layout(title="Reliability diagram (TEST)", xaxis_title="predicted", yaxis_title="observed", height=450)
        st.plotly_chart(fig, width="stretch")
    if i.get("regression_test"):
        st.subheader("Score projection error (TEST)")
        st.dataframe(pd.DataFrame(i["regression_test"]).T, width="stretch")
    md = base / f"{r}_report.md"
    if md.exists():
        st.download_button("Download full report (Markdown)", md.read_text(), md.name)


def page_history():
    st.title("Historical predictions")
    df = load_db_predictions()
    if df.empty:
        st.info("No stored predictions yet.")
        return
    c = st.columns(4)
    sport = c[0].multiselect("Sport", sorted(df["sport"].unique()), default=sorted(df["sport"].unique()))
    status = c[1].multiselect("Status", sorted(df["status"].unique()), default=sorted(df["status"].unique()))
    only_opp = c[2].checkbox("Opportunities only", value=True)
    show_sup = c[3].checkbox("Show superseded versions", value=False)
    d = df[df["sport"].isin(sport) & df["status"].isin(status)]
    if only_opp:
        d = d[d["is_opportunity"]]
    if not show_sup:
        d = d[~d["superseded"]]
    cols = ["created_at", "start_time", "sport", "league", "home", "away", "market", "description", "probability",
            "confidence_label", "reliability_score", "odds", "status", "outcome", "version", "superseded", "result_source"]
    st.dataframe(d[cols].sort_values("start_time", ascending=False), hide_index=True, width="stretch")
    st.caption("Stored forecasts are immutable (database triggers). Re-scans before kick-off add a new version; "
               "nothing can be stored after kick-off.")


def page_performance():
    st.title("Performance tracking")
    from src.common import performance_tracker as PT
    if st.button("Fetch results & settle now"):
        with st.spinner("Settling…"):
            st.write(PT.update())
        load_db_predictions.clear()
    df = load_db_predictions()
    if df.empty or (df["status"] == "settled").sum() == 0:
        st.info("No settled predictions yet. Predictions are settled automatically by `python main.py daily` "
                "after games finish.")
        if not df.empty:
            st.write(df["status"].value_counts())
        return
    df = df[~df["superseded"]]
    st.subheader("By sport and market")
    st.dataframe(PT.performance_summary(df, ["sport", "market_group"]), hide_index=True, width="stretch")
    st.subheader("Opportunities by confidence label")
    st.dataframe(PT.performance_summary(df[df["is_opportunity"]], ["sport", "confidence_label"]), hide_index=True)
    st.subheader("By league")
    st.dataframe(PT.performance_summary(df, ["sport", "league"]), hide_index=True, width="stretch")
    st.subheader("Per model")
    st.dataframe(PT.model_performance(df), hide_index=True, width="stretch")
    st.subheader("Deterioration check")
    det = PT.deterioration_report(df)
    if det.empty:
        st.write("Not enough settled predictions yet (needs ≥300 per market group).")
    else:
        st.dataframe(det, hide_index=True, width="stretch")
    s = df[df["status"] == "settled"].sort_values("start_time").copy()
    s["sq_err"] = (s["probability"] - s["outcome"]) ** 2
    s["rolling_brier"] = s["sq_err"].rolling(200, min_periods=20).mean()
    st.plotly_chart(px.line(s, x="start_time", y="rolling_brier", color="sport", title="Rolling Brier (200 predictions)"),
                    width="stretch")


def page_settings():
    st.title("Settings")
    th = thresholds()
    st.subheader("Opportunity thresholds (this session)")
    c = st.columns(4)
    th.minimum = c[0].number_input("Minimum", 0.5, 0.99, float(th.minimum), 0.01)
    th.preferred = c[1].number_input("Preferred", 0.5, 0.99, float(th.preferred), 0.01)
    th.high = c[2].number_input("High", 0.5, 0.99, float(th.high), 0.01)
    th.very_high = c[3].number_input("Very high", 0.5, 0.99, float(th.very_high), 0.01)
    th.min_data_quality = st.slider("Minimum data quality", 0.0, 1.0, float(th.min_data_quality), 0.05)
    th.min_lift_over_base = st.slider("Minimum difference from league base rate", 0.0, 0.2, float(th.min_lift_over_base), 0.01)
    st.caption("Defaults live in config.py / environment variables (MSA_MIN_PROB, MSA_MIN_DATA_QUALITY).")
    st.subheader("Data sources")
    st.write({"API_FOOTBALL_KEY": bool(config.API_FOOTBALL_KEY), "ODDS_API_KEY": bool(config.ODDS_API_KEY),
              "FOOTBALL_DATA_ORG_KEY": bool(config.FOOTBALL_DATA_ORG_KEY), "data dir": str(config.DATA_DIR),
              "database": config.DB_URL})
    st.subheader("Run a scan")
    c = st.columns(4)
    d = c[0].date_input("Date", datetime.now(timezone.utc).date())
    sport = c[1].selectbox("Sport", ["football", "basketball", "all"])
    lg_opts = list(config.FOOTBALL_LEAGUES) if sport == "football" else list(config.BASKETBALL_LEAGUES) if sport == "basketball" \
        else list(config.FOOTBALL_LEAGUES) + list(config.BASKETBALL_LEAGUES)
    lgs = c[2].multiselect("Leagues", lg_opts, default=lg_opts[:1])
    no_ml = c[3].checkbox("Skip ML (faster)", value=True)
    if st.button("Run scan"):
        from src.automation.daily_scanner import scan_day
        stt = config.ScanSettings()
        stt.sports = ["football", "basketball"] if sport == "all" else [sport]
        stt.football_leagues = [l for l in lgs if l in config.FOOTBALL_LEAGUES]
        stt.basketball_leagues = [l for l in lgs if l in config.BASKETBALL_LEAGUES]
        stt.thresholds = th
        with st.spinner("Researching fixtures… (first run downloads history)"):
            res, info = scan_day(d, stt, use_ml=not no_ml, verbose=False)
        st.success(f"{len(res.predictions)} fixtures analysed, {len(res.opportunities)} opportunities. Reports: {info['reports']['html']}")
        load_day.clear()


PAGE_FUNCS = {
    "Overview": page_overview, "Football predictions": lambda: page_sport("football"),
    "Basketball predictions": lambda: page_sport("basketball"), "Best opportunities": page_opportunities,
    "Match research": page_match, "Player statistics": page_players, "Model comparison": page_models,
    "Backtesting": page_backtest, "Historical predictions": page_history, "Performance tracking": page_performance,
    "Settings": page_settings,
}
PAGE_FUNCS[page]()
