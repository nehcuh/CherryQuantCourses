from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

from pymongo import MongoClient, UpdateOne

from cherryquant.config import get_settings
from cherryquant.utils.date_utils import date_to_int


def generate_test_data(count: int) -> list[dict]:
    base_dt = datetime(2025, 1, 1, tzinfo=timezone.utc)
    records: list[dict] = []
    for i in range(count):
        dt_i = base_dt + timedelta(days=i)
        records.append(
            {
                "symbol": "IF2601",
                "exchange": "CFFEX",
                "interval": "1d",
                "date": date_to_int(dt_i),
                "datetime": dt_i,
                "open": 5280.5 + i * 0.1,
                "high": 5285.0 + i * 0.1,
                "low": 5275.0 + i * 0.1,
                "close": 5282.0 + i * 0.1,
                "volume": 12345,
                "turnover": 1_350_000_000.0,
            }
        )
    return records


def test_single_write(coll, records: list[dict]) -> float:
    start = time.perf_counter()
    for record in records:
        coll.update_one(
            {"symbol": record["symbol"], "interval": record["interval"], "datetime": record["datetime"]},
            {"$set": record},
            upsert=True,
        )
    return time.perf_counter() - start


def test_bulk_write(coll, records: list[dict], *, ordered: bool = False) -> float:
    start = time.perf_counter()
    ops = [
        UpdateOne(
            {"symbol": r["symbol"], "interval": r["interval"], "datetime": r["datetime"]},
            {"$set": r},
            upsert=True,
        )
        for r in records
    ]
    if ops:
        coll.bulk_write(ops, ordered=ordered)
    return time.perf_counter() - start


def main() -> None:
    settings = get_settings()
    client = MongoClient(settings.mongo.uri)
    db = client[settings.mongo.db]
    coll = db["klines_benchmark"]

    coll.drop_indexes()
    coll.create_index(
        [("symbol", 1), ("interval", 1), ("datetime", 1)],
        unique=True,
        name="uniq_symbol_interval_datetime",
    )

    test_sizes = [100, 500, 1000, 5000]
    print("=" * 60)
    print("Write Performance Benchmark (single update_one vs bulk_write)")
    print("collection=klines_benchmark")
    print("=" * 60)

    for size in test_sizes:
        records = generate_test_data(size)

        coll.delete_many({})
        single_t = test_single_write(coll, records)

        coll.delete_many({})
        bulk_t = test_bulk_write(coll, records, ordered=False)

        speedup = (single_t / bulk_t) if bulk_t > 0 else 0.0
        print(f"{size:>5} rows | single={single_t:.3f}s | bulk={bulk_t:.3f}s | speedup={speedup:.1f}x")

    coll.drop()
    client.close()


if __name__ == "__main__":
    main()

