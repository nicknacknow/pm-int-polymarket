"""GetWalletInfo service — absorbed from pm-wallet-info.

Fetches wallet basics (Polygon balance, tx count) from polygonscan,
running both calls concurrently. Exceptions from either client fall back
to "0"/0 rather than failing the whole request.
"""

import asyncio
from datetime import datetime, timezone
from typing import Any

import clients.polygonscan as polygonscan

from services._proto import i, s, ts


async def get_wallet_info(wallet: str) -> dict[str, Any]:
    balance, tx_count = await asyncio.gather(
        polygonscan.get_balance(wallet),
        polygonscan.get_tx_count(wallet),
        return_exceptions=True,
    )
    return {
        "wallet": wallet,
        "polygon_balance": s(balance) if not isinstance(balance, Exception) else "0",
        "tx_count": i(tx_count) if not isinstance(tx_count, Exception) else 0,
        "last_enriched_at": datetime.now(timezone.utc),
    }


def to_info_proto(info: dict[str, Any]) -> dict[str, Any]:
    return {
        "wallet": info.get("wallet", ""),
        "polygon_balance": info.get("polygon_balance", "0"),
        "tx_count": info.get("tx_count", 0),
        "last_enriched_at": ts(info.get("last_enriched_at")),
    }
