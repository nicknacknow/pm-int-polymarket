"""ResolveMarketTitle service — the 3-tier title resolver.

Tier 1: clob /markets-by-token/{token}  (active markets)
Tier 2: data-api /trades?condition_id=  (crypto Up/Down markets Gamma can't match)
Tier 3: Gamma top-200 event map + targeted lookup

Sourced from polylisten/server.py _resolve_market_title(). The Gamma
/markets?condition_id= endpoint fuzzy-matches unknown ids and returns a
WRONG market — never use it for arbitrary cids.
"""

from typing import Any


async def resolve(condition_id: str, token_id: str) -> str:
    """Resolve a market title for a trade, trying reliable sources in order."""
    import clients.clob as clob
    import clients.data_api as data_api
    import services._event_map as event_map

    # Tier 1: active markets
    title = await clob.market_title_by_token(token_id)
    if title:
        return title

    # Tier 2: crypto Up/Down markets
    title = await data_api.title_by_condition(condition_id)
    if title:
        return title

    # Tier 3: cached Gamma event map + targeted resolution
    return await event_map.resolve(condition_id)
