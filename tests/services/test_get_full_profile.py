"""Unit tests for the GetFullProfile service — wallet/profile svcs monkeypatched.

Covers happy-path composition, proto mapping, and partial-failure fallbacks.
No network, no DB.
"""

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import services.get_full_profile as svc
import services.get_polymarket_profile as svc_profile
import services.get_wallet_info as svc_wallet
from generated import wallet_pb2

WALLET = "0xabc"

PROFILE = {
    "wallet": WALLET,
    "profile_status": "ok",
    "username": "nick",
    "display_name": "Nick",
    "total_trades": 42,
    "total_volume": "123.45",
    "total_realized_pnl": "9.99",
    "win_rate": "0.62",
    "avg_pnl_per_trade": "0.24",
    "portfolio_value": "1000.5",
}


def _patch_wallet(monkeypatch, value) -> AsyncMock:
    mock = AsyncMock(return_value=value)
    monkeypatch.setattr(svc_wallet, "get_wallet_info", mock)
    return mock


def _patch_profile(monkeypatch, value) -> AsyncMock:
    mock = AsyncMock(return_value=value)
    monkeypatch.setattr(svc_profile, "get_profile", mock)
    return mock


def test_get_full_profile_happy_path(monkeypatch) -> None:
    wallet_info = {
        "wallet": WALLET,
        "polygon_balance": "1.5",
        "tx_count": 7,
        "last_enriched_at": None,
    }
    _patch_wallet(monkeypatch, wallet_info)
    _patch_profile(monkeypatch, PROFILE)

    result = asyncio.run(svc.get_full_profile(WALLET))

    assert result["wallet"] == WALLET
    assert result["polygon_balance"] == "1.5"
    assert result["tx_count"] == 7
    assert result["polymarket"] == PROFILE
    assert isinstance(result["enriched_at"], datetime)
    assert result["enriched_at"].tzinfo is not None


def test_to_full_profile_proto_builds_nested_message(monkeypatch) -> None:
    wallet_info = {
        "wallet": WALLET,
        "polygon_balance": "1.5",
        "tx_count": 7,
        "last_enriched_at": None,
    }
    _patch_wallet(monkeypatch, wallet_info)
    _patch_profile(monkeypatch, PROFILE)

    info = asyncio.run(svc.get_full_profile(WALLET))
    proto = wallet_pb2.FullProfile(**svc.to_full_profile_proto(info))

    assert proto.wallet == WALLET
    assert proto.polygon_balance == "1.5"
    assert proto.tx_count == 7
    assert proto.polymarket.username == "nick"
    assert proto.polymarket.profile_status == "ok"
    assert proto.polymarket.total_trades == 42
    assert proto.HasField("enriched_at")
    assert proto.enriched_at.seconds > 0


def test_get_full_profile_wallet_failure_falls_back(monkeypatch) -> None:
    _patch_wallet(monkeypatch, RuntimeError("polygonscan down"))
    _patch_profile(monkeypatch, PROFILE)

    result = asyncio.run(svc.get_full_profile(WALLET))

    assert result["wallet"] == WALLET
    assert result["polygon_balance"] == ""
    assert result["tx_count"] == 0
    assert result["polymarket"]["profile_status"] == "ok"


def test_get_full_profile_profile_failure_falls_back(monkeypatch) -> None:
    wallet_info = {
        "wallet": WALLET,
        "polygon_balance": "1.5",
        "tx_count": 7,
        "last_enriched_at": None,
    }
    _patch_wallet(monkeypatch, wallet_info)
    _patch_profile(monkeypatch, RuntimeError("polymarket down"))

    result = asyncio.run(svc.get_full_profile(WALLET))

    assert result["wallet"] == WALLET
    assert result["polygon_balance"] == "1.5"
    assert result["polymarket"] == {
        "wallet": WALLET,
        "profile_status": "error",
    }
