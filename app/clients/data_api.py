"""data-api client — data-api.polymarket.com.

Serves the crypto 'Up or Down' markets (BTC/ETH 5m/15m) that Gamma's
market query cannot match. Returns the exact title for a condition_id.
"""

from typing import Any

import httpx

from cache.ttl import TTLCache

BASE = "https://data-api.polymarket.com"
_cache = TTLCache(ttl_seconds=300)
_client = httpx.AsyncClient(timeout=15.0)


async def title_by_condition(condition_id: str) -> str:
    cached = _cache.get(f"title:{condition_id}")
    if cached is not None:
        return cached
    try:
        resp = await _client.get(
            f"{BASE}/trades",
            params={"condition_id": condition_id, "limit": 1},
        )
        resp.raise_for_status()
        data = resp.json()
        title = data[0].get("title", "").strip() if isinstance(data, list) and data else ""
    except Exception:
        title = ""
    _cache.set(f"title:{condition_id}", title)
    return title
