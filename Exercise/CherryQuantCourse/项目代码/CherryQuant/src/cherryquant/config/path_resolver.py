"""
统一配置路径解析器

提供配置文件查找的统一逻辑，避免重复代码。
查找顺序：
1. 自定义路径（如果提供）
2. 用户级：~/.config/cherryquant/
3. 项目级：<project_root>/config/
"""

from collections.abc import Sequence
from pathlib import Path


class ConfigPathResolver:
    """配置文件路径解析器"""

    # 用户配置目录
    USER_CONFIG_DIR: Path = Path.home() / ".config" / "cherryquant"
    
    # 项目配置目录（相对于此文件向上3级）
    PROJECT_CONFIG_DIR: Path = Path(__file__).parents[3] / "config"

    @classmethod
    def resolve(
        cls,
        filename: str,
        custom_path: str | Path | None = None,
        search_project: bool = True,
    ) -> Path | None:
        """
        查找配置文件路径

        Args:
            filename: 配置文件名（如 'config.toml' 或 'futures_config.toml'）
            custom_path: 自定义路径（优先级最高）
            search_project: 是否搜索项目配置目录

        Returns:
            找到的配置文件路径，未找到返回 None

        Examples:
            >>> ConfigPathResolver.resolve('futures_config.toml')
            PosixPath('/Users/xxx/.config/cherryquant/futures_config.toml')
        """
        # 1. 优先使用自定义路径
        if custom_path:
            path = Path(custom_path)
            if path.exists():
                return path

        # 2. 检查用户配置目录
        user_config = cls.USER_CONFIG_DIR / filename
        if user_config.exists():
            return user_config

        # 3. 检查项目配置目录
        if search_project:
            project_config = cls.PROJECT_CONFIG_DIR / filename
            if project_config.exists():
                return project_config

        return None

    @classmethod
    def resolve_dir(
        cls,
        dirname: str,
        custom_path: str | Path | None = None,
        search_project: bool = True,
    ) -> list[Path]:
        """
        查找配置目录（支持多个）

        与 resolve() 不同，此方法返回所有存在的目录路径。

        Args:
            dirname: 目录名（如 'prompts'）
            custom_path: 自定义路径（如果存在，仅返回此路径）
            search_project: 是否搜索项目配置目录

        Returns:
            存在的目录路径列表（按优先级排序）

        Examples:
            >>> ConfigPathResolver.resolve_dir('prompts')
            [PosixPath('/Users/xxx/.config/cherryquant/prompts'),
             PosixPath('/path/to/project/config/prompts')]
        """
        paths: list[Path] = []

        # 1. 自定义路径（如果提供且存在，仅返回此路径）
        if custom_path:
            path = Path(custom_path)
            if path.exists() and path.is_dir():
                return [path]

        # 2. 用户配置目录
        user_dir = cls.USER_CONFIG_DIR / dirname
        if user_dir.exists() and user_dir.is_dir():
            paths.append(user_dir)

        # 3. 项目配置目录
        if search_project:
            project_dir = cls.PROJECT_CONFIG_DIR / dirname
            if project_dir.exists() and project_dir.is_dir():
                paths.append(project_dir)

        return paths

    @classmethod
    def get_all_candidates(
        cls, filename: str, custom_path: str | Path | None = None
    ) -> Sequence[Path]:
        """
        获取所有候选配置文件路径（不管是否存在）

        用于调试和错误信息展示。

        Args:
            filename: 配置文件名
            custom_path: 自定义路径

        Returns:
            候选路径列表
        """
        candidates: list[Path] = []

        if custom_path:
            candidates.append(Path(custom_path))

        candidates.append(cls.USER_CONFIG_DIR / filename)
        candidates.append(cls.PROJECT_CONFIG_DIR / filename)

        return candidates
