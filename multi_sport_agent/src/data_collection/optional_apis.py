"""Optional, key-based data providers.

Each client is inert unless its API key is configured in the environment.
They enrich the free sources with data the free sources lack:

* API-Football (api-sports.io) – football injuries/suspensions, confirmed
  lineups and formations. Free tier: 100 requests/day.
* The Odds API (the-odds-api.com) – live bookmaker prices for football and
  basketball (h2h, spreads, totals). Free tier: 500 credits/month.
* football-data.org – fixtures fallback for top European competitions.
  Free tier: 10 requests/minute.
* EuroLeague official live API (api-live.euroleague.net) – no key; results
  and schedule for EuroLeague basketball.
* Open-Meteo (open-meteo.com) – free weather forecast, no key.

NOTE: these endpoints could not be exercised from the build environment
(network allow-list); they follow each provider's published documentation
and fail soft – any failure is reported as a data limitation, never replaced
with invented values.
"""
from __future__ import annotations

import logging
from datetime import date

import numpy as np
import pandas as pd

import config
from src.data_collection.http_client import HttpClient, SourceUnavailable, get_client
from src.data_collection.schema import BASKETBALL_COLUMNS, conform

log = logging.getLogger(__name__)


# ----------------------------------------------------------------------------
# API-Football
# ----------------------------------------------------------------------------
class ApiFootball:
    BASE = "https://v3.football.api-sports.io"
    SOURCE = "API-Football (api-sports.io)"

    def __init__(self, key: str | None = None, client: HttpClient | None = None):
        self.key = key if key is not None else config.API_FOOTBALL_KEY
        self.client = client or get_client()

    @property
    def enabled(self) -> bool:
        return bool(self.key)

    def _get(self, endpoint: str, params: dict, ttl: float = 2.0) -> tuple[list, dict]:
        if not self.enabled:
            raise SourceUnavailable("API_FOOTBALL_KEY not configured")
        res = self.client.get(f"{self.BASE}/{endpoint}", self.SOURCE, params=params,
                              headers={"x-apisports-key": self.key}, ttl_hours=ttl)
        data = res.json()
        errs = data.get("errors")
        if errs and (isinstance(errs, dict) and errs or isinstance(errs, list) and len(errs)):
            raise SourceUnavailable(f"API-Football error: {errs}")
        return data.get("response", []), res.provenance

    def fixtures(self, day: date, league_id: int, season: int) -> tuple[list, dict]:
        return self._get("fixtures", {"date": day.isoformat(), "league": league_id, "season": season})

    def injuries(self, fixture_id: int) -> tuple[list[dict], dict]:
        resp, prov = self._get("injuries", {"fixture": fixture_id})
        out = [{
            "team": r.get("team", {}).get("name"), "player": r.get("player", {}).get("name"),
            "status": r.get("player", {}).get("type"), "reason": r.get("player", {}).get("reason"),
        } for r in resp]
        return out, prov

    def lineups(self, fixture_id: int) -> tuple[dict, dict]:
        resp, prov = self._get("fixtures/lineups", {"fixture": fixture_id}, ttl=0.5)
        out = {}
        for r in resp:
            out[r.get("team", {}).get("name")] = {
                "formation": r.get("formation"), "coach": (r.get("coach") or {}).get("name"),
                "starters": [p.get("player", {}).get("name") for p in r.get("startXI", [])],
            }
        return out, prov

    def find_fixture_id(self, day: date, league_id: int, season: int, home: str, away: str) -> int | None:
        import difflib
        resp, _ = self.fixtures(day, league_id, season)
        best, best_score = None, 0.0
        for f in resp:
            h = f.get("teams", {}).get("home", {}).get("name", "")
            a = f.get("teams", {}).get("away", {}).get("name", "")
            s = difflib.SequenceMatcher(None, h.lower(), home.lower()).ratio() + \
                difflib.SequenceMatcher(None, a.lower(), away.lower()).ratio()
            if s > best_score:
                best, best_score = f.get("fixture", {}).get("id"), s
        return best if best_score >= 1.3 else None


# ----------------------------------------------------------------------------
# The Odds API
# ----------------------------------------------------------------------------
class OddsApi:
    BASE = "https://api.the-odds-api.com/v4"
    SOURCE = "The Odds API"

    def __init__(self, key: str | None = None, client: HttpClient | None = None):
        self.key = key if key is not None else config.ODDS_API_KEY
        self.client = client or get_client()

    @property
    def enabled(self) -> bool:
        return bool(self.key)

    def odds(self, sport_key: str, markets: str = "h2h,totals,spreads", regions: str = "uk,eu") -> tuple[pd.DataFrame, dict]:
        """Return one row per (event, market, outcome, point) with the *median*
        decimal price across bookmakers (robust to single-book outliers)."""
        if not self.enabled:
            raise SourceUnavailable("ODDS_API_KEY not configured")
        res = self.client.get(f"{self.BASE}/sports/{sport_key}/odds", self.SOURCE,
                              params={"apiKey": self.key, "regions": regions, "markets": markets,
                                      "oddsFormat": "decimal"},
                              ttl_hours=1.0, redact_params=("apiKey",))
        rows = []
        for ev in res.json():
            for bm in ev.get("bookmakers", []):
                for mk in bm.get("markets", []):
                    for oc in mk.get("outcomes", []):
                        rows.append({
                            "event_id": ev.get("id"), "commence_time": ev.get("commence_time"),
                            "home": ev.get("home_team"), "away": ev.get("away_team"),
                            "market": mk.get("key"), "outcome": oc.get("name"), "point": oc.get("point"),
                            "price": oc.get("price"), "bookmaker": bm.get("key"),
                        })
        df = pd.DataFrame(rows)
        if df.empty:
            return df, res.provenance
        df["point"] = df["point"].fillna(np.nan)
        agg = (df.groupby(["event_id", "commence_time", "home", "away", "market", "outcome", "point"], dropna=False)
               ["price"].agg(["median", "max", "count"]).reset_index()
               .rename(columns={"median": "price_median", "max": "price_best", "count": "n_books"}))
        return agg, res.provenance


# ----------------------------------------------------------------------------
# football-data.org
# ----------------------------------------------------------------------------
class FootballDataOrg:
    BASE = "https://api.football-data.org/v4"
    SOURCE = "football-data.org"
    COMPETITIONS = {"EPL": "PL", "CHAMP": "ELC", "LALIGA": "PD", "SERIEA": "SA", "BUNDES": "BL1",
                    "LIGUE1": "FL1", "PRIMEIRA": "PPL", "EREDIV": "DED", "UCL": "CL"}

    def __init__(self, key: str | None = None, client: HttpClient | None = None):
        self.key = key if key is not None else config.FOOTBALL_DATA_ORG_KEY
        self.client = client or get_client()

    @property
    def enabled(self) -> bool:
        return bool(self.key)

    def matches(self, day_from: date, day_to: date) -> tuple[list[dict], dict]:
        if not self.enabled:
            raise SourceUnavailable("FOOTBALL_DATA_ORG_KEY not configured")
        res = self.client.get(f"{self.BASE}/matches", self.SOURCE,
                              params={"dateFrom": day_from.isoformat(), "dateTo": day_to.isoformat()},
                              headers={"X-Auth-Token": self.key}, ttl_hours=2.0)
        return res.json().get("matches", []), res.provenance


# ----------------------------------------------------------------------------
# EuroLeague official API (no key)
# ----------------------------------------------------------------------------
class EuroLeague:
    BASE = "https://api-live.euroleague.net/v2"
    SOURCE = "EuroLeague official API"

    def __init__(self, client: HttpClient | None = None):
        self.client = client or get_client()

    def season_games(self, season_start_year: int) -> tuple[pd.DataFrame, list[str]]:
        code = f"E{season_start_year}"
        url = f"{self.BASE}/competitions/E/seasons/{code}/games"
        try:
            res = self.client.get(url, self.SOURCE, ttl_hours=6.0)
            payload = res.json()
        except (SourceUnavailable, ValueError) as exc:
            return conform(pd.DataFrame(), BASKETBALL_COLUMNS), [f"EuroLeague {code}: {exc}"]
        games = payload.get("data", payload) if isinstance(payload, dict) else payload
        rows = []
        for g in games or []:
            try:
                local, road = g.get("local") or {}, g.get("road") or {}
                played = bool(g.get("played"))
                rows.append({
                    "game_id": f"euroleague-{code}-{g.get('gameCode', g.get('code'))}",
                    "league": "EUROLEAGUE", "season": f"{season_start_year}-{(season_start_year + 1) % 100:02d}",
                    "date": g.get("date") or g.get("utcDate"),
                    "home": (local.get("club") or {}).get("name"), "away": (road.get("club") or {}).get("name"),
                    "home_id": (local.get("club") or {}).get("code"), "away_id": (road.get("club") or {}).get("code"),
                    "neutral": False, "status": "final" if played else "scheduled",
                    "home_pts": local.get("score") if played else np.nan,
                    "away_pts": road.get("score") if played else np.nan,
                    "home_q1": (local.get("partials") or {}).get("partials1"),
                    "home_q2": (local.get("partials") or {}).get("partials2"),
                    "home_q3": (local.get("partials") or {}).get("partials3"),
                    "home_q4": (local.get("partials") or {}).get("partials4"),
                    "away_q1": (road.get("partials") or {}).get("partials1"),
                    "away_q2": (road.get("partials") or {}).get("partials2"),
                    "away_q3": (road.get("partials") or {}).get("partials3"),
                    "away_q4": (road.get("partials") or {}).get("partials4"),
                    "source": self.SOURCE, "source_url": res.url, "retrieved_at": res.retrieved_at.isoformat(),
                })
            except Exception as exc:  # unexpected schema – report, don't guess
                return conform(pd.DataFrame(), BASKETBALL_COLUMNS), [f"EuroLeague schema not recognised: {exc}"]
        df = conform(pd.DataFrame(rows), BASKETBALL_COLUMNS)
        for c in ["home_pts", "away_pts"] + [f"{s}_q{i}" for s in ("home", "away") for i in range(1, 5)]:
            df[c] = pd.to_numeric(df[c], errors="coerce")
        df["home_h1"] = df["home_q1"] + df["home_q2"]
        df["away_h1"] = df["away_q1"] + df["away_q2"]
        return df, []


# ----------------------------------------------------------------------------
# Open-Meteo weather (no key)
# ----------------------------------------------------------------------------
class Weather:
    GEO = "https://geocoding-api.open-meteo.com/v1/search"
    FORECAST = "https://api.open-meteo.com/v1/forecast"
    SOURCE = "Open-Meteo"

    def __init__(self, client: HttpClient | None = None):
        self.client = client or get_client()

    def forecast(self, city: str, when_iso: str) -> tuple[dict, dict]:
        g = self.client.get(self.GEO, self.SOURCE, params={"name": city, "count": 1}, ttl_hours=24 * 30).json()
        if not g.get("results"):
            raise SourceUnavailable(f"city '{city}' not geocoded")
        loc = g["results"][0]
        res = self.client.get(self.FORECAST, self.SOURCE, params={
            "latitude": loc["latitude"], "longitude": loc["longitude"],
            "hourly": "temperature_2m,precipitation,wind_speed_10m", "forecast_days": 7, "timezone": "UTC",
        }, ttl_hours=3)
        data = res.json().get("hourly", {})
        times = data.get("time", [])
        target = pd.to_datetime(when_iso, utc=True).strftime("%Y-%m-%dT%H:00")
        if target not in times:
            raise SourceUnavailable("kick-off outside forecast window")
        i = times.index(target)
        return {
            "city": loc.get("name"), "temperature_c": data["temperature_2m"][i],
            "precipitation_mm": data["precipitation"][i], "wind_kmh": data["wind_speed_10m"][i],
        }, res.provenance
