"""Transform a raw Gamma event payload into the internal Event model.

Handles Gamma's camelCase field drift (conditionId vs condition_id,
clobTokenIds vs token_id) — the source of the 'Unknown Market' bug.
"""

from typing import Any

from models.market import Market


def _normalize_condition_id(market: dict[str, Any]) -> str:
    return str(market.get("condition_id") or market.get("conditionId") or "")


def _normalize_token_id(market: dict[str, Any]) -> str:
    raw = market.get("token_id") or market.get("clobTokenIds")
    if isinstance(raw, str):
        import json
        try:
            ids = json.loads(raw)
            return str(ids[0]) if ids else ""
        except Exception:
            return ""
    if isinstance(raw, list):
        return str(raw[0]) if raw else ""
    return str(raw or "")


def to_internal_event(raw: dict[str, Any]) -> dict[str, Any]:
    """Convert a raw Gamma event payload to the internal Event dict."""
    markets: list[dict[str, Any]] = []
    for m in raw.get("markets") or []:
        markets.append(
            {
                "condition_id": _normalize_condition_id(m),
                "question": m.get("question", ""),
                "outcomes": m.get("outcomes", []),
                "yes_price": m.get("yesPrice") or m.get("outcomePrices", ""),
                "no_price": m.get("noPrice") or "",
                "volume": float(m.get("volume", 0) or 0),
                "token_id": _normalize_token_id(m),
                "closed": bool(m.get("closed", False)),
            }
        )
    return {
        "id": raw.get("id"),
        "title": (raw.get("title") or "Unknown Event").strip(),
        "slug": raw.get("slug", ""),
        "description": raw.get("description", ""),
        "volume": float(raw.get("volume", 0) or 0),
        "markets": markets,
    }
