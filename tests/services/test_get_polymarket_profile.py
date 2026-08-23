"""Unit tests for the GetPolymarketProfile service — polymarket client monkeypatched.

Covers the dict passthrough and the full to_profile_proto field mapping
(Decimal→str, None→defaults, datetimes→Timestamp). No network, no DB.
"""

import asyncio
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import clients.polymarket as polymarket
import services.get_polymarket_profile as svc
import wallet_pb2
from google.protobuf.timestamp_pb2 import Timestamp

PROFILE = {
    "wallet": "0xabc",
    "profile_status": "public",
    "username": "kai03111",
    "display_name": "Costly-Preparation",
    "created_at": datetime(2024, 1, 1, tzinfo=timezone.utc),
    "total_trades": 42,
    "total_volume": Decimal("123.45"),
    "total_realized_pnl": Decimal("12.34"),
    "win_rate": Decimal("0.50"),
    "avg_pnl_per_trade": Decimal("0.29"),
    "portfolio_value": Decimal("100.00"),
    "last_enriched_at": datetime(2024, 6, 1, 12, 0, tzinfo=timezone.utc),
}


def _stub_fetch(monkeypatch, profile=None) -> AsyncMock:
    mock = AsyncMock(return_value=PROFILE if profile is None else profile)
    monkeypatch.setattr(polymarket, "fetch_profile", mock)
    return mock


def test_get_profile_passthrough(monkeypatch) -> None:
    _stub_fetch(monkeypatch)

    profile = asyncio.run(svc.get_profile("0xabc"))

    assert profile is PROFILE
    assert profile["total_volume"] == Decimal("123.45")


def test_to_profile_proto_maps_all_fields() -> None:
    msg = wallet_pb2.PolymarketProfile(**svc.to_profile_proto(PROFILE))

    assert msg.wallet == "0xabc"
    assert msg.profile_status == "public"
    assert msg.username == "kai03111"
    assert msg.display_name == "Costly-Preparation"
    assert isinstance(msg.created_at, Timestamp)
    assert msg.created_at.seconds > 0
    assert msg.total_trades == 42
    assert msg.total_volume == "123.45"
    assert msg.total_realized_pnl == "12.34"
    assert msg.win_rate == "0.50"
    assert msg.avg_pnl_per_trade == "0.29"
    assert msg.portfolio_value == "100.00"
    assert isinstance(msg.last_enriched_at, Timestamp)
    assert msg.last_enriched_at.seconds > 0


def test_to_profile_proto_none_fields_become_defaults() -> None:
    sparse = {key: None for key in PROFILE}
    sparse["wallet"] = "0xabc"

    msg = wallet_pb2.PolymarketProfile(**svc.to_profile_proto(sparse))

    assert msg.total_trades == 0
    assert msg.total_volume == ""
    assert msg.total_realized_pnl == ""
    assert msg.win_rate == ""
    assert msg.username == ""
    assert isinstance(msg.created_at, Timestamp)
    assert msg.created_at.seconds == 0
