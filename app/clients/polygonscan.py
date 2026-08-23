"""PolygonScan client — MATIC balance and tx count for a wallet.

Absorbed from pm-wallet-info app/api/polygonscan.py. Plain dict returns;
callers enrich with timestamps. Successful responses cached in-memory for 300s.
"""

from __future__ import annotations

import asyncio
import logging
import os
from decimal import Decimal, InvalidOperation
from typing import Any

import httpx

from cache.ttl import TTLCache

BASE = "https://api.polygonscan.com/api"
API_KEY = os.getenv("POLYGONSCAN_API_KEY", "")

# Retries + initial attempt = 3 total GETs before RuntimeError.
HTTP_MAX_RETRIES = 2

logger = logging.getLogger(__name__)

_cache = TTLCache(ttl_seconds=300)
_client = httpx.AsyncClient(timeout=15.0)


def _parse_decimal(value: Any) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError):
        return None


def _parse_int(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        # hex tx count from eth_getTransactionCount
        if value.startswith("0x"):
            try:
                return int(value, 16)
            except ValueError:
                return None
        if value.isdigit():
            return int(value)
    return None


async def _fetch(params: dict[str, Any], label: str) -> dict[str, Any]:
    """GET with exponential backoff. Caches successful responses."""
    key = f"{label}:{params}"
    cached = _cache.get(key)
    if cached is not None:
        return cached

    last: Exception | None = None
    for attempt in range(HTTP_MAX_RETRIES + 1):
        try:
            resp = await _client.get(BASE, params=params)
            resp.raise_for_status()
            data = resp.json()
            if not isinstance(data, dict):
                raise ValueError(f"Unexpected response shape for {label}: {type(data)}")
            _cache.set(key, data)
            return data
        except (httpx.HTTPError, ValueError) as exc:
            last = exc
            if attempt < HTTP_MAX_RETRIES:
                wait = 2**attempt
                logger.warning(
                    "polygonscan %s attempt %d failed (%s), retry in %ds",
                    label,
                    attempt,
                    exc,
                    wait,
                )
                await asyncio.sleep(wait)
    raise RuntimeError(
        f"polygonscan {label} failed after {HTTP_MAX_RETRIES + 1} attempts"
    ) from last


async def get_balance(address: str) -> str:
    """Return MATIC/ETH balance for an address (raw wei as string)."""
    params = {
        "module": "account",
        "action": "balance",
        "address": address,
        "tag": "latest",
        "apikey": API_KEY,
    }
    data = await _fetch(params, "balance")
    return str(data.get("result"))


async def get_tx_count(address: str) -> int:
    """Return tx count for an address (proxy eth_getTransactionCount)."""
    params = {
        "module": "proxy",
        "action": "eth_getTransactionCount",
        "address": address,
        "tag": "latest",
        "apikey": API_KEY,
    }
    data = await _fetch(params, "txcount")
    return _parse_int(data.get("result"))
