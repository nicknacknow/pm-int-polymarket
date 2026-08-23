"""Unit tests for the polygonscan client — no network.

Parser tests ported from pm-wallet-info TestPolygonscanParsers. Fetch tests
monkeypatch the module-level `_client.get` (AsyncMock) and run the coroutines
via asyncio.run, matching the repo's gamma test style.
"""

import asyncio
import sys
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import clients.polygonscan as polygonscan
from clients.polygonscan import _parse_decimal, _parse_int


class _FakeResponse:
    """Minimal httpx.Response stand-in: raise_for_status + json()."""

    def __init__(self, data):
        self._data = data

    def raise_for_status(self) -> None:
        pass

    def json(self):
        return self._data


def _fresh_cache(monkeypatch) -> None:
    """Reset the module-level cache so tests observe real cache misses."""
    from cache.ttl import TTLCache

    monkeypatch.setattr(polygonscan, "_cache", TTLCache(ttl_seconds=300))


# ---------------------------------------------------------------------------
# parsers (ported from pm-wallet-info TestPolygonscanParsers)
# ---------------------------------------------------------------------------


def test_parse_decimal_string() -> None:
    assert _parse_decimal("1000000000000000000") == Decimal("1000000000000000000")


def test_parse_decimal_none() -> None:
    assert _parse_decimal(None) is None


def test_parse_decimal_invalid() -> None:
    assert _parse_decimal("not-a-number") is None


def test_parse_int_digit_string() -> None:
    assert _parse_int("42") == 42


def test_parse_int_hex() -> None:
    assert _parse_int("0x2a") == 42


def test_parse_int_plain_int() -> None:
    assert _parse_int(42) == 42


def test_parse_int_none() -> None:
    assert _parse_int(None) is None


def test_parse_int_non_numeric_string() -> None:
    assert _parse_int("abc") is None


# ---------------------------------------------------------------------------
# fetch behaviour (network mocked)
# ---------------------------------------------------------------------------


def test_get_balance_sends_apikey_and_returns_wei_string(monkeypatch) -> None:
    _fresh_cache(monkeypatch)
    monkeypatch.setattr(polygonscan, "API_KEY", "test-polygonscan-key")
    mock_get = AsyncMock(return_value=_FakeResponse({"status": "1", "result": "1234567890"}))
    monkeypatch.setattr(polygonscan._client, "get", mock_get)

    balance = asyncio.run(polygonscan.get_balance("0xabc"))

    assert balance == "1234567890"
    assert isinstance(balance, str)
    assert mock_get.call_args.kwargs["params"]["apikey"] == "test-polygonscan-key"
    assert mock_get.call_args.kwargs["params"]["address"] == "0xabc"
    assert mock_get.call_args.kwargs["params"]["module"] == "account"
    assert mock_get.call_args.kwargs["params"]["action"] == "balance"


def test_get_tx_count_parses_hex_to_int(monkeypatch) -> None:
    _fresh_cache(monkeypatch)
    mock_get = AsyncMock(return_value=_FakeResponse({"result": "0x2a"}))
    monkeypatch.setattr(polygonscan._client, "get", mock_get)

    count = asyncio.run(polygonscan.get_tx_count("0xabc"))

    assert count == 42
    assert isinstance(count, int)
    assert mock_get.call_args.kwargs["params"]["module"] == "proxy"
    assert mock_get.call_args.kwargs["params"]["action"] == "eth_getTransactionCount"


def test_non_dict_json_raises_runtime_error_after_retries(monkeypatch) -> None:
    _fresh_cache(monkeypatch)
    mock_get = AsyncMock(return_value=_FakeResponse(["not", "a", "dict"]))
    monkeypatch.setattr(polygonscan._client, "get", mock_get)
    monkeypatch.setattr(polygonscan.asyncio, "sleep", AsyncMock())

    with pytest.raises(RuntimeError):
        asyncio.run(polygonscan.get_balance("0xdef"))

    assert mock_get.call_count == 3


def test_cache_hit_returns_same_value_without_second_call(monkeypatch) -> None:
    _fresh_cache(monkeypatch)
    mock_get = AsyncMock(return_value=_FakeResponse({"status": "1", "result": "999"}))
    monkeypatch.setattr(polygonscan._client, "get", mock_get)

    first = asyncio.run(polygonscan.get_balance("0xabc"))
    second = asyncio.run(polygonscan.get_balance("0xabc"))

    assert first == second == "999"
    assert mock_get.call_count == 1
