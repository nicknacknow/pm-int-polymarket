"""CLOB API client — clob.polymarket.com.

markets-by-token serves ACTIVE markets only. NOTE: /markets?token_id=
returns an unfiltered 1000-item dump — do not use it for title resolution.
"""

from typing import Any

import httpx

from cache.ttl import TTLCache

BASE = "https://clob.polymarket.com"
_cache = TTLCache(ttl_seconds=300)
_client = httpx.AsyncClient(timeout=15.0)


async def market_title_by_token(token_id: str) -> str:
    cached = _cache.get(f"bytoken:{token_id}")
    if cached is not None:
        return cached
    try:
        resp = await _client.get(f"{BASE}/markets-by-token/{token_id}")
        resp.raise_for_status()
        info = resp.json()
        title = info.get("question", "").strip() if isinstance(info, dict) else ""
    except Exception:
        title = ""
    _cache.set(f"bytoken:{token_id}", title)
    return title
