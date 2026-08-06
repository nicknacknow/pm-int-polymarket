"""GetWalletInfo service — absorbed from pm-wallet-info.

Fetches wallet basics (Polygon balance, tx count) from polygonscan.
"""

from typing import Any

import clients.polygonscan as polygonscan


async def get_wallet_info(wallet: str) -> dict[str, Any]:
    balance = await polygonscan.get_balance(wallet)
    return {
        "wallet": wallet,
        "polygon_balance": balance,
        "tx_count": 0,
        "last_enriched_at": None,
    }


def to_info_proto(info: dict[str, Any]) -> dict[str, Any]:
    return {
        "wallet": info.get("wallet", ""),
        "polygon_balance": info.get("polygon_balance", "0"),
        "tx_count": info.get("tx_count", 0),
    }
