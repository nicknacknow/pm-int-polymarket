"""GetPolymarketProfile service — absorbed from pm-wallet-info.

Fetches a wallet's Polymarket profile (username, P&L, win rate, volume)
via the profile/positions endpoints. TODO: port the full retry + parsing
logic from pm-wallet-info app/api/polymarket.py.
"""

from typing import Any


async def get_profile(wallet: str) -> dict[str, Any]:
    # TODO: port from pm-wallet-info app/api/polymarket.py — profile,
    # closed positions, portfolio value endpoints with retry/backoff.
    return {
        "wallet": wallet,
        "profile_status": "pending",
        "username": "",
        "display_name": "",
        "total_trades": 0,
        "total_volume": "0",
        "total_realized_pnl": "0",
        "win_rate": "0",
        "avg_pnl_per_trade": "0",
        "portfolio_value": "0",
    }


def to_profile_proto(profile: dict[str, Any]) -> dict[str, Any]:
    return {
        "wallet": profile.get("wallet", ""),
        "profile_status": profile.get("profile_status", ""),
        "username": profile.get("username", ""),
        "display_name": profile.get("display_name", ""),
        "total_trades": profile.get("total_trades", 0),
        "total_volume": profile.get("total_volume", "0"),
        "total_realized_pnl": profile.get("total_realized_pnl", "0"),
        "win_rate": profile.get("win_rate", "0"),
        "avg_pnl_per_trade": profile.get("avg_pnl_per_trade", "0"),
        "portfolio_value": profile.get("portfolio_value", "0"),
    }
