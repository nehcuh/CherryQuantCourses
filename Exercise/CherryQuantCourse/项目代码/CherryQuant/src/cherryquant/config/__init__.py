"""CherryQuant 配置模块

这是一套“易懂 + 可生产使用”的配置系统示范实现。

核心规则：
- 单一配置文件：`config.toml`
- 加载优先级：用户目录 `~/.config/cherryquant/config.toml` > 项目目录 `config/config.toml` > 默认值
- 不做隐式覆盖（避免教学/工程中的不确定性）

期货产品字典 `futures_config.toml` 仍由 futures_loader 负责加载（属于静态数据，不是运行时参数）。
"""

from .models import (
    AppConfig,
    AIConfig,
    CTPConfig,
    MongoConfig,
    TushareConfig,
    GoldminerConfig,
    DataSourceConfig,
    PromptExpert,
    CherryQuantSettings,
)
from .settings import (
    get_settings,
    get_settings_source,
    reload_settings,
)
from .futures_loader import (
    FuturesConfigManager,
    get_futures_config_manager,
    load_futures_config,
    reload_futures_config,
)
from .path_resolver import ConfigPathResolver

__all__ = [
    # Schema
    "AppConfig",
    "AIConfig",
    "CTPConfig",
    "MongoConfig",
    "TushareConfig",
    "GoldminerConfig",
    "DataSourceConfig",
    "PromptExpert",
    "CherryQuantSettings",
    # Loader
    "get_settings",
    "get_settings_source",
    "reload_settings",
    # Futures config (static dictionary)
    "FuturesConfigManager",
    "get_futures_config_manager",
    "load_futures_config",
    "reload_futures_config",
    # Utilities
    "ConfigPathResolver",
]
