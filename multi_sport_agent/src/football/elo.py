"""Football Elo ratings (World Football Elo style).

* K-factor scaled by a goal-difference multiplier (1, 1.5, (11+gd)/8).
* Home advantage in rating points (not applied on neutral grounds).
* Between seasons ratings regress part-way to the league mean.
* A team appearing in a league for the first time starts at the mean final
  rating of the teams that left that league the previous season
  (promoted sides replace relegated sides) – a data-driven prior.
* Internationals: K depends on the tournament's importance.

Pre-match ratings are computed in one chronological pass and are leak-free
by construction. Probabilities: an ordinal mapping rating-difference -> 1X2
fitted by multinomial logistic regression on past matches; goal markets
from a Poisson matrix whose supremacy is regressed on the rating difference.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, LogisticRegression

from src.common.types import ModelOutput
from src.football.markets import markets_from_lambdas

TOURNAMENT_K = [  # (substring, K) for internationals
    ("FIFA World Cup qualification", 40), ("FIFA World Cup", 60), ("UEFA Euro qualification", 40),
    ("UEFA Euro", 50), ("Copa América", 50), ("African Cup of Nations qualification", 40),
    ("African Cup of Nations", 50), ("AFC Asian Cup", 50), ("Gold Cup", 50), ("Nations League", 40),
    ("Friendly", 20),
]


CUP_LEAGUE_KEYS = {"uefa.champions", "uefa.europa", "uefa.europa.conf", "UCL", "UEL", "UECL"}


def gd_multiplier(gd: int) -> float:
    gd = abs(gd)
    if gd <= 1:
        return 1.0
    if gd == 2:
        return 1.5
    return (11 + gd) / 8.0


@dataclass
class FootballElo:
    name: str = "elo"
    family: str = "rating"
    k: float = 20.0
    home_adv: float = 65.0
    season_regression: float = 0.2
    base: float = 1500.0
    computed: pd.DataFrame | None = None
    _lr: LogisticRegression | None = None
    _sup: LinearRegression | None = None
    _total: dict = field(default_factory=dict)
    _ratings: dict = field(default_factory=dict)
    _team_season: dict = field(default_factory=dict)
    _team_league: dict = field(default_factory=dict)
    ht_share: tuple[float, float] = (0.445, 0.445)
    fitted_as_of: pd.Timestamp | None = None

    def _k_for(self, row) -> float:
        t = row.get("tournament") if isinstance(row, dict) else None
        if isinstance(t, str):
            for sub, k in TOURNAMENT_K:
                if sub.lower() in t.lower():
                    return float(k)
            return 30.0
        return self.k

    # -------------------------------------------------------------- compute
    def compute(self, matches: pd.DataFrame) -> pd.DataFrame:
        """Chronological pass over all finished matches. Adds pre/post ratings."""
        df = matches[matches["status"] == "final"].dropna(subset=["fthg", "ftag"]).sort_values("date").copy()
        ratings: dict[str, float] = {}
        last_season: dict[str, str] = {}
        team_league: dict[str, str] = {}
        league_members: dict[tuple[str, str], set] = {}
        pre_h, pre_a, post_h, post_a = [], [], [], []
        cols = df.columns
        has_t = "tournament" in cols
        for row in df.itertuples(index=False):
            lg, season = str(row.league), str(row.season)
            is_cup = lg in CUP_LEAGUE_KEYS
            if not is_cup:
                league_members.setdefault((lg, season), set()).update([row.home, row.away])
            for t in (row.home, row.away):
                if t not in ratings:
                    ratings[t] = self.base if is_cup else self._initial_rating(t, lg, season, ratings, league_members, team_league)
                elif not is_cup and team_league.get(t) not in (None, lg):
                    # promoted / relegated: anchor to the new division's level,
                    # keep half of the team's standing relative to its old division
                    old = team_league[t]
                    old_members = [ratings[x] for (l, s), mem in league_members.items() if l == old
                                   and s == last_season.get(t) for x in mem if x in ratings]
                    rel = ratings[t] - (np.mean(old_members) if old_members else self.base)
                    ratings[t] = self._initial_rating(t, lg, season, ratings, league_members, team_league) + 0.5 * rel
                elif not is_cup and last_season.get(t) != season and season:
                    # regress towards league mean at a new season
                    members = [ratings[x] for x in league_members.get((lg, season), set()) if x in ratings and x != t]
                    mean = np.mean(members) if members else self.base
                    ratings[t] = ratings[t] + self.season_regression * (mean - ratings[t])
                if not is_cup:
                    last_season[t] = season
                    team_league[t] = lg
            rh, ra = ratings[row.home], ratings[row.away]
            hadv = 0.0 if bool(row.neutral) else self.home_adv
            exp_h = 1.0 / (1 + 10 ** ((ra - rh - hadv) / 400))
            gd = int(row.fthg - row.ftag)
            score = 1.0 if gd > 0 else (0.5 if gd == 0 else 0.0)
            k = self._k_for({"tournament": getattr(row, "tournament", None)}) if has_t else self.k
            delta = k * gd_multiplier(gd) * (score - exp_h)
            pre_h.append(rh)
            pre_a.append(ra)
            ratings[row.home] = rh + delta
            ratings[row.away] = ra - delta
            post_h.append(ratings[row.home])
            post_a.append(ratings[row.away])
        df["elo_home_pre"], df["elo_away_pre"] = pre_h, pre_a
        df["elo_home_post"], df["elo_away_post"] = post_h, post_a
        df["elo_diff"] = df["elo_home_pre"] - df["elo_away_pre"] + np.where(df["neutral"].fillna(False).astype(bool), 0, self.home_adv)
        self.computed = df
        return df

    def _initial_rating(self, team, league, season, ratings, league_members, team_league) -> float:
        # teams that were in this league last season but not (yet) this season
        seasons = sorted({s for (l, s) in league_members if l == league and s < season})
        if seasons:
            prev = league_members[(league, seasons[-1])]
            cur = league_members.get((league, season), set())
            leavers = [ratings[t] for t in prev - cur if t in ratings]
            if len(leavers) >= 2:
                return float(np.mean(leavers))
            members = [ratings[t] for t in prev if t in ratings]
            if members:
                return float(np.mean(members) - 80)
        return self.base

    # ------------------------------------------------------------------ fit
    def fit(self, matches: pd.DataFrame, as_of: pd.Timestamp | None = None) -> "FootballElo":
        if self.computed is None or len(self.computed) < len(matches[matches["status"] == "final"]) * 0.99:
            self.compute(matches)
        as_of = as_of if as_of is not None else self.computed["date"].max() + pd.Timedelta(seconds=1)
        self.fitted_as_of = as_of
        past = self.computed[self.computed["date"] < as_of]
        if len(past) < 150:
            raise ValueError("too few matches for Elo mapping")
        train = past.iloc[min(100, len(past) // 5):]          # burn-in: early ratings are noisy
        train = train[train["date"] >= as_of - pd.Timedelta(days=1100)]
        y = np.sign(train["fthg"] - train["ftag"]).astype(int)  # -1, 0, 1
        X = (train[["elo_diff"]].to_numpy() / 100.0)
        self._lr = LogisticRegression(C=10.0, max_iter=500).fit(X, y)
        self._sup = LinearRegression().fit(X, (train["fthg"] - train["ftag"]).to_numpy())
        recent = past.groupby("league").tail(400)
        self._total = (recent["fthg"] + recent["ftag"]).groupby(recent["league"]).mean().to_dict()
        self._total["__all__"] = float((recent["fthg"] + recent["ftag"]).mean())
        ht = recent.dropna(subset=["hthg", "htag"])
        if len(ht) >= 100:
            self.ht_share = (float(ht["hthg"].sum() / max(ht["fthg"].sum(), 1)), float(ht["htag"].sum() / max(ht["ftag"].sum(), 1)))
        # ratings as of the cut-off: last post-match rating of each team
        self._ratings, self._team_season, self._team_league = {}, {}, {}
        for side in ("home", "away"):
            last = past.groupby(side).tail(1)
            for r in last.itertuples(index=False):
                t = getattr(r, side)
                d = r.date
                prev = self._ratings.get(t)
                if prev is None or d > prev[1]:
                    self._ratings[t] = (getattr(r, f"elo_{side}_post"), d)
                    self._team_season[t] = str(r.season)
                    self._team_league[t] = str(r.league)
        return self

    def rating(self, team: str) -> float | None:
        r = self._ratings.get(team)
        return None if r is None else float(r[0])

    def ratings_table(self) -> pd.DataFrame:
        return (pd.DataFrame([(t, v[0], v[1], self._team_league.get(t)) for t, v in self._ratings.items()],
                             columns=["team", "elo", "last_match", "league"]).sort_values("elo", ascending=False))

    def predict(self, home: str, away: str, league: str, neutral: bool = False) -> ModelOutput:
        rh, ra = self.rating(home), self.rating(away)
        missing = [t for t, r in ((home, rh), (away, ra)) if r is None]
        if missing:
            return ModelOutput(self.name, self.family, available=False, notes=[f"no Elo rating for {', '.join(missing)}"])
        diff = rh - ra + (0 if neutral else self.home_adv)
        X = np.array([[diff / 100.0]])
        probs = dict(zip(self._lr.classes_, self._lr.predict_proba(X)[0]))
        sup = float(self._sup.predict(X)[0])
        total = float(self._total.get(league, self._total["__all__"]))
        lh, la = max((total + sup) / 2, 0.15), max((total - sup) / 2, 0.15)
        markets = markets_from_lambdas(lh, la, 0.0, self.ht_share)
        ph, pd_, pa = float(probs.get(1, 0)), float(probs.get(0, 0)), float(probs.get(-1, 0))
        markets.update({"1X2:home": ph, "1X2:draw": pd_, "1X2:away": pa, "DC:1X": ph + pd_, "DC:12": ph + pa,
                        "DC:X2": pd_ + pa, "DNB:home": ph / (ph + pa), "DNB:away": pa / (ph + pa)})
        return ModelOutput(self.name, self.family, markets,
                           {"elo_home": rh, "elo_away": ra, "elo_diff": diff, "lambda_home": lh, "lambda_away": la},
                           ["goal markets use Elo-implied supremacy with league-average total goals"])
