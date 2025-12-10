from pathlib import Path
from functools import lru_cache
import toml
from .futures_structure import FuturesConfig


def _get_config_path() -> Path:
    """
    获取配置文件路径（优先级：用户配置 > 项目配置）

    Returns:
        配置文件的 Path 对象
    """
    # 1. 优先使用用户配置目录
    user_config: Path = Path.home() / ".config" / "cherryquant" / "futures_config.toml"
    if user_config.exists():
        return user_config

    # 2. 使用项目配置目录
    return Path(__file__).parents[3] / "config" / "futures_config.toml"


FUTURES_CONFIG_PATH: Path = _get_config_path()


@lru_cache(maxsize=1)
def load_futures_config() -> FuturesConfig:
    """
    加载配置（配置驱动核心函数）

    🔧 配置驱动优势体现：
    1. 业务数据与代码逻辑分离
    2. 使用缓存提升性能（避免重复读取文件）
    3. 支持热更新（修改配置文件无需重启程序）

    Returns:
        配置字典，包含所有交易所和品种信息
    """
    if not FUTURES_CONFIG_PATH.exists():
        raise FileNotFoundError(f"配置文件未找到: {FUTURES_CONFIG_PATH}")

    with open(FUTURES_CONFIG_PATH, "r") as f:
        return toml.load(f)  # type: ignore  # TOML返回dict需要类型转换  # pyright: ignore[reportReturnType]

FUTURES_CONFIG: FuturesConfig = load_futures_config()
