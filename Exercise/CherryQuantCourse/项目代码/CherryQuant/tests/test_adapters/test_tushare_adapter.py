from __future__ import annotations

import datetime as dt

import pytest

from cherryquant.adapters.data_adapter.tushare_adapter import TushareAdapter, TushareHttpConfig


class _FakeResp:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class _FakeSession:
    def __init__(self, payload):
        self._payload = payload
        self.calls = []

    def post(self, url, json, timeout):
        self.calls.append((url, json, timeout))
        return _FakeResp(self._payload)


def test_tushare_adapter_parses_daily_records_sorted():
    payload = {
        "code": 0,
        "msg": "",
        "data": {
            "fields": ["ts_code", "trade_date", "open", "high", "low", "close", "vol", "amount", "oi"],
            # Newest first to verify sorting
            "items": [
                ["IF2601.CFX", "20250102", 2, 3, 1, 2.5, 10, 100, 200],
                ["IF2601.CFX", "20250101", 1, 2, 0.5, 1.5, 5, 50, 100],
            ],
        },
    }
    session = _FakeSession(payload)
    adapter = TushareAdapter(TushareHttpConfig(token="x"), session=session)

    records = adapter.get_klines(
        "IF2601.CFFEX",
        dt.datetime(2025, 1, 1),
        dt.datetime(2025, 1, 2),
        frequency="1d",
    )

    assert [r["date"] for r in records] == [20250101, 20250102]
    assert records[0]["symbol"] == "IF2601"
    assert records[0]["exchange"] == "CFFEX"
    assert records[0]["interval"] == "1d"
    assert records[0]["datetime"].tzinfo is not None
    assert records[0]["open"] == 1.0
    assert records[0]["volume"] == 5


def test_tushare_adapter_frequency_not_supported():
    adapter = TushareAdapter(TushareHttpConfig(token="x"), session=_FakeSession({"code": 0, "data": {"fields": [], "items": []}}))
    with pytest.raises(NotImplementedError):
        adapter.get_klines("IF2601.CFFEX", dt.datetime(2025, 1, 1), dt.datetime(2025, 1, 2), frequency="1m")

