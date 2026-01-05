from __future__ import annotations

import datetime as dt

from cherryquant.adapters.data_adapter.local_adapter import LocalMongoAdapter, MongoKlinesConfig
from cherryquant.adapters.data_adapter.tushare_adapter import TushareAdapter, TushareHttpConfig
from cherryquant.config import get_settings
from cherryquant.services.market_data_service import MarketDataService


def main() -> None:
    settings = get_settings()
    token_obj = settings.data_source.tushare.token
    if token_obj is None:
        raise SystemExit(
            "Missing Tushare token: set data_source.tushare.token in ~/.config/cherryquant/config.toml"
        )

    local_adapter = LocalMongoAdapter(MongoKlinesConfig(mongo_uri=settings.mongo.uri, db=settings.mongo.db))
    local_adapter.ensure_indexes()
    tushare_adapter = TushareAdapter(TushareHttpConfig(token=token_obj.get_secret_value()))

    service = MarketDataService([local_adapter, tushare_adapter])

    symbol = "IF2601"
    records = service.get_klines(symbol, dt.datetime(2025, 1, 1), dt.datetime(2025, 1, 10), frequency="1d")
    print(f"{symbol}: records={len(records)} source={records[0].get('source') if records else None}")

    local_adapter.close()


if __name__ == "__main__":
    main()

