"""GetEventDetail service — fetch an event with normalized nested markets.

Sourced from polylisten/server.py get_event_detail(). Handles Gamma's
camelCase drift (conditionId/clobTokenIds) via transformers.
"""

from typing import Any

import clients.gamma as gamma
from transformers.get_events import to_internal_event


async def get_event_detail(event_id: int) -> dict[str, Any] | None:
    raw = await gamma.fetch_event_detail(event_id)
    if raw is None:
        return None
    return to_internal_event(raw)


def to_event_proto(event: dict[str, Any]) -> dict[str, Any]:
    from services.get_events import to_event_proto as base

    return base(event)
