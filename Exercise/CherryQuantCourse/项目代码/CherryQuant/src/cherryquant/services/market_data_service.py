from __future__ import annotations

from datetime import datetime
from collections.abc import Iterable

from cherryquant.adapters.data_adapter.base import DataAdapter, KlineRecord


class MarketDataService:
    """
    Orchestrate multiple adapters (local-first, fallback to remote).

    The service tries adapters in order; the first adapter that returns non-empty data wins.
    """

    def __init__(self, adapters: Iterable[DataAdapter]) -> None:
        self._adapters = list(adapters)
        if not self._adapters:
            raise ValueError("MarketDataService requires at least one adapter")

    def get_klines(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: str = "1d",
    ) -> list[KlineRecord]:
        last_exc: Exception | None = None
        for adapter in self._adapters:
            try:
                records = adapter.get_klines(symbol, start_date, end_date, frequency=frequency)
                if records:
                    return records
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                continue
        if last_exc is not None:
            raise last_exc
        return []

