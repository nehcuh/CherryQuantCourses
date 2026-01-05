"""
工具函数模块

提供合约解析、日期转换、交易所信息查询等工具函数。
"""

from .contract_utils import (
    parse_contract,
    is_main_contract,
    is_continuous_contract,
)
from .date_utils import (
    date_to_int,
    date_to_str,
    int_to_date_str,
    make_date_timestamp,
)
from .exchange_utils import (
    get_exchange_info,
    get_trading_time_info,
    is_trading_time,
)
from .symbol_utils import to_tushare_ts_code
from .decorators import rate_limit

# Async utilities - 为未来异步化做准备
from .async_context import (
    AsyncResourceManager,
    AsyncRateLimiter,
    AsyncConnectionPool,
    timeout_context,
    retry_context,
    async_timeout,
    async_retry,
)

__all__ = [
    # Contract utils
    "parse_contract",
    "is_main_contract",
    "is_continuous_contract",
    # Date utils
    "date_to_int",
    "date_to_str",
    "int_to_date_str",
    "make_date_timestamp",
    # Exchange utils
    "get_exchange_info",
    "get_trading_time_info",
    "is_trading_time",
    # Symbol utils
    "to_tushare_ts_code",
    # Decorators
    "rate_limit",
    # Async utilities
    "AsyncResourceManager",
    "AsyncRateLimiter",
    "AsyncConnectionPool",
    "timeout_context",
    "retry_context",
    "async_timeout",
    "async_retry",
]
