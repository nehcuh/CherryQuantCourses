import datetime

from .config_loader import FUTURES_CONFIG
from .futures_structure import ExchangeInfo, ProductDetail, TradingHoursTemplate



def get_exchange_info(exchange: str) -> ExchangeInfo | None:
    """
    根据交易所代码查找配置信息

    Args:
        exchange: 交易所代码（如 'SHFE', 'CZCE', 'CFFEX'）

    Returns:
        包含交易所基础信息，找不到返回None
    """
    config = FUTURES_CONFIG

    # 遍历所有交易所查找品种
    detailed_products: dict[str, ProductDetail] = dict()
    if exchange in config["exchanges"]:
        for product, _product_info in config["exchanges"][exchange]["products"].items():
            detailed_products[product] = config["exchanges"][exchange][
                "detailed_products"
            ][product]
        return {
            "name": config["exchanges"][exchange]["name"],
            "tushare_suffix": config["exchanges"][exchange]["tushare_suffix"],
            "product_case": config["exchanges"][exchange]["product_case"],
            "year_format": config["exchanges"][exchange]["year_format"],
            "products": config["exchanges"][exchange]["products"],
            "detailed_products": detailed_products,
        }
    return None


def get_trading_time_info(trading_time: str) -> TradingHoursTemplate:
    """获取交易时间"""
    config = FUTURES_CONFIG
    if trading_time in config["trading_hours"]:
        return config["trading_hours"][trading_time]
    else:
        raise ValueError(f"Invalid trading time: {trading_time}")


def _find_product_trading_hours(product: str) -> TradingHoursTemplate:
    """
    根据品种代码查找交易时间模板

    支持大小写差异：配置里标注 product_case（upper/lower），函数按规则规范化后匹配。
    """
    config = FUTURES_CONFIG
    for exchange, info in config["exchanges"].items():
        case_rule = info.get("product_case", "lower")
        normalized = product.upper() if case_rule == "upper" else product.lower()
        if normalized in info["products"]:
            template_key = info["products"][normalized]["trading_hours"]
            return get_trading_time_info(template_key)
    raise ValueError(f"Unknown product code: {product}")


def is_trading_time(product: str, check_time: datetime.datetime | None = None) -> bool:
    """
    判断给定时间是否处于品种的交易时段（基于配置，不依赖外部API）

    Args:
        product: 品种代码，例如 'rb'、'CU'、'IF'
        check_time: 检查时间，支持：
            - datetime：直接使用
            - str：必须包含时间信息（如 "2024-01-02 22:00" 或 ISO 格式），仅日期将报错
            - int：必须包含时间信息（YYYYMMDDHHMM 或 YYYYMMDDHHMMSS），仅日期将报错
            - None：使用当前本地时间

    Returns:
        bool: 在交易时间内返回 True，否则 False

    设计要点：
    - 完全基于配置 `trading_hours`，无需数据库/外部接口
    - 支持跨午夜的夜盘（`crosses_midnight = true`）
    """
    dt = _normalize_datetime(check_time)
    trading_hours = _find_product_trading_hours(product)

    def _parse_time(time_str: str) -> datetime.time:
        hour, minute = map(int, time_str.split(":"))
        return datetime.time(hour=hour, minute=minute)

    for session in trading_hours["sessions"]:
        start_time = _parse_time(session["start"])
        end_time = _parse_time(session["end"])
        crosses_midnight = session.get("crosses_midnight", False)

        start_dt = datetime.datetime.combine(dt.date(), start_time)
        end_dt = datetime.datetime.combine(dt.date(), end_time)

        # 跨午夜则将结束时间顺延到次日
        if crosses_midnight and end_dt <= start_dt:
            end_dt += datetime.timedelta(days=1)

        # 情况1：当日范围
        if start_dt <= dt <= end_dt:
            return True

        # 情况2：跨午夜时，凌晨时间需要回溯前一日的夜盘
        if crosses_midnight:
            start_dt_prev = start_dt - datetime.timedelta(days=1)
            end_dt_prev = end_dt - datetime.timedelta(days=1)
            if start_dt_prev <= dt <= end_dt_prev:
                return True

    return False


def _normalize_datetime(value: datetime.datetime | datetime.date | int | str | None) -> datetime.datetime:
    """将多种输入类型规范为 datetime，并强制包含时间部分（日期-only 将报错）"""
    if value is None:
        return datetime.datetime.now()
    if isinstance(value, datetime.datetime):
        return value
    if isinstance(value, datetime.date):
        raise ValueError("check_time must include time information, got date-only input")
    if isinstance(value, int):
        digits = str(value)
        if len(digits) == 12:  # YYYYMMDDHHMM
            return datetime.datetime.strptime(digits, "%Y%m%d%H%M")
        if len(digits) == 14:  # YYYYMMDDHHMMSS
            return datetime.datetime.strptime(digits, "%Y%m%d%H%M%S")
        raise ValueError(
            "int check_time must be YYYYMMDDHHMM or YYYYMMDDHHMMSS, got "
            f"{value}"
        )
    if isinstance(value, str):
        try:
            dt = datetime.datetime.fromisoformat(value.replace("/", "-"))
        except ValueError as exc:
            raise ValueError(
                "str check_time must include time information, e.g. "
                "'2024-01-02 22:00' or '20240102T220000'"
            ) from exc

        # 如果字符串只有日期（00:00:00），视为无效
        if dt.time() == datetime.time():
            raise ValueError(
                "str check_time must include time information, got date-only input"
            )
        return dt
    raise TypeError(f"Unsupported check_time type: {type(value).__name__}")
