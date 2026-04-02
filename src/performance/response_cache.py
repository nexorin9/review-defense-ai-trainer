"""
API响应缓存

缓存LLM响应以减少重复调用，降低延迟和成本。
"""

import hashlib
import json
import time
from typing import Any, Dict, Optional, Callable
from dataclasses import dataclass, field
from threading import Lock


@dataclass
class CacheEntry:
    """缓存条目"""
    key: str
    value: Any
    created_at: float = field(default_factory=time.time)
    hit_count: int = 0
    last_accessed: float = field(default_factory=time.time)

    def is_expired(self, ttl: float) -> bool:
        """检查是否过期"""
        return time.time() - self.created_at > ttl

    def access(self) -> None:
        """记录访问"""
        self.hit_count += 1
        self.last_accessed = time.time()


class ResponseCache:
    """
    LLM响应缓存

    缓存相似的LLM调用响应，避免重复请求。
    """

    def __init__(
        self,
        max_size: int = 100,
        default_ttl: float = 300.0,  # 5分钟
    ):
        """
        初始化缓存

        Args:
            max_size: 最大缓存条目数
            default_ttl: 默认过期时间（秒）
        """
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = Lock()
        self._stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
        }

    def get(self, key: str, ttl: Optional[float] = None) -> Optional[Any]:
        """
        获取缓存值

        Args:
            key: 缓存键
            ttl: 过期时间（秒），None则使用默认值

        Returns:
            缓存值，如果不存在或过期返回None
        """
        with self._lock:
            entry = self._cache.get(key)

            if entry is None:
                self._stats["misses"] += 1
                return None

            # 检查过期
            effective_ttl = ttl if ttl is not None else self.default_ttl
            if entry.is_expired(effective_ttl):
                del self._cache[key]
                self._stats["misses"] += 1
                return None

            # 记录访问
            entry.access()
            self._stats["hits"] += 1
            return entry.value

    def set(self, key: str, value: Any) -> None:
        """
        设置缓存值

        Args:
            key: 缓存键
            value: 缓存值
        """
        with self._lock:
            # 如果缓存已满，执行LRU淘汰
            if len(self._cache) >= self.max_size and key not in self._cache:
                self._evict_lru()

            self._cache[key] = CacheEntry(key=key, value=value)

    def delete(self, key: str) -> bool:
        """
        删除缓存条目

        Args:
            key: 缓存键

        Returns:
            是否成功删除
        """
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False

    def clear(self) -> None:
        """清空所有缓存"""
        with self._lock:
            self._cache.clear()
            self._stats["hits"] = 0
            self._stats["misses"] = 0

    def _evict_lru(self) -> None:
        """淘汰最少使用的条目"""
        if not self._cache:
            return

        # 找到最久未访问的条目
        lru_key = min(
            self._cache.keys(),
            key=lambda k: self._cache[k].last_accessed,
        )
        del self._cache[lru_key]
        self._stats["evictions"] += 1

    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        with self._lock:
            total = self._stats["hits"] + self._stats["misses"]
            hit_rate = (
                self._stats["hits"] / total if total > 0 else 0.0
            )

            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "hits": self._stats["hits"],
                "misses": self._stats["misses"],
                "evictions": self._stats["evictions"],
                "hit_rate": round(hit_rate * 100, 2),
            }

    @staticmethod
    def generate_key(
        prompt: str,
        model: Optional[str] = None,
        **kwargs,
    ) -> str:
        """
        生成缓存键

        Args:
            prompt: 提示词
            model: 模型名称
            **kwargs: 其他参数

        Returns:
            缓存键字符串
        """
        # 规范化提示词（去除多余空白）
        normalized_prompt = " ".join(prompt.split())

        # 构建键内容
        key_content = json.dumps({
            "prompt": normalized_prompt,
            "model": model or "default",
            **kwargs,
        }, sort_keys=True)

        # 生成hash
        return hashlib.sha256(key_content.encode()).hexdigest()[:32]


class CachedLLMClient:
    """
    带缓存的LLM客户端包装器

    包装现有的LLM客户端，自动缓存响应。
    """

    def __init__(
        self,
        llm_client: Any,
        cache: Optional[ResponseCache] = None,
        cache_enabled: bool = True,
    ):
        """
        初始化

        Args:
            llm_client: 底层LLM客户端
            cache: 缓存实例，None则创建新实例
            cache_enabled: 是否启用缓存
        """
        self._client = llm_client
        self._cache = cache or ResponseCache()
        self._cache_enabled = cache_enabled

    def invoke(
        self,
        prompt: str,
        model: Optional[str] = None,
        use_cache: bool = True,
        **kwargs,
    ) -> Any:
        """
        调用LLM

        Args:
            prompt: 提示词
            model: 模型名称
            use_cache: 是否使用缓存
            **kwargs: 其他参数

        Returns:
            LLM响应
        """
        if not self._cache_enabled or not use_cache:
            return self._client.invoke(prompt, model=model, **kwargs)

        # 生成缓存键
        cache_key = ResponseCache.generate_key(prompt, model, **kwargs)

        # 尝试从缓存获取
        cached_response = self._cache.get(cache_key)
        if cached_response is not None:
            return cached_response

        # 调用LLM
        response = self._client.invoke(prompt, model=model, **kwargs)

        # 缓存响应
        self._cache.set(cache_key, response)

        return response

    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        return self._cache.get_stats()

    def clear_cache(self) -> None:
        """清空缓存"""
        self._cache.clear()

    def invalidate(self, prompt: str, model: Optional[str] = None, **kwargs) -> None:
        """
        使特定缓存失效

        Args:
            prompt: 提示词
            model: 模型名称
            **kwargs: 其他参数
        """
        cache_key = ResponseCache.generate_key(prompt, model, **kwargs)
        self._cache.delete(cache_key)