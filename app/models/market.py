"""Internal market model — the clean representation shared across layers."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Market:
    condition_id: str = ""
    question: str = ""
    outcomes: list[str] = field(default_factory=list)
    yes_price: str = ""
    no_price: str = ""
    volume: float = 0.0
    token_id: str = ""
    closed: bool = False


@dataclass
class Event:
    id: int | None = None
    title: str = ""
    slug: str = ""
    description: str = ""
    volume: float = 0.0
    markets: list[Market] = field(default_factory=list)
