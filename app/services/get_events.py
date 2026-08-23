"""GetEvents service — fetch events from Gamma, sorted by volume.

Sourced from polylisten/server.py get_events() + _build_condition_event_map().
Handles Gamma's camelCase field drift via transformers.
"""

from typing import Any

import clients.gamma as gamma
from transformers.get_events import to_internal_event


async def get_events(limit: int = 20, offset: int = 0, closed: bool = False) -> list[dict[str, Any]]:
    """Return events with nested markets, normalized to internal model."""
    raw = await gamma.fetch_events(limit=limit, offset=offset, closed=closed)
    return [to_internal_event(ev) for ev in raw]


def to_event_proto(event: dict[str, Any]) -> dict[str, Any]:
    """Convert internal event dict to a proto-keyword dict."""
    return {
        "id": event.get("id"),
        "title": event.get("title", ""),
        "slug": event.get("slug", ""),
        "description": (event.get("description") or "")[:300],
        "volume": str(event.get("volume", 0)),
        "markets": [
            {
                "condition_id": m.get("condition_id", ""),
                "question": m.get("question", ""),
                "outcomes": m.get("outcomes", []),
                "yes_price": m.get("yes_price", ""),
                "no_price": m.get("no_price", ""),
                "volume": str(m.get("volume", 0)),
                "token_id": m.get("token_id", ""),
                "closed": m.get("closed", False),
            }
            for m in event.get("markets", [])
        ],
    }
