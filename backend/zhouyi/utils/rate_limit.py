"""简易内存滑动窗口限流器

仅用于单进程部署（MVP 阶段），生产多实例时应替换为 Redis 等共享存储。
"""

import threading
import time
from collections import defaultdict, deque

from fastapi import Request


class SlidingWindowRateLimiter:
    """固定窗口内按 key 计数，超过上限即拒绝"""

    def __init__(self, max_attempts: int = 10, window_seconds: int = 900):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._events = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        """尝试记一次请求，返回是否放行"""
        now = time.monotonic()
        with self._lock:
            q = self._events[key]
            while q and now - q[0] >= self.window_seconds:
                q.popleft()
            if len(q) >= self.max_attempts:
                return False
            q.append(now)
            return True

    def retry_after(self, key: str) -> float:
        """距离窗口释放还需等待的秒数"""
        with self._lock:
            q = self._events[key]
            if not q:
                return 0.0
            return max(0.0, self.window_seconds - (time.monotonic() - q[0]))


# 登录/注册失败限流：同一来源 15 分钟内最多 10 次失败
auth_limiter = SlidingWindowRateLimiter(max_attempts=10, window_seconds=15 * 60)


def client_ip(request: Request) -> str:
    """获取客户端 IP（支持常见反向代理头）"""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"
