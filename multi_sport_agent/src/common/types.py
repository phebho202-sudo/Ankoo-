"""Shared lightweight data structures."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class ModelOutput:
    """Output of one model for one match."""
    model: str
    family: str
    markets: dict[str, float] = field(default_factory=dict)   # market key -> probability
    expected: dict[str, float] = field(default_factory=dict)  # e.g. lambda_home, exp_margin
    notes: list[str] = field(default_factory=list)
    available: bool = True

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Provenance:
    stat: str
    value: object
    source: str
    retrieved_at: str
    url: str | None = None
    note: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class MatchPrediction:
    """Everything the system knows/predicts about one fixture."""
    sport: str
    league: str
    match_id: str
    start_time: str
    home: str
    away: str
    consensus: dict = field(default_factory=dict)        # market -> MarketConsensus.to_dict()
    model_outputs: list = field(default_factory=list)    # ModelOutput.to_dict()
    expected: dict = field(default_factory=dict)         # expected goals/points, most likely score
    notes: list = field(default_factory=list)            # limitations / warnings
    data_quality: dict = field(default_factory=dict)     # score + components
    research: dict = field(default_factory=dict)         # dossier with provenance
    market_prices: dict = field(default_factory=dict)    # market -> decimal odds (if available)
    player_props: list = field(default_factory=list)
    generated_at: str = ""
    model_version: str = ""

    def to_dict(self) -> dict:
        return asdict(self)
