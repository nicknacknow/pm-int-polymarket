"""Unit tests for the GetEvents service — gamma.fetch_events monkeypatched.

Covers closed-flag forwarding and the internal event shape produced by
to_internal_event. No network, no DB.
"""

import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import clients.gamma as gamma
import services.get_events as svc

RAW_EVENT = {
    "id": 7,
    "title": "Will it rain?",
    "slug": "will-it-rain",
    "description": "A rainy question.",
    "volume": "1.5",
    "markets": [
        {
            "condition_id": "0xcond",
            "question": "Rain?",
            "outcomes": ["Yes", "No"],
            "yesPrice": "0.42",
            "noPrice": "0.58",
            "volume": 10.0,
            "token_id": "tok-1",
            "closed": False,
        }
    ],
}


def _stub_fetch(monkeypatch) -> AsyncMock:
    mock = AsyncMock(return_value=[RAW_EVENT])
    monkeypatch.setattr(gamma, "fetch_events", mock)
    return mock


def test_get_events_default_forwards_closed_false(monkeypatch) -> None:
    mock = _stub_fetch(monkeypatch)

    asyncio.run(svc.get_events())

    assert mock.await_args.kwargs["closed"] is False


def test_get_events_forwards_closed_true(monkeypatch) -> None:
    mock = _stub_fetch(monkeypatch)

    asyncio.run(svc.get_events(closed=True))

    assert mock.await_args.kwargs["closed"] is True


def test_get_events_returns_internal_event_shape(monkeypatch) -> None:
    _stub_fetch(monkeypatch)

    events = asyncio.run(svc.get_events())

    assert len(events) == 1
    event = events[0]
    assert event["id"] == 7
    assert event["title"] == "Will it rain?"
    assert event["volume"] == 1.5
    assert event["markets"][0]["condition_id"] == "0xcond"
    assert event["markets"][0]["yes_price"] == "0.42"
