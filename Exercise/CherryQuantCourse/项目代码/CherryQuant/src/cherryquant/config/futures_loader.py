"""
期货配置加载器

统一管理期货配置的加载、缓存和访问。
"""

from functools import lru_cache
import toml

from .futures_models import FuturesConfig, ExchangeInfo, TradingHoursTemplate
from .path_resolver import ConfigPathResolver


class FuturesConfigManager:
    """期货配置管理器（单例）"""

    _instance: "FuturesConfigManager | None" = None
    _config: FuturesConfig | None = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        # 避免重复初始化
        if self._config is None:
            self._load_config()

    def _load_config(self) -> None:
        """加载配置文件"""
        config_path = ConfigPathResolver.resolve("futures_config.toml")

        if config_path is None:
            candidates = ConfigPathResolver.get_all_candidates("futures_config.toml")
            raise FileNotFoundError(
                "futures_config.toml not found. Searched:\n"
                + "\n".join(f"  - {p}" for p in candidates)
            )

        raw_data = toml.load(config_path)
        self._config = FuturesConfig.model_validate(raw_data)

    @property
    def config(self) -> FuturesConfig:
        """获取配置对象"""
        if self._config is None:
            self._load_config()
        assert self._config is not None
        return self._config

    def reload(self) -> None:
        """重新加载配置"""
        self._config = None
        self._load_config()

    def get_exchange_info(self, exchange: str) -> ExchangeInfo | None:
        """
        获取交易所信息

        Args:
            exchange: 交易所代码（如 'SHFE', 'CZCE'）

        Returns:
            交易所信息，未找到返回 None
        """
        return self.config.exchanges.get(exchange)

    def get_trading_hours(self, template_key: str) -> TradingHoursTemplate | None:
        """
        获取交易时间模板

        Args:
            template_key: 模板 key（如 'standard', 'night'）

        Returns:
            交易时间模板，未找到返回 None
        """
        return self.config.trading_hours.get(template_key)

    def find_product_info(self, product: str) -> tuple[str, ExchangeInfo] | None:
        """
        根据品种代码查找所属交易所

        Args:
            product: 品种代码（如 'rb', 'SR'）

        Returns:
            (交易所代码, 交易所信息) 元组，未找到返回 None
        """
        for exchange_code, exchange_info in self.config.exchanges.items():
            case_rule = exchange_info.product_case
            normalized = product.upper() if case_rule == "upper" else product.lower()

            if normalized in exchange_info.products:
                return exchange_code, exchange_info

        return None


# ==================== 便捷函数（向后兼容） ====================


@lru_cache(maxsize=1)
def get_futures_config_manager() -> FuturesConfigManager:
    """获取期货配置管理器实例（单例）"""
    return FuturesConfigManager()


def load_futures_config() -> FuturesConfig:
    """
    加载期货配置（向后兼容接口）

    Returns:
        期货配置对象
    """
    return get_futures_config_manager().config


def reload_futures_config() -> FuturesConfig:
    """
    重新加载期货配置

    Returns:
        新的配置对象
    """
    manager = get_futures_config_manager()
    manager.reload()
    return manager.config
