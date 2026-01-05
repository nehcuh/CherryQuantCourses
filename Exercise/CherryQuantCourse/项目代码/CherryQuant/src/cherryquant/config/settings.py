"""CherryQuant 全局配置加载（工业级示范实现）

目标：把配置系统做成“学生看得懂、生产也能用”的版本。

设计原则：
- 单一配置文件：只从 TOML 加载，不做额外来源/多配置合并（避免复杂度）。
- 明确优先级：用户目录 > 项目目录 > 默认值。
- 强校验：所有字段由 Pydantic v2 校验，配置错误要报清楚。

配置文件位置：
1) 用户级：~/.config/cherryquant/config.toml
2) 项目级：<project_root>/config/config.toml
3) 缺失：使用代码默认值（CherryQuantSettings()）
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import tomllib

from pydantic import ValidationError

from .models import CherryQuantSettings
from .path_resolver import ConfigPathResolver


CONFIG_FILENAME = "config.toml"


class ConfigLoadError(RuntimeError):
    """配置加载错误（解析/校验失败）"""


def _discover_config_path() -> Path | None:
    """按优先级查找配置文件路径（用户 > 项目）"""
    user_path = ConfigPathResolver.USER_CONFIG_DIR / CONFIG_FILENAME
    if user_path.exists():
        return user_path

    project_path = ConfigPathResolver.PROJECT_CONFIG_DIR / CONFIG_FILENAME
    if project_path.exists():
        return project_path

    return None


def _load_toml(path: Path) -> dict[str, object]:
    """读取 TOML 文件并返回 dict（不做 schema 校验）"""
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except tomllib.TOMLDecodeError as exc:
        # TOMLDecodeError 自带 line/col 信息，适合教学场景
        raise ConfigLoadError(f"Invalid TOML at {path}: {exc}") from exc
    except OSError as exc:
        raise ConfigLoadError(f"Failed to read config file {path}: {exc}") from exc

    # tomllib.load 返回 dict[str, Any]，这里收敛到 dict[str, object]
    return dict(data)


def _load_settings_and_source() -> tuple[CherryQuantSettings, Path | None]:
    """加载配置并返回 (settings, source_path)。"""
    path = _discover_config_path()
    if path is None:
        return CherryQuantSettings(), None

    raw = _load_toml(path)
    try:
        settings = CherryQuantSettings.model_validate(raw)
    except ValidationError as exc:
        # 将 ValidationError 格式化为“人类可读”的多行信息，便于教学与排障。
        lines: list[str] = [f"Config validation failed for {path}:"]
        for err in exc.errors():
            loc = ".".join(str(x) for x in err.get("loc", ()))
            msg = err.get("msg", "invalid")
            typ = err.get("type", "")
            lines.append(f"- {loc}: {msg} ({typ})")
        raise ConfigLoadError("\n".join(lines)) from exc

    return settings, path


@lru_cache(maxsize=1)
def _cached_settings_and_source() -> tuple[CherryQuantSettings, Path | None]:
    return _load_settings_and_source()


def get_settings() -> CherryQuantSettings:
    """获取全局配置（带缓存）"""
    return _cached_settings_and_source()[0]


def get_settings_source() -> Path | None:
    """返回当前生效的配置文件路径（可能为 None，表示使用默认值）"""
    return _cached_settings_and_source()[1]


def reload_settings() -> CherryQuantSettings:
    """清理缓存并重新加载配置"""
    _cached_settings_and_source.cache_clear()
    return get_settings()
