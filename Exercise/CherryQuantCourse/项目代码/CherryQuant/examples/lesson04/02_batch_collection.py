from __future__ import annotations

import datetime as dt
import time

from cherryquant.adapters.data_adapter.local_adapter import LocalMongoAdapter, MongoKlinesConfig
from cherryquant.adapters.data_adapter.tushare_adapter import TushareAdapter, TushareHttpConfig
from cherryquant.config import get_settings


def main() -> None:
    settings = get_settings()
    token_obj = settings.data_source.tushare.token
    if token_obj is None:
        raise SystemExit(
            "Missing Tushare token: set data_source.tushare.token in ~/.config/cherryquant/config.toml"
        )

    tushare_adapter = TushareAdapter(TushareHttpConfig(token=token_obj.get_secret_value()))
    local_adapter = LocalMongoAdapter(MongoKlinesConfig(mongo_uri=settings.mongo.uri, db=settings.mongo.db))
    local_adapter.ensure_indexes()

    symbols = ["IF2601", "IC2601", "IH2601"]
    start_date = dt.datetime(2025, 1, 1)
    end_date = dt.datetime(2025, 1, 10)
    frequency = "1d"

    try:
        for symbol in symbols:
            records = tushare_adapter.get_klines(symbol, start_date, end_date, frequency=frequency)
            saved = local_adapter.upsert_klines(records, ordered=False) if records else 0
            print(f"{symbol}: fetched={len(records)} saved={saved}")
            time.sleep(0.3)
    finally:
        local_adapter.close()


if __name__ == "__main__":
    main()

