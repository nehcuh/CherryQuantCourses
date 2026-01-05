from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any
from collections.abc import AsyncIterator

KlineRecord = dict[str, Any]


class DataAdapter(ABC):
    """Unified market data adapter interface (sync version)."""

    @abstractmethod
    def get_klines(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: str = "1d",
    ) -> list[KlineRecord]:
        """
        Fetch K-lines for a symbol within [start_date, end_date].

        Returned records should follow the Lesson03/Lesson04 canonical schema:
        - symbol: str
        - exchange: str | None
        - interval: str (same semantic as frequency)
        - date: int (YYYYMMDD, logical trading date)
        - datetime: datetime (UTC aware, stored as MongoDB ISODate)
        - open/high/low/close: float
        - volume: int | float
        - amount/turnover: float | None
        - open_interest/oi: int | None
        """

    @abstractmethod
    def get_name(self) -> str:
        """Adapter name for logging/diagnostics."""

