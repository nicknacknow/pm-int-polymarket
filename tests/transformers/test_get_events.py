"""Placeholder — test the title resolver's tier ordering with fake clients."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))


def test_market_condition_id_handles_camelcase_drift() -> None:
    from transformers.get_events import to_internal_event

    raw = {
        "id": 1,
        "title": "BTC Up or Down",
        "markets": [{"conditionId": "0xabc", "clobTokenIds": '["111"]', "question": "Up?"}],
    }
    internal = to_internal_event(raw)
    market = internal["markets"][0]
    assert market["condition_id"] == "0xabc"
    assert market["token_id"] == "111"
    assert market["question"] == "Up?"


def test_market_condition_id_prefers_snake_case() -> None:
    from transformers.get_events import to_internal_event

    raw = {
        "id": 2,
        "title": "Mixed",
        "markets": [{"condition_id": "0xsnake", "conditionId": "0xcamel", "question": "Q"}],
    }
    market = to_internal_event(raw)["markets"][0]
    assert market["condition_id"] == "0xsnake"
