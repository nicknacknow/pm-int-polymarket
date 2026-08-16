"""Unit tests for the trades_db SQL builder — no DB, no network.

Ports the polylisten feed_query regression coverage, adapted for asyncpg's
$N positional placeholders. Import-only tests: the module imports asyncpg but
never creates a pool.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))


def test_build_aggregated_sql_no_filter() -> None:
    from clients.trades_db import build_aggregated_sql

    sql, params = build_aggregated_sql(limit=50)
    assert "WHERE" not in sql
    assert params == (50,)


def test_build_aggregated_sql_min_usdc_10000() -> None:
    from clients.trades_db import build_aggregated_sql

    sql, params = build_aggregated_sql(limit=50, min_usdc=10000)
    assert "CASE WHEN side = 0" in sql
    assert params == (10_000_000_000, 50)


def test_build_aggregated_sql_min_usdc_fractional() -> None:
    from clients.trades_db import build_aggregated_sql

    sql, params = build_aggregated_sql(limit=50, min_usdc=100.5)
    assert params == (100_500_000, 50)


def test_market_condition_id_handles_camelcase_drift() -> None:
    from clients.trades_db import market_condition_id

    assert market_condition_id({"conditionId": "0xc"}) == "0xc"
    assert market_condition_id({"condition_id": "0xs", "conditionId": "0xc"}) == "0xs"
    assert market_condition_id({}) == ""
