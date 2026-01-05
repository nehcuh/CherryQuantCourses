"""
异步数据适配器基类

为未来的异步数据适配器提供基础框架。
当前实现使用异步接口但内部仍然使用同步操作，
将来可以替换为真正的异步实现（如motor/aiohttp）。

设计原则：
1. 与现有同步适配器保持兼容
2. 提供异步接口供未来使用
3. 支持资源管理和错误处理
4. 提供速率限制和重试机制
"""

from __future__ import annotations

import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any
from collections.abc import AsyncGenerator
from collections.abc import AsyncIterator

from cherryquant.utils.async_context import AsyncResourceManager, retry_context, timeout_context
from cherryquant.interfaces import AsyncDataSourceProtocol, AsyncDbClientProtocol

KlineRecord = dict[str, Any]
logger = logging.getLogger(__name__)


class AsyncDataAdapterBase(ABC, AsyncResourceManager):
    """异步数据适配器基类"""

    def __init__(self, name: str | None = None):
        super().__init__(name or self.__class__.__name__)
        self._is_connected = False

    async def connect(self) -> None:
        """建立连接"""
        if self._is_connected:
            return

        logger.info(f"Connecting to {self.name}")
        await self._do_connect()
        self._is_connected = True
        logger.info(f"Connected to {self.name}")

    async def disconnect(self) -> None:
        """断开连接"""
        if not self._is_connected:
            return

        logger.info(f"Disconnecting from {self.name}")
        await self._do_disconnect()
        self._is_connected = False
        logger.info(f"Disconnected from {self.name}")

    @abstractmethod
    async def _do_connect(self) -> None:
        """子类实现的连接逻辑"""
        pass

    @abstractmethod
    async def _do_disconnect(self) -> None:
        """子类实现的断开连接逻辑"""
        pass

    async def __aenter__(self) -> AsyncDataAdapterBase:
        await self.connect()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.disconnect()
        await self.cleanup()

    @property
    def is_connected(self) -> bool:
        """检查是否已连接"""
        return self._is_connected


class AsyncMarketDataAdapter(AsyncDataAdapterBase, AsyncDataSourceProtocol):
    """异步市场数据适配器基类"""

    def __init__(self, name: str | None = None):
        super().__init__(name)
        self._rate_limiter = None

    async def get_klines(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: str = "1d",
    ) -> AsyncGenerator[KlineRecord, None]:
        """
        异步获取K线数据

        Args:
            symbol: 交易品种
            start_date: 开始日期
            end_date: 结束日期
            frequency: 数据频率

        Yields:
            K线数据记录
        """
        if not self.is_connected:
            raise RuntimeError(f"{self.name} is not connected")

        async with retry_context(max_attempts=3, delay=1.0):
            async with timeout_context(30.0):
                async for record in self._fetch_klines(symbol, start_date, end_date, frequency):
                    yield record

    @abstractmethod
    async def _fetch_klines(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: str,
    ) -> AsyncGenerator[KlineRecord, None]:
        """子类实现的数据获取逻辑"""
        pass

    async def get_symbols(self) -> list[str]:
        """获取支持的交易品种列表"""
        if not self.is_connected:
            raise RuntimeError(f"{self.name} is not connected")

        return await self._fetch_symbols()

    @abstractmethod
    async def _fetch_symbols(self) -> list[str]:
        """子类实现的品种获取逻辑"""
        pass


class AsyncDbAdapter(AsyncDataAdapterBase, AsyncDbClientProtocol):
    """异步数据库适配器基类"""

    async def insert_one(self, collection: str, doc: dict[str, Any]) -> Any:
        """插入单个文档"""
        if not self.is_connected:
            raise RuntimeError(f"{self.name} is not connected")

        async with retry_context(max_attempts=3, delay=0.5):
            return await self._do_insert_one(collection, doc)

    async def insert_many(self, collection: str, docs: list[dict[str, Any]]) -> Any:
        """批量插入文档"""
        if not self.is_connected:
            raise RuntimeError(f"{self.name} is not connected")

        async with retry_context(max_attempts=3, delay=0.5):
            return await self._do_insert_many(collection, docs)

    async def find(
        self,
        collection: str,
        query: dict[str, Any],
        limit: int = 100
    ) -> AsyncGenerator[dict[str, Any], None]:
        """查找文档"""
        if not self.is_connected:
            raise RuntimeError(f"{self.name} is not connected")

        async with retry_context(max_attempts=3, delay=0.5):
            async with timeout_context(30.0):
                async for doc in self._do_find(collection, query, limit):
                    yield doc

    async def find_one(self, collection: str, query: dict[str, Any]) -> dict[str, Any] | None:
        """查找单个文档"""
        if not self.is_connected:
            raise RuntimeError(f"{self.name} is not connected")

        async with retry_context(max_attempts=3, delay=0.5):
            return await self._do_find_one(collection, query)

    async def create_index(
        self,
        collection: str,
        keys: list[tuple[str, int]],
        **kwargs: Any
    ) -> Any:
        """创建索引"""
        if not self.is_connected:
            raise RuntimeError(f"{self.name} is not connected")

        return await self._do_create_index(collection, keys, **kwargs)

    # 子类需要实现的抽象方法
    @abstractmethod
    async def _do_insert_one(self, collection: str, doc: dict[str, Any]) -> Any:
        pass

    @abstractmethod
    async def _do_insert_many(self, collection: str, docs: list[dict[str, Any]]) -> Any:
        pass

    @abstractmethod
    async def _do_find(
        self,
        collection: str,
        query: dict[str, Any],
        limit: int
    ) -> AsyncGenerator[dict[str, Any], None]:
        pass

    @abstractmethod
    async def _do_find_one(self, collection: str, query: dict[str, Any]) -> dict[str, Any] | None:
        pass

    @abstractmethod
    async def _do_create_index(
        self,
        collection: str,
        keys: list[tuple[str, int]],
        **kwargs: Any
    ) -> Any:
        pass


class AsyncTushareAdapter(AsyncMarketDataAdapter):
    """
    异步Tushare适配器（示例实现）

    注意：当前实现仍然使用同步的requests库，
    将来可以替换为aiohttp实现真正的异步HTTP请求。
    """

    def __init__(self, token: str, base_url: str = "https://api.tushare.pro"):
        super().__init__("AsyncTushareAdapter")
        self.token = token
        self.base_url = base_url

    async def _do_connect(self) -> None:
        """连接Tushare API（验证token）"""
        # 这里应该实现token验证
        # 当前让出控制权，为将来真正的异步连接做准备
        await asyncio.sleep(0)

    async def _do_disconnect(self) -> None:
        """断开连接"""
        # 清理资源
        await asyncio.sleep(0)

    async def _fetch_klines(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: str,
    ) -> AsyncGenerator[KlineRecord, None]:
        """
        获取K线数据

        当前实现使用同步请求，将来可以改为aiohttp
        """
        # 模拟异步数据获取
        await asyncio.sleep(0.1)  # 模拟网络延迟

        # 这里应该调用Tushare API获取数据
        # 当前返回空列表作为示例
        return

    async def _fetch_symbols(self) -> list[str]:
        """获取支持的品种列表"""
        await asyncio.sleep(0.1)  # 模拟网络延迟
        return []  # 示例实现


class AsyncMongoAdapter(AsyncDbAdapter):
    """
    异步MongoDB适配器（示例实现）

    注意：当前实现仍然使用同步的pymongo库，
    将来可以替换为motor实现真正的异步数据库操作。
    """

    def __init__(self, uri: str, database: str):
        super().__init__("AsyncMongoAdapter")
        self.uri = uri
        self.database = database
        self._client = None
        self._db = None

    async def _do_connect(self) -> None:
        """连接MongoDB"""
        # 当前使用同步连接，将来可以替换为motor
        await asyncio.sleep(0)
        # 这里应该使用motor连接MongoDB

    async def _do_disconnect(self) -> None:
        """断开MongoDB连接"""
        await asyncio.sleep(0)
        # 这里应该关闭motor连接

    # 其他数据库操作方法将在实际实现时提供
    # 当前提供框架，具体实现留待将来使用motor时完成