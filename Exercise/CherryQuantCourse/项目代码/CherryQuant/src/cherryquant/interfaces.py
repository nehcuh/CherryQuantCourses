"""
公共接口定义（Protocol），为同步/异步实现铺路。

当前实现均为同步版本，但通过协议定义可在未来替换为异步适配器
（如 motor/asyncpg/aiohttp）。
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable, Any
from collections.abc import AsyncIterator, AsyncGenerator


@runtime_checkable
class DataSourceProtocol(Protocol):
    """市场数据源接口（可用于同步/异步实现）"""

    def get_ticks(self, symbol: str, limit: int = 100) -> Any: ...
    def get_bars(self, symbol: str, freq: str = "1m", limit: int = 1000) -> Any: ...


@runtime_checkable
class DbClientProtocol(Protocol):
    """数据库客户端接口（便于替换同步/异步实现）"""

    def insert_one(self, collection: str, doc: dict) -> Any: ...
    def insert_many(self, collection: str, docs: list[dict]) -> Any: ...
    def find(self, collection: str, query: dict, limit: int = 100) -> Any: ...
    def create_index(self, collection: str, keys: list[tuple[str, int]], **kwargs: Any) -> Any: ...


@runtime_checkable
class PromptProviderProtocol(Protocol):
    """Prompt 提供接口，便于未来切换来源（内联/目录/远端存储）"""

    def list_prompts(self) -> list[dict[str, Any]]: ...
    def get_prompt(self, name: str) -> dict[str, Any] | None: ...


# 异步接口定义 - 为未来异步化做准备

@runtime_checkable
class AsyncDataSourceProtocol(Protocol):
    """异步市场数据源接口"""

    async def get_ticks(self, symbol: str, limit: int = 100) -> AsyncIterator[dict[str, Any]]: ...
    async def get_bars(self, symbol: str, freq: str = "1m", limit: int = 1000) -> AsyncIterator[dict[str, Any]]: ...
    async def get_symbols(self) -> list[str]: ...


@runtime_checkable
class AsyncDbClientProtocol(Protocol):
    """异步数据库客户端接口"""

    async def insert_one(self, collection: str, doc: dict[str, Any]) -> Any: ...
    async def insert_many(self, collection: str, docs: list[dict[str, Any]]) -> Any: ...
    async def find(self, collection: str, query: dict[str, Any], limit: int = 100) -> AsyncIterator[dict[str, Any]]: ...
    async def find_one(self, collection: str, query: dict[str, Any]) -> dict[str, Any] | None: ...
    async def create_index(self, collection: str, keys: list[tuple[str, int]], **kwargs: Any) -> Any: ...
    async def close(self) -> None: ...


@runtime_checkable
class AsyncPromptProviderProtocol(Protocol):
    """异步 Prompt 提供接口"""

    async def list_prompts(self) -> list[dict[str, Any]]: ...
    async def get_prompt(self, name: str) -> dict[str, Any] | None: ...
    async def reload_prompts(self) -> None: ...


@runtime_checkable
class AsyncResourceManager(Protocol):
    """异步资源管理器接口"""

    async def __aenter__(self) -> AsyncResourceManager: ...
    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None: ...
    async def cleanup(self) -> None: ...
