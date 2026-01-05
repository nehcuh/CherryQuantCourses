from __future__ import annotations

import asyncio
import datetime as _dt
from dataclasses import dataclass
from typing import Any
from collections.abc import Iterable
from collections.abc import AsyncIterator

import requests

from cherryquant.utils.date_utils import date_to_int
from cherryquant.utils.symbol_utils import to_tushare_ts_code

from .base import DataAdapter, KlineRecord


@dataclass(frozen=True)
class TushareHttpConfig:
    token: str
    base_url: str = "https://api.tushare.pro"
    timeout_s: float = 15.0


def _to_yyyymmdd(d: _dt.datetime) -> str:
    return str(date_to_int(d))


def _daily_datetime_utc(date_int: int) -> _dt.datetime:
    # Use 00:00 UTC as the canonical timestamp for daily bars.
    s = str(date_int)
    return _dt.datetime(int(s[:4]), int(s[4:6]), int(s[6:8]), tzinfo=_dt.timezone.utc)


class TushareAdapter(DataAdapter):
    """Tushare adapter using plain HTTP (no tushare-python dependency)."""

    def __init__(self, config: TushareHttpConfig, *, session: requests.Session | None = None) -> None:
        if not config.token.strip():
            raise ValueError("Tushare token must not be empty")
        self._config = config
        self._session = session or requests.Session()

    def get_name(self) -> str:
        return "tushare_http"

    def _call(self, api_name: str, params: dict[str, Any], fields: str | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {"api_name": api_name, "token": self._config.token, "params": params}
        if fields:
            payload["fields"] = fields
        resp = self._session.post(self._config.base_url, json=payload, timeout=self._config.timeout_s)
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, dict):
            raise ValueError("Unexpected Tushare response")
        if data.get("code", 0) != 0:
            raise RuntimeError(f"Tushare error: {data.get('msg')}")
        return data

    def _records_from_tushare_table(
        self,
        table: dict[str, Any],
        *,
        symbol: str,
        exchange: str | None,
        frequency: str,
    ) -> list[KlineRecord]:
        data = table.get("data") or {}
        fields: list[str] = data.get("fields") or []
        items: list[list[Any]] = data.get("items") or []

        idx = {name: i for i, name in enumerate(fields)}

        def _get(row: list[Any], key: str) -> Any:
            i = idx.get(key)
            return row[i] if i is not None and i < len(row) else None

        out: list[KlineRecord] = []
        for row in items:
            trade_date = _get(row, "trade_date")
            if trade_date is None:
                continue
            date_int = int(str(trade_date)[:8])
            raw_amount = _get(row, "amount") or _get(row, "turnover")
            turnover = None
            if raw_amount is not None:
                # Tushare futures daily `amount` is commonly in 10k units; align with course materials.
                turnover = float(raw_amount) * 10000
                if turnover == 0.0:
                    turnover = None

            oi = _get(row, "oi")
            if isinstance(oi, float) and oi.is_integer():
                oi = int(oi)
            out.append(
                {
                    "symbol": symbol,
                    "exchange": exchange,
                    "interval": frequency,
                    "date": date_int,
                    "datetime": _daily_datetime_utc(date_int),
                    "open": float(_get(row, "open") or 0.0),
                    "high": float(_get(row, "high") or 0.0),
                    "low": float(_get(row, "low") or 0.0),
                    "close": float(_get(row, "close") or 0.0),
                    "volume": int(float(_get(row, "vol") or _get(row, "volume") or 0.0)),
                    "turnover": turnover,
                    "open_interest": oi,
                    "source": "tushare",
                }
            )

        # Tushare often returns newest first; normalize to ascending datetime.
        out.sort(key=lambda r: r["datetime"])
        return out

    def get_klines(
        self,
        symbol: str,
        start_date: _dt.datetime,
        end_date: _dt.datetime,
        frequency: str = "1d",
    ) -> list[KlineRecord]:
        if frequency != "1d":
            raise NotImplementedError("Only daily K-lines (frequency='1d') are supported for now.")

        ts_code = to_tushare_ts_code(symbol)
        contract = ts_code.split(".", 1)[0]
        suffix = "." + ts_code.split(".", 1)[1]

        # Best-effort exchange inference from suffix
        exchange = {
            ".SHF": "SHFE",
            ".ZCE": "CZCE",
            ".DCE": "DCE",
            ".CFX": "CFFEX",
            ".INE": "INE",
            ".GFE": "GFEX",
        }.get(suffix.upper())

        table = self._call(
            "fut_daily",
            {
                "ts_code": ts_code,
                "start_date": _to_yyyymmdd(start_date),
                "end_date": _to_yyyymmdd(end_date),
            },
            fields="ts_code,trade_date,open,high,low,close,vol,amount,oi",
        )
        return self._records_from_tushare_table(table, symbol=contract, exchange=exchange, frequency=frequency)
