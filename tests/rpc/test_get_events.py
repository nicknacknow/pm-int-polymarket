"""Unit tests for the GetEvents gRPC handler — svc.get_events monkeypatched.

Verifies the handler threads `request.closed` through to the service.
"""

import asyncio
import sys
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import services.get_events as svc
from generated import market_data_pb2


class _FakeContext:
    def __init__(self) -> None:
        self.code = None
        self.details = None

    def set_code(self, code) -> None:
        self.code = code

    def set_details(self, details: str) -> None:
        self.details = details


def _patch_svc(monkeypatch) -> AsyncMock:
    mock = AsyncMock(return_value=[])
    monkeypatch.setattr(svc, "get_events", mock)
    return mock


def test_handle_forwards_closed_true(monkeypatch) -> None:
    from rpc.get_events import handle

    mock = _patch_svc(monkeypatch)
    request = market_data_pb2.GetEventsRequest(limit=20, offset=0, closed=True)

    response = asyncio.run(handle(request, _FakeContext()))

    assert mock.await_args.kwargs["closed"] is True
    assert len(response.events) == 0


def test_handle_defaults_closed_false(monkeypatch) -> None:
    from rpc.get_events import handle

    mock = _patch_svc(monkeypatch)
    request = market_data_pb2.GetEventsRequest()

    asyncio.run(handle(request, _FakeContext()))

    assert mock.await_args.kwargs["closed"] is False
