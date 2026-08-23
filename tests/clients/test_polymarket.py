"""Unit tests for the Polymarket profile client — no network calls.

Parser coverage ported from pm-wallet-info tests/test_api_parsers.py; the
fetch_profile tests monkeypatch clients.polymarket._get_with_retry with
AsyncMock so nothing touches the network.
"""

import asyncio
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from clients import polymarket  # noqa: E402
from clients.polymarket import (  # noqa: E402
    _active_count,
    _dec,
    _extract_positions,
    _extract_profile_entry,
    _parse_dt,
    _sum_field,
    fetch_profile,
)


@pytest.fixture(autouse=True)
def _fresh_cache():
    """Reset the module-level TTL cache so tests never see stale profiles."""
    polymarket._cache = polymarket.TTLCache(ttl_seconds=300)
    yield


class TestPolymarketParsers:
    """Parser semantics preserved from pm-wallet-info."""

    # -- _extract_profile_entry --------------------------------------------

    def test_extract_profile_list(self):
        payload = [{"name": "alice", "pseudonym": "Alice"}]
        assert _extract_profile_entry(payload)["name"] == "alice"

    def test_extract_profile_dict_direct(self):
        payload = {"name": "bob"}
        assert _extract_profile_entry(payload)["name"] == "bob"

    def test_extract_profile_dict_with_data(self):
        payload = {"data": [{"name": "carol"}]}
        assert _extract_profile_entry(payload)["name"] == "carol"

    def test_extract_profile_empty_list(self):
        assert _extract_profile_entry([]) == {}

    def test_extract_profile_none(self):
        assert _extract_profile_entry(None) == {}

    # -- _extract_positions -------------------------------------------------

    def test_extract_positions_list(self):
        payload = [{"currentValue": "10"}, {"currentValue": "20"}]
        assert len(_extract_positions(payload)) == 2

    def test_extract_positions_dict_with_data(self):
        payload = {"data": [{"currentValue": "5"}]}
        assert len(_extract_positions(payload)) == 1

    def test_extract_positions_dict_with_positions(self):
        payload = {"positions": [{"currentValue": "7"}]}
        assert len(_extract_positions(payload)) == 1

    def test_extract_positions_dict_with_results(self):
        payload = {"results": [{"currentValue": "9"}]}
        assert len(_extract_positions(payload)) == 1

    def test_extract_positions_empty(self):
        assert _extract_positions([]) == []

    def test_extract_positions_dict_no_known_key(self):
        assert _extract_positions({"other": [{"currentValue": "1"}]}) == []

    def test_extract_positions_non_dict_non_list(self):
        assert _extract_positions("nope") == []

    # -- _sum_field ----------------------------------------------------------

    def test_sum_field_basic(self):
        entries = [{"cashPnl": "10.5"}, {"cashPnl": "5.5"}]
        assert _sum_field(entries, "cashPnl") == Decimal("16.0")

    def test_sum_field_with_none(self):
        entries = [{"cashPnl": "10"}, {"cashPnl": None}]
        assert _sum_field(entries, "cashPnl") == Decimal("10")

    def test_sum_field_all_missing(self):
        entries = [{"other": "10"}]
        assert _sum_field(entries, "cashPnl") is None

    def test_sum_field_empty(self):
        assert _sum_field([], "cashPnl") is None

    # -- _active_count -------------------------------------------------------

    def test_active_count_basic(self):
        entries = [
            {"currentValue": "100"},
            {"currentValue": "0"},
            {"currentValue": "50"},
        ]
        assert _active_count(entries) == 2

    def test_active_count_all_zero(self):
        entries = [{"currentValue": "0"}, {"currentValue": "0"}]
        assert _active_count(entries) == 0

    def test_active_count_no_value_field(self):
        entries = [{"other": "10"}]
        assert _active_count(entries) is None

    # -- _parse_dt -----------------------------------------------------------

    def test_parse_dt_iso(self):
        dt = _parse_dt("2024-01-15T12:00:00Z")
        assert dt is not None
        assert dt.year == 2024

    def test_parse_dt_none(self):
        assert _parse_dt(None) is None

    def test_parse_dt_empty_string(self):
        assert _parse_dt("") is None

    # -- _dec ----------------------------------------------------------------

    def test_dec_valid(self):
        assert _dec("123.45") == Decimal("123.45")

    def test_dec_none(self):
        assert _dec(None) is None

    def test_dec_invalid(self):
        assert _dec("not-a-number") is None


class TestFetchProfile:
    """fetch_profile returns a plain dict via the 3-way gather."""

    def test_happy_path(self):
        async def fake_get(client, url, params, label):
            if label == "profile":
                return [{"name": "kai", "pseudonym": "Kai", "createdAt": "2024-01-15T12:00:00Z"}]
            if label == "closed-positions":
                return {
                    "data": [
                        {"totalBought": "10", "realizedPnl": "2"},
                        {"totalBought": "20", "realizedPnl": "-1"},
                    ]
                }
            return [{"value": "123.45"}]

        with patch.object(polymarket, "_get_with_retry", new=AsyncMock(side_effect=fake_get)):
            result = asyncio.run(fetch_profile("0xabc"))

        assert result["profile_status"] == "public"
        assert result["username"] == "kai"
        assert result["display_name"] == "Kai"
        assert result["created_at"] == datetime(2024, 1, 15, 12, 0, tzinfo=timezone.utc)
        assert result["total_trades"] == 2
        assert result["total_volume"] == Decimal("30")
        assert result["total_realized_pnl"] == Decimal("1")
        assert result["win_rate"] == Decimal("0.5")
        assert result["avg_pnl_per_trade"] == Decimal("0.5")
        assert result["portfolio_value"] == Decimal("123.45")
        assert isinstance(result["last_enriched_at"], datetime)

    def test_profile_404_is_private_or_missing(self):
        async def fake_get(client, url, params, label):
            if label == "profile":
                raise httpx.HTTPStatusError(
                    "404 Not Found",
                    request=httpx.Request("GET", url),
                    response=httpx.Response(404),
                )
            if label == "closed-positions":
                return {"data": [{"totalBought": "5", "realizedPnl": "1"}]}
            return [{"value": "1.0"}]

        with patch.object(polymarket, "_get_with_retry", new=AsyncMock(side_effect=fake_get)):
            result = asyncio.run(fetch_profile("0x404"))

        assert result["profile_status"] == "private_or_missing"
        assert result["username"] is None
        assert result["created_at"] is None

    def test_profile_other_error(self):
        async def fake_get(client, url, params, label):
            if label == "profile":
                raise httpx.ConnectError("connection refused")
            if label == "closed-positions":
                return {"data": []}
            return [{"value": "1.0"}]

        with patch.object(polymarket, "_get_with_retry", new=AsyncMock(side_effect=fake_get)):
            result = asyncio.run(fetch_profile("0xerr"))

        assert result["profile_status"] == "error"
        assert result["username"] is None

    def test_empty_positions_none_totals(self):
        async def fake_get(client, url, params, label):
            if label == "profile":
                return [{"name": "kai"}]
            if label == "closed-positions":
                return {"data": []}
            return [{"value": "50"}]

        with patch.object(polymarket, "_get_with_retry", new=AsyncMock(side_effect=fake_get)):
            result = asyncio.run(fetch_profile("0xempty"))

        assert result["total_trades"] == 0
        assert result["total_volume"] is None
        assert result["total_realized_pnl"] is None
        assert result["win_rate"] is None
        assert result["avg_pnl_per_trade"] is None
        assert result["portfolio_value"] == Decimal("50")
