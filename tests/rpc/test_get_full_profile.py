"""Unit tests for the GetFullProfile gRPC handler — svc.get_full_profile monkeypatched."""

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import grpc

import services.get_full_profile as svc
from generated import wallet_pb2


class _FakeContext:
    def __init__(self) -> None:
        self.code = None
        self.details = None

    def set_code(self, code) -> None:
        self.code = code

    def set_details(self, details: str) -> None:
        self.details = details


def _info() -> dict:
    return {
        "wallet": "0xabc",
        "polygon_balance": "1.5",
        "tx_count": 7,
        "polymarket": {
            "wallet": "0xabc",
            "profile_status": "ok",
            "username": "nick",
        },
        "enriched_at": datetime.now(timezone.utc),
    }


def test_handle_returns_full_profile_on_success(monkeypatch) -> None:
    from rpc.get_full_profile import handle

    monkeypatch.setattr(svc, "get_full_profile", AsyncMock(return_value=_info()))

    request = wallet_pb2.WalletRequest(wallet="0xabc")
    response = asyncio.run(handle(request, _FakeContext()))

    assert isinstance(response, wallet_pb2.FullProfile)
    assert response.wallet == "0xabc"
    assert response.polygon_balance == "1.5"
    assert response.tx_count == 7
    assert response.polymarket.username == "nick"
    assert response.HasField("enriched_at")


def test_handle_returns_empty_on_exception(monkeypatch) -> None:
    from rpc.get_full_profile import handle

    monkeypatch.setattr(
        svc, "get_full_profile", AsyncMock(side_effect=RuntimeError("boom"))
    )

    ctx = _FakeContext()
    request = wallet_pb2.WalletRequest(wallet="0xabc")
    response = asyncio.run(handle(request, ctx))

    assert isinstance(response, wallet_pb2.FullProfile)
    assert ctx.code == grpc.StatusCode.INTERNAL
    assert ctx.details == "boom"
