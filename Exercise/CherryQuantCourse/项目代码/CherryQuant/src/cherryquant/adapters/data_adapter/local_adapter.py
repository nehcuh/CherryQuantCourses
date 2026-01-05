from __future__ import annotations

import asyncio
import datetime as _dt
from dataclasses import dataclass
from typing import Any
from collections.abc import Iterable
from collections.abc import AsyncIterator

from pymongo import MongoClient, UpdateOne

from .base import DataAdapter, KlineRecord


@dataclass(frozen=True)
class MongoKlinesConfig:
    mongo_uri: str
    db: str
    collection: str = "klines"


def _ensure_utc(dt: _dt.datetime) -> _dt.datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=_dt.timezone.utc)
    return dt.astimezone(_dt.timezone.utc)


class LocalMongoAdapter(DataAdapter):
    """Local MongoDB adapter (read + optional upsert)."""

    def __init__(
        self,
        config: MongoKlinesConfig,
        *,
        client: MongoClient | None = None,
        collection: Any | None = None,
    ) -> None:
        self._config = config
        self._client = client
        self._owns_client = False

        if collection is not None:
            self._coll = collection
            return

        if self._client is None:
            self._client = MongoClient(self._config.mongo_uri)
            self._owns_client = True
        db = self._client[self._config.db]
        self._coll = db[self._config.collection]

    def close(self) -> None:
        if self._owns_client and self._client is not None:
            self._client.close()

    def get_name(self) -> str:
        return "local_mongo"

    def ensure_indexes(self) -> None:
        self._coll.create_index(
            [("symbol", 1), ("interval", 1), ("datetime", 1)],
            unique=True,
            name="uniq_symbol_interval_datetime",
        )
        self._coll.create_index(
            [("symbol", 1), ("interval", 1), ("date", 1)],
            name="idx_symbol_interval_date",
        )

    def get_klines(
        self,
        symbol: str,
        start_date: _dt.datetime,
        end_date: _dt.datetime,
        frequency: str = "1d",
    ) -> list[KlineRecord]:
        start_utc = _ensure_utc(start_date)
        end_utc = _ensure_utc(end_date)

        query = {
            "symbol": symbol,
            "interval": frequency,
            "datetime": {"$gte": start_utc, "$lte": end_utc},
        }
        cursor = self._coll.find(query, projection={"_id": 0}).sort("datetime", 1)
        return list(cursor)

    def upsert_klines(self, records: Iterable[KlineRecord], *, ordered: bool = False) -> int:
        ops: list[UpdateOne] = []
        for record in records:
            symbol = record.get("symbol")
            interval = record.get("interval")
            dt = record.get("datetime")
            if not symbol or not interval or not isinstance(dt, _dt.datetime):
                raise ValueError("record must contain symbol/interval/datetime")
            ops.append(
                UpdateOne(
                    {"symbol": symbol, "interval": interval, "datetime": _ensure_utc(dt)},
                    {"$set": record},
                    upsert=True,
                )
            )
        if not ops:
            return 0
        result = self._coll.bulk_write(ops, ordered=ordered)
        return int(result.upserted_count + result.modified_count)


# Backwards-compatible alias for course materials.
LocalAdapter = LocalMongoAdapter
