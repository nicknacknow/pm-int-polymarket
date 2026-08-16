"""Unit tests for GetEnrichedFeed orchestration — monkeypatched, no DB/network.

Fake trades exercise: a BUY whose condition_id is already in the event map,
a SELL with an unknown condition_id resolved per-trade, an empty
condition_id (must never be resolved), and a sub-threshold trade that the
safety-net filter must drop when min_usdc is set.
"""

import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

FAKE_TRADES = [
    {
        "wallet": "0xw1", "token_id": "tok-a", "condition_id": "0xknown",
        "side": "BUY", "usdc": 50000.0, "tokens": 50.0, "price": 1000.0,
        "timestamp": "2026-08-16T00:00:00+00:00", "tx": "tx1", "block": 1,
    },
    {
        "wallet": "0xw2", "token_id": "tok-b", "condition_id": "0xunknown",
        "side": "SELL", "usdc": 30000.0, "tokens": 30.0, "price": 1000.0,
        "timestamp": "2026-08-16T00:01:00+00:00", "tx": "tx2", "block": 2,
    },
    {
        "wallet": "0xw3", "token_id": "tok-c", "condition_id": "",
        "side": "BUY", "usdc": 20000.0, "tokens": 20.0, "price": 1000.0,
        "timestamp": "2026-08-16T00:02:00+00:00", "tx": "tx3", "block": 3,
    },
    {
        "wallet": "0xw4", "token_id": "tok-d", "condition_id": "0xknown",
        "side": "SELL", "usdc": 500.0, "tokens": 0.5, "price": 1000.0,
        "timestamp": "2026-08-16T00:03:00+00:00", "tx": "tx4", "block": 4,
    },
]


def _seed_event_map(monkeypatch) -> None:
    """Seed the shared event map cache and stub resolve() so no network runs."""
    import services._event_map as event_map

    event_map._cache["map"] = (time.time(), {"0xknown": "Known Event"})

    async def fake_resolve(condition_id: str) -> str:
        return event_map._cache["map"][1].get(condition_id, "")

    monkeypatch.setattr(event_map, "resolve", fake_resolve)


def _patch_clients(monkeypatch) -> None:
    import clients.trades_db as trades_db
    import services.resolve_market_title as rmt

    async def fake_trades(limit: int = 50, min_usdc: float = 0) -> list[dict]:
        return list(FAKE_TRADES)

    async def fake_resolve(condition_id: str, token_id: str) -> str:
        return "Resolved Title" if condition_id == "0xunknown" else ""

    monkeypatch.setattr(trades_db, "get_aggregated_trades", fake_trades)
    monkeypatch.setattr(rmt, "resolve", fake_resolve)
    _seed_event_map(monkeypatch)


def test_get_enriched_feed_enriches_trades(monkeypatch) -> None:
    import services.get_enriched_feed as svc

    _patch_clients(monkeypatch)

    trades = asyncio.run(svc.get_enriched_feed(limit=10, min_usdc=0))

    assert len(trades) == 4
    assert trades[0]["event_title"] == "Known Event"      # BUY, cid in map
    assert trades[1]["event_title"] == "Resolved Title"   # SELL, unknown cid
    assert trades[2]["event_title"] == "Unknown Market"   # empty condition_id
    assert all(t["market_question"] == "" for t in trades)


def test_get_enriched_feed_safety_net_filters(monkeypatch) -> None:
    import services.get_enriched_feed as svc

    _patch_clients(monkeypatch)

    trades = asyncio.run(svc.get_enriched_feed(limit=10, min_usdc=10000))

    # Sub-threshold trade (usdc=500) dropped; order + count preserved.
    assert len(trades) == 3
    assert [t["wallet"] for t in trades] == ["0xw1", "0xw2", "0xw3"]
