"""Shared condition_id -> event_title map with TTL cache.

Sourced from polylisten/server.py _build_condition_event_map() +
get_condition_event_map(). Handles Gamma's camelCase key drift.
"""

import time

import clients.gamma as gamma
from transformers.get_events import to_internal_event

TTL_SECONDS = 120
_cache: dict[str, tuple[float, dict[str, str]]] = {}


def market_condition_id(market: dict) -> str:
    """Return a market's condition id, tolerating Gamma's key drift."""
    return str(market.get("condition_id") or market.get("conditionId") or "")


async def resolve(condition_id: str) -> str:
    """Resolve a title, building + refreshing the top-200 map as needed."""
    now = time.time()
    entry = _cache.get("map")
    if entry and now - entry[0] < TTL_SECONDS:
        return entry[1].get(condition_id, "")

    result: dict[str, str] = {}
    try:
        events = await gamma.fetch_events(limit=200, offset=0)
        for ev in events:
            internal = to_internal_event(ev)
            title = internal.get("title", "").strip()
            for m in internal.get("markets", []):
                cid = m.get("condition_id", "")
                if cid:
                    result[cid] = title
    except Exception:
        pass
    _cache["map"] = (time.time(), result)
    return result.get(condition_id, "")
