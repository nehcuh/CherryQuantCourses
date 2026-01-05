from __future__ import annotations

import datetime as dt
import logging

from cherryquant.adapters.data_adapter.local_adapter import LocalMongoAdapter, MongoKlinesConfig
from cherryquant.adapters.data_adapter.tushare_adapter import TushareAdapter, TushareHttpConfig
from cherryquant.config import get_settings


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    settings = get_settings()
    token_obj = settings.data_source.tushare.token
    if token_obj is None:
        raise SystemExit(
            "Missing Tushare token: set data_source.tushare.token in ~/.config/cherryquant/config.toml"
        )

    tushare_adapter = TushareAdapter(TushareHttpConfig(token=token_obj.get_secret_value()))
    local_adapter = LocalMongoAdapter(MongoKlinesConfig(mongo_uri=settings.mongo.uri, db=settings.mongo.db))
    local_adapter.ensure_indexes()

    symbol = "IF2601"
    start_date = dt.datetime(2025, 1, 1)
    end_date = dt.datetime(2025, 1, 10)
    frequency = "1d"

    try:
        records = tushare_adapter.get_klines(symbol, start_date, end_date, frequency=frequency)
        if not records:
            logging.warning("No data for %s", symbol)
            return

        saved = local_adapter.upsert_klines(records, ordered=False)
        logging.info("Fetched=%s Saved=%s (collection=klines)", len(records), saved)
    finally:
        local_adapter.close()


if __name__ == "__main__":
    main()

