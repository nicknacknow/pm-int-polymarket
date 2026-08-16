"""Postgres client for pm-trades-db — the aggregated trade feed source.

asyncpg-based (this service is asyncio; polylisten's blocking psycopg2 is a
known flaw deliberately NOT copied here). The pool is created lazily on first
use and kept as a module-level singleton; dispose it with close().

The SQL builder is a faithful port of polylisten's feed_query.py, adapted
from psycopg2's ``%s`` to asyncpg's ``$N`` positional placeholders (asyncpg
rejects ``%s``). The min_usdc filter must be applied in SQL BEFORE the LIMIT —
filtering after the limit made the whale feed (>= $10K) return empty almost
always, because the most recent N rows are mostly dust.
"""

import logging
import os
from typing import Any

import asyncpg

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/trade_store"
)

_pool: asyncpg.Pool | None = None


def market_condition_id(market: dict) -> str:
    """Return a market's condition id, tolerating Gamma's key drift."""
    return str(market.get("condition_id") or market.get("conditionId") or "")


def build_aggregated_sql(limit: int, min_usdc: float = 0) -> tuple[str, tuple[Any, ...]]:
    """Return (sql, params) for the aggregated trade feed query.

    When min_usdc > 0, adds a WHERE clause on the dollar value of the trade
    (BUY uses maker_amount, SELL uses taker_amount; stored in 1e6 units)
    before ORDER BY / LIMIT so the limit applies to already-filtered rows.
    """
    params: list[Any] = []
    where = ""
    if min_usdc > 0:
        where = " WHERE (CASE WHEN side = 0 THEN maker_amount ELSE taker_amount END) >= $1"
        params.append(int(min_usdc * 1_000_000))
    limit_ph = f"${len(params) + 1}"
    sql = (
        "SELECT wallet, token_id, condition_id, side, maker_amount, taker_amount,"
        " trade_timestamp, transaction_hash, block_number"
        " FROM trade_events"
        f"{where}"
        f" ORDER BY trade_timestamp DESC LIMIT {limit_ph}"
    )
    params.append(limit)
    return sql, tuple(params)


async def _get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(DATABASE_URL)
    return _pool


async def get_aggregated_trades(limit: int = 50, min_usdc: float = 0) -> list[dict[str, Any]]:
    """Most recent trades across all events, row-shaped for the feed.

    Row-shaping (ported from polylisten's get_aggregated_trades): side is
    normalized to BUY/SELL, amounts are /1e6 (stored in micro-units), and
    price is derived. Returns [] on any DB error — matches polylisten's
    resilience so a down database never breaks the feed.
    """
    try:
        pool = await _get_pool()
        sql, params = build_aggregated_sql(limit, min_usdc)
        rows = await pool.fetch(sql, *params)

        trades: list[dict[str, Any]] = []
        for row in rows:
            is_buy = row["side"] == 0
            usdc = (row["maker_amount"] if is_buy else row["taker_amount"]) / 1_000_000
            tokens = (row["taker_amount"] if is_buy else row["maker_amount"]) / 1_000_000
            price = usdc / tokens if tokens > 0 else 0
            ts = row["trade_timestamp"]
            trades.append(
                {
                    "wallet": row["wallet"],
                    "token_id": row["token_id"],
                    "condition_id": row["condition_id"],
                    "side": "BUY" if is_buy else "SELL",
                    "usdc": usdc,
                    "tokens": tokens,
                    "price": price,
                    "timestamp": ts.isoformat() if hasattr(ts, "isoformat") else str(ts),
                    "tx": row["transaction_hash"],
                    "block": row["block_number"],
                }
            )
        return trades
    except Exception as exc:
        logger.warning("trades_db: DB error: %s", exc)
        return []


async def close() -> None:
    """Dispose the lazy pool (call from server shutdown)."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None
