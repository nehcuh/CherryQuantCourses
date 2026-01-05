"""CherryQuant - 配置中心与基础工具库。

主要模块：
- config: 配置管理（单一 TOML + 明确优先级 + 严格校验；无隐式覆盖）
- utils: 基础工具函数（日期、合约解析、交易时段判断等）

说明：本包顶层 API 采用惰性导入（lazy import），避免 import 时触发不必要的依赖加载或 I/O。
"""

from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any

__version__ = "0.1.0"

__all__ = [
    # Version
    "__version__",
    # Config
    "CherryQuantSettings",
    "get_settings",
    "get_settings_source",
    "reload_settings",
    "get_futures_config_manager",
    "ConfigPathResolver",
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
    "rate_limit",
]

# 顶层导出符号 -> (模块路径, 属性名)
_EXPORTS: dict[str, tuple[str, str]] = {
    # Config
    "CherryQuantSettings": ("cherryquant.config.models", "CherryQuantSettings"),
    "get_settings": ("cherryquant.config.settings", "get_settings"),
    "get_settings_source": ("cherryquant.config.settings", "get_settings_source"),
    "reload_settings": ("cherryquant.config.settings", "reload_settings"),
    "get_futures_config_manager": ("cherryquant.config.futures_loader", "get_futures_config_manager"),
    "ConfigPathResolver": ("cherryquant.config.path_resolver", "ConfigPathResolver"),
    # Contract utils
    "parse_contract": ("cherryquant.utils.contract_utils", "parse_contract"),
    "is_main_contract": ("cherryquant.utils.contract_utils", "is_main_contract"),
    "is_continuous_contract": ("cherryquant.utils.contract_utils", "is_continuous_contract"),
    # Date utils
    "date_to_int": ("cherryquant.utils.date_utils", "date_to_int"),
    "date_to_str": ("cherryquant.utils.date_utils", "date_to_str"),
    "int_to_date_str": ("cherryquant.utils.date_utils", "int_to_date_str"),
    "make_date_timestamp": ("cherryquant.utils.date_utils", "make_date_timestamp"),
    # Exchange utils
    "get_exchange_info": ("cherryquant.utils.exchange_utils", "get_exchange_info"),
    "get_trading_time_info": ("cherryquant.utils.exchange_utils", "get_trading_time_info"),
    "is_trading_time": ("cherryquant.utils.exchange_utils", "is_trading_time"),
    # Symbol utils
    "to_tushare_ts_code": ("cherryquant.utils.symbol_utils", "to_tushare_ts_code"),
    "rate_limit": ("cherryquant.utils.decorators", "rate_limit"),
}

if TYPE_CHECKING:
    # Config
    from cherryquant.config.models import CherryQuantSettings as CherryQuantSettings
    from cherryquant.config.path_resolver import ConfigPathResolver as ConfigPathResolver
    from cherryquant.config.settings import get_settings as get_settings
    from cherryquant.config.settings import get_settings_source as get_settings_source
    from cherryquant.config.settings import reload_settings as reload_settings
    from cherryquant.config.futures_loader import get_futures_config_manager as get_futures_config_manager

    # Utils
    from cherryquant.utils.contract_utils import parse_contract as parse_contract
    from cherryquant.utils.contract_utils import is_main_contract as is_main_contract
    from cherryquant.utils.contract_utils import is_continuous_contract as is_continuous_contract
    from cherryquant.utils.date_utils import date_to_int as date_to_int
    from cherryquant.utils.date_utils import date_to_str as date_to_str
    from cherryquant.utils.date_utils import int_to_date_str as int_to_date_str
    from cherryquant.utils.date_utils import make_date_timestamp as make_date_timestamp
    from cherryquant.utils.exchange_utils import get_exchange_info as get_exchange_info
    from cherryquant.utils.exchange_utils import get_trading_time_info as get_trading_time_info
    from cherryquant.utils.exchange_utils import is_trading_time as is_trading_time
    from cherryquant.utils.symbol_utils import to_tushare_ts_code as to_tushare_ts_code
    from cherryquant.utils.decorators import rate_limit as rate_limit


def __getattr__(name: str) -> Any:
    """Lazy attribute resolver for public API."""
    target = _EXPORTS.get(name)
    if target is None:
        raise AttributeError(name)

    module_name, attr_name = target
    mod = import_module(module_name)
    value = getattr(mod, attr_name)
    globals()[name] = value  # cache
    return value


def __dir__() -> list[str]:
    return sorted(set(list(globals().keys()) + __all__))
