from typing import TypedDict

# ==================== 类型定义 ====================
class TradingSession(TypedDict, total=False):
    name: str
    start: str
    end: str
    crosses_midnight: bool


class TradingHoursTemplate(TypedDict):
    description: str
    sessions: list[TradingSession]


class ProductInfo(TypedDict):
    name: str
    trading_hours: str  # Key to lookup in config["trading_hours"]


class ProductDetail(TypedDict, total=False):
    multiplier: int
    min_tick: float
    long_margin_rate: float
    short_margin_rate: float
    long_margin_per_lot: float
    short_margin_per_lot: float
    open_fee_rate: float
    open_fee_per_lot: float
    close_fee_rate: float
    close_fee_per_lot: float
    close_today_fee_rate: float
    close_today_fee_per_lot: float
    last_settlement_price: float
    last_close_price: float
    latest_price: float
    volume: int
    open_interest: int
    update_time: str

class ExchangeInfo(TypedDict):
    name: str
    tushare_suffix: str
    product_case: str
    year_format: str
    products: dict[str, ProductInfo]
    detailed_products: dict[str, ProductDetail]



class FuturesConfig(TypedDict):
    trading_hours: dict[str, TradingHoursTemplate]
    exchanges: dict[str, ExchangeInfo]


class ContractInfo(TypedDict):
    product: str
    year: int
    month: int
    exchange: str
    name: str
    full_code: str
    contract_month: str
    trading_hours: str


