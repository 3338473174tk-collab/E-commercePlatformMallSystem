"""Redis 客户端封装，连接失败时自动降级为内存缓存。"""
from __future__ import annotations

import logging
import threading
import time
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)

# Redis 是否可用的全局标记（连接失败后置为 False，走内存降级）
redis_available = False
_redis_client = None


class _MemoryCache:
    """内存缓存降级实现，模拟 Redis 的基本 KV 与过期功能。

    仅用于开发/单机环境，不保证分布式一致性。
    """

    def __init__(self) -> None:
        self._store: dict[str, tuple[Any, float | None]] = {}
        self._lock = threading.RLock()

    def _is_expired(self, key: str) -> bool:
        item = self._store.get(key)
        if item is None:
            return True
        _, expire_at = item
        if expire_at is not None and time.time() > expire_at:
            self._store.pop(key, None)
            return True
        return False

    def set(self, key: str, value: Any, ex: int | None = None) -> bool:
        with self._lock:
            expire_at = time.time() + ex if ex else None
            self._store[key] = (value, expire_at)
            return True

    def get(self, key: str) -> Any:
        with self._lock:
            if self._is_expired(key):
                return None
            return self._store[key][0]

    def delete(self, *keys: str) -> int:
        with self._lock:
            count = 0
            for k in keys:
                if k in self._store:
                    del self._store[k]
                    count += 1
            return count

    def exists(self, key: str) -> int:
        with self._lock:
            return 0 if self._is_expired(key) else 1

    def incr(self, key: str, amount: int = 1) -> int:
        with self._lock:
            cur = 0
            if not self._is_expired(key):
                cur = int(self._store[key][0] or 0)
            cur += amount
            self._store[key] = (str(cur), self._store.get(key, (None, None))[1])
            return cur

    def decr(self, key: str, amount: int = 1) -> int:
        return self.incr(key, -amount)

    def expire(self, key: str, seconds: int) -> bool:
        with self._lock:
            if key in self._store:
                val, _ = self._store[key]
                self._store[key] = (val, time.time() + seconds)
                return True
            return False

    def setnx(self, key: str, value: Any) -> bool:
        with self._lock:
            if not self._is_expired(key):
                return False
            self._store[key] = (value, None)
            return True

    def eval(self, script: str, *args: Any) -> Any:  # noqa: ARG002
        """内存模式下不支持 Lua，返回 None 提示调用方走备用逻辑。"""
        return None

    def atomic_decr_if_positive(self, key: str) -> int:
        """原子扣减：仅当值 > 0 时扣减 1。

        返回值：
        - -1: key 不存在
        - -2: 值 <= 0，已售罄（未扣减）
        - >= 0: 扣减成功，返回扣减后的剩余值
        """
        with self._lock:
            if self._is_expired(key):
                return -1
            cur = int(self._store[key][0] or 0)
            if cur <= 0:
                return -2
            new_val = cur - 1
            _, expire_at = self._store[key]
            self._store[key] = (str(new_val), expire_at)
            return new_val


_memory_cache = _MemoryCache()


def get_redis():
    """获取 Redis 客户端（优先真实 Redis，失败返回内存缓存）。"""
    global redis_available, _redis_client
    if redis_available and _redis_client is not None:
        return _redis_client
    # 先用原始 socket 快速探测端口是否可达（避免 redis-py 在 Windows 上长超时）
    import socket
    try:
        with socket.create_connection(
            (settings.REDIS_HOST, settings.REDIS_PORT), timeout=0.5
        ):
            pass
    except OSError:
        logger.info("Redis 不可用（%s:%s），已自动降级为内存缓存（单机开发模式）", settings.REDIS_HOST, settings.REDIS_PORT)
        redis_available = False
        return _memory_cache
    try:
        import redis as redis_lib

        client = redis_lib.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD or None,
            db=settings.REDIS_DB,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
            protocol=2,  # Windows 版 Redis 5.x 不支持 RESP3 (HELLO 命令)
        )
        client.ping()
        _redis_client = client
        redis_available = True
        logger.info("Redis 连接成功: %s:%s", settings.REDIS_HOST, settings.REDIS_PORT)
        return client
    except Exception as exc:  # noqa: BLE001
        logger.info("Redis 连接异常，降级为内存缓存: %s", exc)
        redis_available = False
        return _memory_cache


# 全局缓存实例（懒加载时通过 get_redis 获取）
cache = None


def get_cache():
    """获取缓存实例（对外统一入口）。"""
    global cache
    if cache is None:
        cache = get_redis()
    return cache


def is_redis_available() -> bool:
    """判断是否使用了真实 Redis。"""
    return redis_available
