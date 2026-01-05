from __future__ import annotations

import datetime as dt

from cherryquant.adapters.data_adapter.base import DataAdapter, KlineRecord
from cherryquant.services.market_data_service import MarketDataService


class _EmptyAdapter(DataAdapter):
    def get_klines(self, symbol: str, start_date: dt.datetime, end_date: dt.datetime, frequency: str = "1d") -> list[KlineRecord]:
        return []

    def get_name(self) -> str:
        return "empty"


class _FixedAdapter(DataAdapter):
    def __init__(self, records: list[KlineRecord]) -> None:
        self._records = records

    def get_klines(self, symbol: str, start_date: dt.datetime, end_date: dt.datetime, frequency: str = "1d") -> list[KlineRecord]:
        return self._records

    def get_name(self) -> str:
        return "fixed"


def test_market_data_service_local_first_fallback():
    start = dt.datetime(2025, 1, 1)
    end = dt.datetime(2025, 1, 2)
    expected = [{"symbol": "IF2601", "interval": "1d", "date": 20250101, "datetime": dt.datetime(2025, 1, 1, tzinfo=dt.timezone.utc)}]

    service = MarketDataService([_EmptyAdapter(), _FixedAdapter(expected)])
    got = service.get_klines("IF2601", start, end, frequency="1d")
    assert got == expected

