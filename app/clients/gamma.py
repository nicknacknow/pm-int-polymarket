"""Gamma API client — gamma-api.polymarket.com.

Shared HTTP client for event/market metadata. Caches responses with TTL.
"""

from typing import Any

import httpx

from cache.ttl import TTLCache

BASE = "https://gamma-api.polymarket.com"
_cache = TTLCache(ttl_seconds=300)
_client = httpx.AsyncClient(timeout=15.0)


async def _get(path: str, params: dict[str, Any] | None = None) -> Any:
    key = f"{path}?{params}"
    cached = _cache.get(key)
    if cached is not None:
        return cached
    resp = await _client.get(f"{BASE}{path}", params=params, headers={"Accept": "application/json"})
    resp.raise_for_status()
    data = resp.json()
    _cache.set(key, data)
    return data


async def fetch_events(limit: int = 20, offset: int = 0, closed: bool = False) -> list[dict[str, Any]]:
    params = {"limit": limit, "offset": offset, "closed": "true" if closed else "false"}
    data = await _get("/events", params)
    if isinstance(data, list):
        data.sort(key=lambda e: float(e.get("volume", 0) or 0), reverse=True)
    return data or []


async def fetch_event_detail(event_id: int) -> dict[str, Any] | None:
    data = await _get(f"/events/{event_id}")
    return data if isinstance(data, dict) else None
