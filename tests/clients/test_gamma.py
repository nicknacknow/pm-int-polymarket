"""Unit tests for the Gamma client — mocked HTTP, no network.

Each test starts with a fresh module cache so cache-key behavior is
observable through the mocked `_client.get` call count.
"""

import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import clients.gamma as gamma


def _fresh_cache(monkeypatch) -> None:
    """Reset the module-level cache so tests observe real cache misses."""
    from cache.ttl import TTLCache

    monkeypatch.setattr(gamma, "_cache", TTLCache(ttl_seconds=300))


class _FakeResponse:
    """Minimal httpx.Response stand-in: raise_for_status + json()."""

    def __init__(self, data) -> None:
        self._data = data

    def raise_for_status(self) -> None:
        pass

    def json(self):
        return self._data


def _stub_get(monkeypatch, data=None) -> AsyncMock:
    """Replace `_client.get` with an AsyncMock returning a fake response."""
    _fresh_cache(monkeypatch)
    mock = AsyncMock(return_value=_FakeResponse(data))
    monkeypatch.setattr(gamma._client, "get", mock)
    return mock


def test_fetch_events_default_sends_closed_false(monkeypatch) -> None:
    mock = _stub_get(monkeypatch)

    asyncio.run(gamma.fetch_events())

    assert mock.call_count == 1
    assert mock.call_args.kwargs["params"]["closed"] == "false"


def test_fetch_events_closed_true_sends_closed_true(monkeypatch) -> None:
    mock = _stub_get(monkeypatch)

    asyncio.run(gamma.fetch_events(closed=True))

    assert mock.call_args.kwargs["params"]["closed"] == "true"


def test_fetch_events_closed_flag_uses_distinct_cache_key(monkeypatch) -> None:
    mock = _stub_get(monkeypatch)

    asyncio.run(gamma.fetch_events())
    asyncio.run(gamma.fetch_events(closed=True))

    # Different `closed` values produce different cache keys → two HTTP calls.
    assert mock.call_count == 2


def test_fetch_events_sorts_by_volume_desc(monkeypatch) -> None:
    _fresh_cache(monkeypatch)
    mock = AsyncMock(
        return_value=_FakeResponse(
            [
                {"id": 1, "volume": "10.5"},
                {"id": 2, "volume": None},
                {"id": 3, "volume": "200"},
            ]
        )
    )
    monkeypatch.setattr(gamma._client, "get", mock)

    events = asyncio.run(gamma.fetch_events())

    assert [e["id"] for e in events] == [3, 1, 2]
