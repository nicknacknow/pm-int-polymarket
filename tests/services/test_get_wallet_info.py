"""Unit tests for the GetWalletInfo service — polygonscan clients monkeypatched.

Covers the gather-with-return_exceptions behaviour, the last_enriched_at
timestamp (including the to_info_proto bug fix) and None/exception fallbacks.
No network, no DB.
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import clients.polygonscan as polygonscan
import services.get_wallet_info as svc
import wallet_pb2
from google.protobuf.timestamp_pb2 import Timestamp


def _stub_clients(monkeypatch, balance="123", tx_count=42) -> tuple[AsyncMock, AsyncMock]:
    balance_mock = AsyncMock(return_value=balance)
    count_mock = AsyncMock(return_value=tx_count)
    monkeypatch.setattr(polygonscan, "get_balance", balance_mock)
    monkeypatch.setattr(polygonscan, "get_tx_count", count_mock)
    return balance_mock, count_mock


def test_get_wallet_info_happy(monkeypatch) -> None:
    _stub_clients(monkeypatch, balance="123", tx_count=42)

    info = asyncio.run(svc.get_wallet_info("0xabc"))

    assert info["wallet"] == "0xabc"
    assert info["polygon_balance"] == "123"
    assert info["tx_count"] == 42
    assert isinstance(info["last_enriched_at"], datetime)


def test_to_info_proto_includes_last_enriched_at(monkeypatch) -> None:
    _stub_clients(monkeypatch, balance="123", tx_count=42)
    info = asyncio.run(svc.get_wallet_info("0xabc"))

    msg = wallet_pb2.WalletInfo(**svc.to_info_proto(info))

    assert isinstance(msg.last_enriched_at, Timestamp)
    assert msg.last_enriched_at.seconds > 0


def test_get_wallet_info_clients_raise(monkeypatch) -> None:
    balance_mock = AsyncMock(side_effect=RuntimeError("boom"))
    count_mock = AsyncMock(side_effect=RuntimeError("boom"))
    monkeypatch.setattr(polygonscan, "get_balance", balance_mock)
    monkeypatch.setattr(polygonscan, "get_tx_count", count_mock)

    info = asyncio.run(svc.get_wallet_info("0xabc"))

    assert info["polygon_balance"] == "0"
    assert info["tx_count"] == 0


def test_get_wallet_info_tx_count_none(monkeypatch) -> None:
    _stub_clients(monkeypatch, balance="123", tx_count=None)

    info = asyncio.run(svc.get_wallet_info("0xabc"))

    assert info["tx_count"] == 0
