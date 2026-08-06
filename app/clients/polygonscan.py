"""PolygonScan client — absorbed from pm-wallet-info app/api/polygonscan.py."""

from typing import Any

import httpx

BASE = "https://api.polygonscan.com"
_client = httpx.AsyncClient(timeout=15.0)


async def get_balance(address: str) -> str:
    """Return MATIC/ETH balance for an address (wei as string)."""
    # TODO: wire PolygonScan API key via env; absorb retry logic from pm-wallet-info
    return "0"
