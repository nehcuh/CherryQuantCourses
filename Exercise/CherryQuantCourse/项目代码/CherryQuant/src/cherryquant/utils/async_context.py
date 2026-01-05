"""
异步上下文管理器工具

提供异步安全的资源管理和上下文管理器支持，
为未来的异步化做好准备。

主要功能：
1. 异步安全的资源清理
2. 超时管理
3. 重试机制
4. 错误处理
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager, AbstractAsyncContextManager
from typing import Any
from collections.abc import AsyncGenerator, Callable


logger = logging.getLogger(__name__)


class AsyncResourceManager:
    """异步资源管理器基类"""

    def __init__(self, name: str | None = None):
        self.name = name or self.__class__.__name__
        self._cleanup_tasks: list[Callable[[], Any]] = []
        self._is_closed = False

    async def __aenter__(self) -> AsyncResourceManager:
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.cleanup()

    def register_cleanup(self, cleanup_func: Callable[[], Any]) -> None:
        """注册清理函数"""
        self._cleanup_tasks.append(cleanup_func)

    async def cleanup(self) -> None:
        """执行所有清理任务"""
        if self._is_closed:
            return

        logger.debug(f"Cleaning up resources for {self.name}")

        for cleanup_task in self._cleanup_tasks:
            try:
                if asyncio.iscoroutinefunction(cleanup_task):
                    await cleanup_task()
                else:
                    cleanup_task()
            except Exception as e:
                logger.warning(f"Error during cleanup of {self.name}: {e}")

        self._is_closed = True

    def __del__(self):
        if not self._is_closed:
            logger.warning(f"Resource manager {self.name} was not properly cleaned up")


@asynccontextmanager
async def timeout_context(seconds: float) -> AsyncGenerator[None, None]:
    """异步超时上下文管理器"""
    try:
        async with asyncio.timeout(seconds):
            yield
    except TimeoutError:
        logger.warning(f"Operation timed out after {seconds} seconds")
        raise


@asynccontextmanager
async def retry_context(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: tuple[type[Exception], ...] = (Exception,)
) -> AsyncGenerator[None, None]:
    """异步重试上下文管理器"""
    for attempt in range(max_attempts):
        try:
            yield
            break
        except exceptions as e:
            if attempt == max_attempts - 1:
                logger.error(f"Operation failed after {max_attempts} attempts: {e}")
                raise

            wait_time = delay * (backoff_factor ** attempt)
            logger.warning(f"Attempt {attempt + 1} failed, retrying in {wait_time}s: {e}")
            await asyncio.sleep(wait_time)


class AsyncRateLimiter:
    """异步速率限制器"""

    def __init__(self, rate: float, period: float = 1.0):
        """
        初始化速率限制器

        Args:
            rate: 允许的请求数
            period: 时间周期（秒）
        """
        self.rate = rate
        self.period = period
        self.tokens = rate
        self.last_update = asyncio.get_event_loop().time()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """获取一个令牌"""
        async with self._lock:
            now = asyncio.get_event_loop().time()
            elapsed = now - self.last_update

            # 补充令牌
            self.tokens = min(self.rate, self.tokens + elapsed * self.rate / self.period)
            self.last_update = now

            if self.tokens < 1:
                # 计算等待时间
                wait_time = (1 - self.tokens) * self.period / self.rate
                await asyncio.sleep(wait_time)
                self.tokens = 0
            else:
                self.tokens -= 1

    async def __aenter__(self) -> AsyncRateLimiter:
        await self.acquire()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        pass


def async_timeout(seconds: float) -> Callable:
    """异步超时装饰器"""
    def decorator[**P, T](func: Callable[P, T]) -> Callable[P, T]:
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            async with asyncio.timeout(seconds):
                return await func(*args, **kwargs)
        return wrapper
    return decorator


def async_retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: tuple[type[Exception], ...] = (Exception,)
) -> Callable:
    """异步重试装饰器"""
    def decorator[**P, T](func: Callable[P, T]) -> Callable[P, T]:
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            last_exception = None

            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt == max_attempts - 1:
                        break

                    wait_time = delay * (backoff_factor ** attempt)
                    logger.warning(f"Attempt {attempt + 1} failed for {func.__name__}: {e}")
                    await asyncio.sleep(wait_time)

            raise last_exception
        return wrapper
    return decorator


class AsyncConnectionPool:
    """异步连接池基类"""

    def __init__(
        self,
        max_connections: int = 10,
        min_connections: int = 1,
        connection_timeout: float = 30.0
    ):
        self.max_connections = max_connections
        self.min_connections = min_connections
        self.connection_timeout = connection_timeout
        self._pool: asyncio.Queue[Any] = asyncio.Queue(maxsize=max_connections)
        self._active_connections = 0
        self._lock = asyncio.Lock()

    async def get_connection(self) -> Any:
        """获取连接"""
        try:
            # 尝试从池中获取连接
            connection = self._pool.get_nowait()
        except asyncio.QueueEmpty:
            # 如果池为空，创建新连接
            if self._active_connections < self.max_connections:
                connection = await self._create_connection()
                self._active_connections += 1
            else:
                # 等待可用连接
                connection = await asyncio.wait_for(
                    self._pool.get(),
                    timeout=self.connection_timeout
                )

        return connection

    async def return_connection(self, connection: Any) -> None:
        """归还连接"""
        try:
            self._pool.put_nowait(connection)
        except asyncio.QueueFull:
            # 池已满，关闭连接
            await self._close_connection(connection)
            self._active_connections -= 1

    async def _create_connection(self) -> Any:
        """创建连接的抽象方法，子类需要实现"""
        raise NotImplementedError

    async def _close_connection(self, connection: Any) -> None:
        """关闭连接的抽象方法，子类需要实现"""
        raise NotImplementedError

    async def close_all(self) -> None:
        """关闭所有连接"""
        while not self._pool.empty():
            try:
                connection = self._pool.get_nowait()
                await self._close_connection(connection)
            except asyncio.QueueEmpty:
                break

        self._active_connections = 0