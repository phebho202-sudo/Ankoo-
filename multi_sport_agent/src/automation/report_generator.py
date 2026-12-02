"""Daily research reports (Markdown, standalone HTML and JSON)."""
from __future__ import annotations

import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import config

DISCLAIMER = ("Probabilities are model estimates, not guarantees. Categories (60/65/75/85%) are filters. "
              "Backtests show these models roughly match – and on some markets trail – bookmaker prices; "
              "no long-run profit is implied. Bet responsibly and only with money you can afford to lose.")


MAX_REPORT_ROWS = 25


def _pct(x) -> str:
    return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{100 * x:.1f}%"


def _safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name)


def save_analyses(result, day_dir: Path) -> None:
    day_dir.mkdir(parents=True, exist_ok=True)
    for p in result.predictions:
        (day_dir / f"{_safe(p.match_id)}.json").write_text(json.dumps(p.to_dict(), default=str))


def to_json(result) -> dict:
    return {
        "target_date": result.target_date, "started_at": result.started_at, "finished_at": result.finished_at,
        "disclaimer": DISCLAIMER, "steps": result.steps, "limitations": sorted(set(result.limitations)),
        "opportunities": [o.to_dict() for o in result.opportunities],
        "matches": [{"sport": p.sport, "league": p.league, "match_id": p.match_id, "start_time": p.start_time,
                     "home": p.home, "away": p.away, "expected": p.expected, "data_quality": p.data_quality.get("score"),
                     "notes": p.notes} for p in result.predictions],
    }


def markdown(result) -> str:
    L = [f"# Daily Sports Research Report – {result.target_date}", "",
         f"_Generated {result.finished_at[:16].replace('T', ' ')} UTC · model version {config.MODEL_VERSION}_", "",
         f"> {DISCLAIMER}", ""]
    for sport in ("football", "basketball"):
        all_opps = [o for o in result.opportunities if o.sport == sport]
        opps = all_opps[:MAX_REPORT_ROWS]
        preds = [p for p in result.predictions if p.sport == sport]
        if not preds:
            continue
        L += [f"## {sport.title()} – best opportunities", ""]
        if len(all_opps) > len(opps):
            by_lg = pd.Series([o.league for o in all_opps]).value_counts().to_dict()
            L += [f"_{len(all_opps)} selections passed the filters ({', '.join(f'{k}: {v}' for k, v in by_lg.items())}); "
                  f"the {len(opps)} with the highest reliability score are shown. All are in report.json and the dashboard._", ""]
        if not opps:
            L += ["**No prediction met the reliability filters today.** None is forced.", ""]
        else:
            L += ["| # | Kick-off (UTC) | League | Match | Selection | Prob. | 90% interval | Category | Reliability | Odds / edge | Backtest support |",
                  "|---|---|---|---|---|---|---|---|---|---|---|"]
            for i, o in enumerate(opps, 1):
                iv = f"{_pct(o.interval[0])}–{_pct(o.interval[1])}" if o.interval and o.interval[0] is not None else ""
                oe = f"{o.odds:.2f} / {o.edge:+.1%}" if o.odds else "no price"
                L.append(f"| {i} | {o.start_time[11:16]} | {o.league} | {o.home} v {o.away} | {o.description} | "
                         f"**{_pct(o.probability)}** | {iv} | {o.category} | {o.reliability_score:.0f} | {oe} | {o.backtest_support} |")
            L.append("")
            warn = [(o, w) for o in opps for w in o.warnings]
            if warn:
                L += ["**Warnings**", ""] + [f"- {o.home} v {o.away} – {o.description}: {w}" for o, w in warn] + [""]
        L += [f"### All {sport} fixtures analysed ({len(preds)})", ""]
        if sport == "football":
            L += ["| Kick-off | League | Match | xG (H–A) | Likely score | 1 / X / 2 | O2.5 | BTTS | Data quality |",
                  "|---|---|---|---|---|---|---|---|---|"]
            for p in sorted(preds, key=lambda x: x.start_time):
                c, e = p.consensus, p.expected
                g = lambda k: _pct(c.get(k, {}).get("probability"))
                L.append(f"| {p.start_time[11:16]} | {p.league} | {p.home} v {p.away} | "
                         f"{e.get('goals_home', float('nan')):.2f}–{e.get('goals_away', float('nan')):.2f} | {e.get('most_likely_score', '')} | "
                         f"{g('1X2:home')} / {g('1X2:draw')} / {g('1X2:away')} | {g('OU:over_2.5')} | {g('BTTS:yes')} | "
                         f"{_pct(p.data_quality.get('score'))} |")
        else:
            L += ["| Tip-off | League | Game | Proj. score | Home win | Proj. margin | Proj. total | Data quality |",
                  "|---|---|---|---|---|---|---|---|"]
            for p in sorted(preds, key=lambda x: x.start_time):
                e = p.expected
                L.append(f"| {p.start_time[11:16]} | {p.league} | {p.away} @ {p.home} | "
                         f"{e.get('home_pts', float('nan')):.0f}–{e.get('away_pts', float('nan')):.0f} | "
                         f"{_pct(p.consensus.get('ML:home', {}).get('probability'))} | {e.get('margin', float('nan')):+.1f} | "
                         f"{e.get('total', float('nan')):.1f} | {_pct(p.data_quality.get('score'))} |")
            props = [(p, pp) for p in preds for pp in p.player_props if pp["status"] == "projected"]
            if props:
                L += ["", "### Player projections (availability verified against the injury report)", "",
                      "| Game | Player | Exp. min | Points (p10–p90) | Reb | Ast | P+R+A | Notes |", "|---|---|---|---|---|---|---|---|"]
                for p, pp in sorted(props, key=lambda x: -(x[1]["projections"]["pts"]["mean"]))[:25]:
                    pr = pp["projections"]
                    L.append(f"| {p.away} @ {p.home} | {pp['player']} | {pp['exp_minutes']} | {pr['pts']['mean']:.1f} "
                             f"({pr['pts']['p10']:.0f}–{pr['pts']['p90']:.0f}) | {pr['reb']['mean']:.1f} | {pr['ast']['mean']:.1f} | "
                             f"{pr['pra']['mean']:.1f} | {'; '.join(pp['warnings'])} |")
        L.append("")
    L += ["## Data sources & limitations", ""]
    srcs = sorted({f"{s.get('source')}: {s.get('url')} (retrieved {str(s.get('retrieved_at'))[:16]})" for s in result.sources if s})
    L += [f"- {s}" for s in srcs[:30]] + [""]
    lim = sorted(set(result.limitations))
    L += ["**Limitations encountered**", ""] + ([f"- {l}" for l in lim[:80]] or ["- none"]) + [""]
    L += ["## Agent log", ""] + [f"- `{s['time'][11:19]}` **{s['step']}** {s['detail']}" for s in result.steps]
    return "\n".join(L)


def html_report(md_text: str, title: str) -> str:
    """Minimal Markdown -> HTML (tables, headings, lists) without dependencies."""
    out, in_table, in_list = [], False, False
    for line in md_text.splitlines():
        esc = html.escape(line)
        esc = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc)
        esc = re.sub(r"`(.+?)`", r"<code>\1</code>", esc)
        esc = re.sub(r"(?<!\w)_(.+?)_(?!\w)", r"<em>\1</em>", esc)
        if line.startswith("|"):
            cells = [c.strip() for c in esc.strip("|").split("|")]
            if set(line.replace("|", "").strip()) <= {"-"}:
                continue
            if not in_table:
                out.append("<div class='tw'><table><thead><tr>" + "".join(f"<th>{c}</th>" for c in cells) + "</tr></thead><tbody>")
                in_table = True
            else:
                out.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
            continue
        if in_table:
            out.append("</tbody></table></div>")
            in_table = False
        if line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{esc[2:]}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if line.startswith("### "):
            out.append(f"<h3>{esc[4:]}</h3>")
        elif line.startswith("## "):
            out.append(f"<h2>{esc[3:]}</h2>")
        elif line.startswith("# "):
            out.append(f"<h1>{esc[2:]}</h1>")
        elif line.startswith("> "):
            out.append(f"<p class='note'>{esc[5:]}</p>")  # esc starts with "&gt; "
        elif line.strip():
            out.append(f"<p>{esc}</p>")
    if in_table:
        out.append("</tbody></table></div>")
    if in_list:
        out.append("</ul>")
    css = """body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0 auto;max-width:1200px;padding:16px;color:#1b1f24;background:#fff}
    h1{font-size:1.6rem}h2{margin-top:2rem;border-bottom:1px solid #ddd;padding-bottom:4px}.tw{overflow-x:auto}
    table{border-collapse:collapse;font-size:.85rem;width:100%}th,td{border:1px solid #e3e3e3;padding:4px 6px;text-align:left;white-space:nowrap}
    th{background:#f4f6f8}.note{background:#fff7e6;border-left:4px solid #f0a500;padding:8px}code{font-size:.8rem}
    @media (prefers-color-scheme:dark){body{background:#111418;color:#e6e6e6}th{background:#1d232a}th,td{border-color:#2a3038}.note{background:#2a2410}}"""
    return f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>{html.escape(title)}</title><style>{css}</style></head><body>{''.join(out)}</body></html>"


def write_reports(result, out_dir: Path | None = None) -> dict[str, Path]:
    out_dir = out_dir or (config.REPORTS_DIR / result.target_date)
    out_dir.mkdir(parents=True, exist_ok=True)
    md = markdown(result)
    paths = {"markdown": out_dir / "report.md", "html": out_dir / "report.html", "json": out_dir / "report.json"}
    paths["markdown"].write_text(md)
    paths["html"].write_text(html_report(md, f"Sports research {result.target_date}"))
    paths["json"].write_text(json.dumps(to_json(result), indent=1, default=str))
    save_analyses(result, config.ANALYSES_DIR / result.target_date)
    return paths
