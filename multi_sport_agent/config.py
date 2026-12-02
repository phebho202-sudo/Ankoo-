"""Central configuration for the Multi-Sport Prediction Agent.

All tunables live here. Secrets (API keys) are read from environment
variables (optionally loaded from a local ``.env`` file) and are never
hard-coded.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:  # optional dependency – the app works without it
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent / ".env")
except Exception:  # pragma: no cover
    pass

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("MSA_DATA_DIR", BASE_DIR / "data"))
CACHE_DIR = DATA_DIR / "cache"
ANALYSES_DIR = DATA_DIR / "analyses"
FOOTBALL_DATA_DIR = DATA_DIR / "football"
BASKETBALL_DATA_DIR = DATA_DIR / "basketball"
REPORTS_DIR = Path(os.getenv("MSA_REPORTS_DIR", BASE_DIR / "reports"))
DB_URL = os.getenv("MSA_DB_URL", f"sqlite:///{(DATA_DIR / 'predictions.db').as_posix()}")

for _p in (DATA_DIR, CACHE_DIR, ANALYSES_DIR, FOOTBALL_DATA_DIR, BASKETBALL_DATA_DIR, REPORTS_DIR):
    _p.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------
# Credentials (all optional – the system degrades gracefully without them)
# --------------------------------------------------------------------------
API_FOOTBALL_KEY = os.getenv("API_FOOTBALL_KEY", "").strip()          # api-sports.io
FOOTBALL_DATA_ORG_KEY = os.getenv("FOOTBALL_DATA_ORG_KEY", "").strip()  # football-data.org
ODDS_API_KEY = os.getenv("ODDS_API_KEY", "").strip()                  # the-odds-api.com
BALLDONTLIE_KEY = os.getenv("BALLDONTLIE_KEY", "").strip()            # balldontlie.io

# --------------------------------------------------------------------------
# HTTP behaviour
# --------------------------------------------------------------------------
USER_AGENT = os.getenv("MSA_USER_AGENT", "multi-sport-research-agent/1.0 (personal research tool)")
REQUEST_DELAY_SECONDS = float(os.getenv("MSA_REQUEST_DELAY", "0.6"))  # politeness delay per host
HTTP_TIMEOUT = float(os.getenv("MSA_HTTP_TIMEOUT", "30"))
CACHE_TTL_LIVE_HOURS = float(os.getenv("MSA_CACHE_TTL_LIVE_HOURS", "2"))      # fixtures, injuries
CACHE_TTL_RECENT_HOURS = float(os.getenv("MSA_CACHE_TTL_RECENT_HOURS", "12"))  # current season
# completed past seasons are cached indefinitely


# --------------------------------------------------------------------------
# Competitions
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class FootballLeague:
    code: str
    name: str
    country: str
    source: str                  # "football-data" | "espn" | "international"
    fd_code: str | None = None   # football-data.co.uk division code
    espn_slug: str | None = None  # ESPN league slug
    is_cup: bool = False
    api_football_id: int | None = None
    odds_api_key: str | None = None
    feeder_fd_codes: tuple[str, ...] = ()  # lower divisions pooled in so promoted teams have history

    @property
    def model_key(self) -> str:
        """League label used inside fitted models (cups use the ESPN slug of the pooled data)."""
        return self.espn_slug if (self.is_cup and self.espn_slug) else self.code


FOOTBALL_LEAGUES: dict[str, FootballLeague] = {
    "EPL": FootballLeague("EPL", "English Premier League", "England", "football-data", "E0", "eng.1", api_football_id=39, odds_api_key="soccer_epl", feeder_fd_codes=("E1",)),
    "CHAMP": FootballLeague("CHAMP", "English Championship", "England", "football-data", "E1", "eng.2", api_football_id=40, odds_api_key="soccer_efl_champ", feeder_fd_codes=("E2",)),
    "LALIGA": FootballLeague("LALIGA", "Spanish La Liga", "Spain", "football-data", "SP1", "esp.1", api_football_id=140, odds_api_key="soccer_spain_la_liga", feeder_fd_codes=("SP2",)),
    "SERIEA": FootballLeague("SERIEA", "Italian Serie A", "Italy", "football-data", "I1", "ita.1", api_football_id=135, odds_api_key="soccer_italy_serie_a", feeder_fd_codes=("I2",)),
    "BUNDES": FootballLeague("BUNDES", "German Bundesliga", "Germany", "football-data", "D1", "ger.1", api_football_id=78, odds_api_key="soccer_germany_bundesliga", feeder_fd_codes=("D2",)),
    "LIGUE1": FootballLeague("LIGUE1", "French Ligue 1", "France", "football-data", "F1", "fra.1", api_football_id=61, odds_api_key="soccer_france_ligue_one", feeder_fd_codes=("F2",)),
    "PRIMEIRA": FootballLeague("PRIMEIRA", "Portuguese Primeira Liga", "Portugal", "football-data", "P1", "por.1", api_football_id=94, odds_api_key="soccer_portugal_primeira_liga"),
    "EREDIV": FootballLeague("EREDIV", "Dutch Eredivisie", "Netherlands", "football-data", "N1", "ned.1", api_football_id=88, odds_api_key="soccer_netherlands_eredivisie"),
    "SAUDI": FootballLeague("SAUDI", "Saudi Pro League", "Saudi Arabia", "espn", None, "ksa.1", api_football_id=307, odds_api_key="soccer_saudi_arabia_pro_league"),
    "MLS": FootballLeague("MLS", "Major League Soccer", "USA", "espn", None, "usa.1", api_football_id=253, odds_api_key="soccer_usa_mls"),
    "UCL": FootballLeague("UCL", "UEFA Champions League", "Europe", "espn", None, "uefa.champions", True, 2, "soccer_uefa_champs_league"),
    "UEL": FootballLeague("UEL", "UEFA Europa League", "Europe", "espn", None, "uefa.europa", True, 3, "soccer_uefa_europa_league"),
    "UECL": FootballLeague("UECL", "UEFA Conference League", "Europe", "espn", None, "uefa.europa.conf", True, 848, "soccer_uefa_europa_conference_league"),
    "INTL": FootballLeague("INTL", "International (all senior men's internationals)", "World", "international", None, None, True),
}

# ESPN slugs that carry international fixtures (used to discover upcoming INTL games)
INTERNATIONAL_ESPN_SLUGS = [
    "fifa.world", "fifa.friendly", "uefa.nations", "uefa.euro", "fifa.worldq.uefa",
    "fifa.worldq.conmebol", "fifa.worldq.concacaf", "fifa.worldq.afc", "fifa.worldq.caf",
    "conmebol.america", "caf.nations", "afc.asian.cup", "concacaf.gold",
]

# For European cup competitions the team-strength pool combines the domestic
# leagues (ESPN naming) with the UEFA competitions themselves so that ratings
# are comparable across countries.
EUROPEAN_POOL_ESPN_SLUGS = [
    "eng.1", "esp.1", "ita.1", "ger.1", "fra.1", "por.1", "ned.1", "bel.1", "tur.1", "sco.1",
    "uefa.champions", "uefa.europa", "uefa.europa.conf",
]


@dataclass(frozen=True)
class BasketballLeague:
    code: str
    name: str
    source: str                 # "espn" | "euroleague"
    espn_path: str | None = None
    espn_groups: str | None = None
    regulation_minutes: int = 48
    quarters: int = 4
    season_start_month: int = 10  # month the season starts (for season labelling)
    odds_api_key: str | None = None
    has_travel_coords: bool = False


BASKETBALL_LEAGUES: dict[str, BasketballLeague] = {
    "NBA": BasketballLeague("NBA", "NBA", "espn", "basketball/nba", None, 48, 4, 10, "basketball_nba", True),
    "WNBA": BasketballLeague("WNBA", "WNBA", "espn", "basketball/wnba", None, 40, 4, 5, "basketball_wnba"),
    "NCAAM": BasketballLeague("NCAAM", "NCAA Men's Division I", "espn", "basketball/mens-college-basketball", "50", 40, 2, 11, "basketball_ncaab"),
    "NCAAW": BasketballLeague("NCAAW", "NCAA Women's Division I", "espn", "basketball/womens-college-basketball", "50", 40, 4, 11, "basketball_wncaab"),
    "EUROLEAGUE": BasketballLeague("EUROLEAGUE", "EuroLeague", "euroleague", None, None, 40, 4, 10, "basketball_euroleague"),
}

# --------------------------------------------------------------------------
# Modelling defaults
# --------------------------------------------------------------------------
FOOTBALL_HISTORY_SEASONS = int(os.getenv("MSA_FOOTBALL_SEASONS", "4"))
BASKETBALL_HISTORY_SEASONS = int(os.getenv("MSA_BASKETBALL_SEASONS", "3"))
FOOTBALL_TIME_DECAY_XI = 0.0019     # Dixon-Coles per-day decay (half-life ~ 365 days)
MONTE_CARLO_SIMULATIONS = int(os.getenv("MSA_MC_SIMS", "20000"))
RANDOM_SEED = 42

# Model families – agreement is measured *between* families because models in
# the same family share inputs and assumptions (correlated evidence).
FOOTBALL_MODEL_FAMILIES = {
    "poisson": "goal-rate",
    "dixon_coles": "goal-rate",
    "xg": "shot-quality",
    "elo": "rating",
    "logistic": "machine-learning",
    "random_forest": "machine-learning",
    "xgboost": "machine-learning",
    "lightgbm": "machine-learning",
}
BASKETBALL_MODEL_FAMILIES = {
    "elo": "rating",
    "efficiency": "efficiency",
    "logistic": "machine-learning",
    "random_forest": "machine-learning",
    "xgboost": "machine-learning",
}


# --------------------------------------------------------------------------
# Opportunity filters (filtering categories, NOT guarantees)
# --------------------------------------------------------------------------
@dataclass
class OpportunityThresholds:
    minimum: float = float(os.getenv("MSA_MIN_PROB", "0.60"))
    preferred: float = 0.65
    high: float = 0.75
    very_high: float = 0.85
    min_data_quality: float = float(os.getenv("MSA_MIN_DATA_QUALITY", "0.60"))
    max_model_disagreement: float = 0.12    # max std-dev between family probabilities
    min_backtest_samples: int = 50           # below this a confidence label is "unverified"
    min_edge_for_value: float = 0.02         # p*odds-1 needed to call something "value"
    max_per_match: int = 3                   # avoid flooding the list with one game's correlated markets
    min_lift_over_base: float = 0.04         # |p - league base rate| needed: filters "always true" selections
    require_backtest: bool = True            # only leagues with walk-forward evidence can produce opportunities


DEFAULT_THRESHOLDS = OpportunityThresholds()

CONFIDENCE_LABELS = [  # (lower bound, label)
    (0.85, "very-high-probability"),
    (0.75, "high-probability"),
    (0.65, "preferred"),
    (0.60, "minimum"),
]

MODEL_VERSION = "1.0.0"


@dataclass
class ScanSettings:
    sports: list[str] = field(default_factory=lambda: ["football", "basketball"])
    football_leagues: list[str] = field(default_factory=lambda: list(FOOTBALL_LEAGUES))
    basketball_leagues: list[str] = field(default_factory=lambda: ["NBA", "WNBA", "NCAAM", "EUROLEAGUE"])
    markets: list[str] | None = None
    thresholds: OpportunityThresholds = field(default_factory=OpportunityThresholds)
    include_player_props: bool = True
