"""GetEnrichedFeed service — trades enriched with event titles in one call.

The chunky-contract heart: consumers get the complete picture, never
make per-trade title requests. Sourced from polylisten's
get_enriched_feed() + get_aggregated_trades().
"""

from typing import Any

import clients.data_api as data_api
from services import _event_map, resolve_market_title


async def get_enriched_feed(limit: int = 100, min_usdc: float = 0) -> list[dict[str, Any]]:
    """Return recent trades enriched with event_title + market_question.

    NOTE: requires a trade source (pm-trades-db Postgres). Until the DB
    client is wired, returns []. See TODO below.
    """
    # TODO: add clients/trades_db.py wrapping pm-trades-db's Postgres
    # (SELECT recent trades ORDER BY trade_timestamp DESC LIMIT %s, with
    # the min_usdc CASE-WHEN filter from feed_query.build_aggregated_sql).
    raw_trades: list[dict[str, Any]] = []

    enriched: list[dict[str, Any]] = []
    for t in raw_trades:
        cid = t.get("condition_id", "")
        title = await resolve_market_title.resolve(cid, t.get("token_id", ""))
        t["event_title"] = title or "Unknown Market"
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
