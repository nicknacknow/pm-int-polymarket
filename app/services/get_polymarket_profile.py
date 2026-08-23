"""GetPolymarketProfile service — absorbed from pm-wallet-info.

Fetches a wallet's Polymarket profile (username, P&L, win rate, volume)
via the ported polymarket client and maps it to the proto shape. Decimal /
None / datetime values from the client are normalised by the _proto helpers.
"""

from typing import Any

import clients.polymarket as polymarket

from services._proto import i, s, ts


async def get_profile(wallet: str) -> dict[str, Any]:
    profile = await polymarket.fetch_profile(wallet)
    return profile


def to_profile_proto(profile: dict[str, Any]) -> dict[str, Any]:
    return {
        "wallet": s(profile.get("wallet")),
        "profile_status": s(profile.get("profile_status")),
        "username": s(profile.get("username")),
        "display_name": s(profile.get("display_name")),
        "created_at": ts(profile.get("created_at")),
        "total_trades": i(profile.get("total_trades")),
        "total_volume": s(profile.get("total_volume")),
        "total_realized_pnl": s(profile.get("total_realized_pnl")),
        "win_rate": s(profile.get("win_rate")),
        "avg_pnl_per_trade": s(profile.get("avg_pnl_per_trade")),
        "portfolio_value": s(profile.get("portfolio_value")),
        "last_enriched_at": ts(profile.get("last_enriched_at")),
    }
