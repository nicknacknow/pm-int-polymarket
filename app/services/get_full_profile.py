"""GetFullProfile service — composes wallet info + Polymarket profile.

Aggregates both wallet services concurrently; each failure degrades to a
stub so one broken upstream never kills the whole RPC.
"""

import asyncio
from datetime import datetime, timezone
from typing import Any

import services.get_polymarket_profile as svc_profile
import services.get_wallet_info as svc_wallet
from services._proto import ts


async def get_full_profile(wallet: str) -> dict[str, Any]:
    wallet_result, profile_result = await asyncio.gather(
        svc_wallet.get_wallet_info(wallet),
        svc_profile.get_profile(wallet),
        return_exceptions=True,
    )

    if isinstance(wallet_result, Exception):
        wallet_info = {
            "wallet": wallet,
            "polygon_balance": "",
            "tx_count": 0,
        }
    else:
        wallet_info = wallet_result

    if isinstance(profile_result, Exception):
        profile = {"wallet": wallet, "profile_status": "error"}
    else:
        profile = profile_result

    return {
        "wallet": wallet,
        "polygon_balance": wallet_info.get("polygon_balance", ""),
        "tx_count": wallet_info.get("tx_count", 0),
        "polymarket": profile,
        "enriched_at": datetime.now(timezone.utc),
    }


def to_full_profile_proto(profile: dict[str, Any]) -> dict[str, Any]:
    return {
        "wallet": profile.get("wallet", ""),
        "polygon_balance": profile.get("polygon_balance", ""),
        "tx_count": profile.get("tx_count", 0),
        "polymarket": svc_profile.to_profile_proto(profile["polymarket"]),
        "enriched_at": ts(profile["enriched_at"]),
    }
