"""GetEnrichedFeed service — trades enriched with event titles in one call.

The chunky-contract heart: consumers get the complete picture, never
make per-trade title requests. Sourced from polylisten's
get_enriched_feed() + get_aggregated_trades().
"""

import time
from typing import Any

import clients.trades_db as trades_db
from services import _event_map, resolve_market_title


async def _get_event_map() -> dict[str, str]:
    """Return the shared condition_id → event-title map.

    The returned dict IS the object cached by _event_map (TTL 120s), so
    titles written into it during this call persist for the cache TTL —
    matching polylisten, where get_condition_event_map() hands out the
    cached dict and resolved titles survive until the next rebuild.
    """
    entry = _event_map._cache.get("map")
    if not entry or time.time() - entry[0] >= _event_map.TTL_SECONDS:
        # Refresh the map if stale; resolve("") returns "" for an unknown cid
        # but triggers a rebuild when the cache is cold or expired.
        await _event_map.resolve("")
        entry = _event_map._cache.get("map")
    return entry[1] if entry else {}


async def get_enriched_feed(limit: int = 100, min_usdc: float = 0) -> list[dict[str, Any]]:
    """Return recent trades enriched with event_title + market_question.

    Raw rows come from pm-trades-db Postgres via clients.trades_db, shaped
    with BUY/SELL + /1e6 scaling + derived price. Each trade's condition_id
    is resolved to a human-readable event title using the shared _event_map
    (TTL 120s), with per-trade resolution for cids the map doesn't know.
    """
    raw_trades = await trades_db.get_aggregated_trades(limit=limit, min_usdc=min_usdc)
    if not raw_trades:
        return []

    # Belt-and-braces: SQL now filters before LIMIT; keep as safety net.
    if min_usdc > 0:
        raw_trades = [t for t in raw_trades if t.get("usdc", 0) >= min_usdc]

    event_map = await _get_event_map()

    # Collect condition_ids not in the cached map for targeted resolution.
    # Per-trade resolution goes through the trade's token_id (clob matches
    # exactly); Gamma's /markets?condition_id= fuzzy-matches unknown ids and
    # can return a WRONG market — never use it for arbitrary cids.
    missing_cids = list({
        t["condition_id"]
        for t in raw_trades
        if t.get("condition_id") and t["condition_id"] not in event_map
    })

    if missing_cids:
        for t in raw_trades:
            cid = t.get("condition_id", "")
            if cid in missing_cids and t.get("token_id"):
                title = await resolve_market_title.resolve(cid, t["token_id"])
                if title:
                    event_map[cid] = title
                    missing_cids.remove(cid)
        for cid in missing_cids:
            title = await _event_map.resolve(cid)
            if title:
                event_map[cid] = title

    enriched: list[dict[str, Any]] = []
    for t in raw_trades:
        cid = t.get("condition_id", "")
        t["event_title"] = event_map.get(cid, "Unknown Market")
        t["market_question"] = ""
        enriched.append(t)
    return enriched


def to_trade_proto(trade: dict[str, Any]) -> dict[str, Any]:
    return {
        "wallet": trade.get("wallet", ""),
        "token_id": trade.get("token_id", ""),
        "condition_id": trade.get("condition_id", ""),
        "side": trade.get("side", ""),
        "usdc": float(trade.get("usdc", 0)),
        "price": float(trade.get("price", 0)),
        "timestamp": trade.get("timestamp", ""),
        "tx": trade.get("tx", ""),
        "event_title": trade.get("event_title", ""),
        "market_question": trade.get("market_question", ""),
    }
