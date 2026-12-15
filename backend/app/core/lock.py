"""分布式锁实现（Redis SET NX EX + 唯一 Token 释放校验）。"""
from __future__ import annotations

import logging
import threading
import time
import uuid
from contextlib import contextmanager
from typing import Any, Iterator

from app.core.redis import get_cache, is_redis_available

logger = logging.getLogger(__name__)


class _MemoryLock:
    """内存锁降级实现（单机环境）。"""

    _locks: dict[str, threading.Event] = {}
    _global_lock = threading.Lock()

    def acquire(self, key: str, token: str, expire: int) -> bool:
        with self._global_lock:
            evt = self._locks.get(key)
            if evt is not None and evt.is_set():
                return False
            evt = threading.Event()
            evt.set()
            self._locks[key] = evt
            # 内存锁不支持自动过期，这里用守护线程模拟
            def _release() -> None:
                time.sleep(expire)
                with self._global_lock:
                    cur = self._locks.get(key)
                    if cur is evt:
                        self._locks.pop(key, None)

            threading.Thread(target=_release, daemon=True).start()
            return True

    def release(self, key: str, token: str) -> bool:  # noqa: ARG002
        with self._global_lock:
            return bool(self._locks.pop(key, None))


_memory_lock = _MemoryLock()

# 释放锁的 Lua 脚本（仅真实 Redis 执行）
RELEASE_LUA = """
if redis.call('get', KEYS[1]) == ARGV[1] then
    return redis.call('del', KEYS[1])
else
    return 0
end
"""


class DistributedLock:
    """基于 Redis 的分布式锁。

    - 使用 SET NX EX 原子获取锁并设置过期时间
    - 每个锁持有者生成唯一 Token，释放时校验防止误删他人锁
    - Redis 不可用时降级为内存锁
    """

    def __init__(self, key: str, expire: int = 10, acquire_timeout: float = 5.0) -> None:
        self.key = f"lock:{key}"
        self.expire = expire
        self.acquire_timeout = acquire_timeout
        self.token = uuid.uuid4().hex
        self._acquired = False

    def acquire(self) -> bool:
        """尝试获取锁。"""
        cache = get_cache()
        if is_redis_available():
            deadline = time.time() + self.acquire_timeout
            while time.time() < deadline:
                ok = cache.set(self.key, self.token, nx=True, ex=self.expire)
                if ok:
                    self._acquired = True
                    return True
                time.sleep(0.05)
            return False
        # 内存降级
        self._acquired = _memory_lock.acquire(self.key, self.token, self.expire)
        return self._acquired

    def release(self) -> None:
        """释放锁（校验 Token）。"""
        if not self._acquired:
            return
        cache = get_cache()
        if is_redis_available():
            try:
                cache.eval(RELEASE_LUA, 1, self.key, self.token)
            except Exception as exc:  # noqa: BLE001
                logger.warning("释放锁失败: %s", exc)
        else:
            _memory_lock.release(self.key, self.token)
        self._acquired = False

    def __enter__(self) -> "DistributedLock":
        if not self.acquire():
            from app.core.error_codes import ErrorCode
            from app.core.exceptions import BizException
            raise BizException(ErrorCode.LOCK_FAILED, "系统繁忙，请稍后重试")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:  # noqa: ANN001
        self.release()


@contextmanager
def distributed_lock(key: str, expire: int = 10) -> Iterator[DistributedLock]:
    """分布式锁上下文管理器。"""
    lock = DistributedLock(key, expire=expire)
    if not lock.acquire():
        from app.core.error_codes import ErrorCode
        from app.core.exceptions import BizException
        raise BizException(ErrorCode.LOCK_FAILED, "系统繁忙，请稍后重试")
    try:
        yield lock
    finally:
        lock.release()
