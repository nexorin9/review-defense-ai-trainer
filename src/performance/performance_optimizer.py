"""
性能优化器

整合对话摘要、响应缓存、问题预加载，提供统一的性能优化接口。
"""

from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass, field

from .dialogue_summarizer import DialogueSummarizer, DialogueSummary
from .response_cache import ResponseCache, CachedLLMClient
from .question_preloader import QuestionPreloader, AsyncPreloader


@dataclass
class PerformanceStats:
    """性能统计"""
    cache_hit_rate: float = 0.0
    cache_hits: int = 0
    cache_misses: int = 0
    summarizations: int = 0
    preloads: int = 0
    total_llm_calls_saved: int = 0


class PerformanceOptimizer:
    """
    性能优化器

    整合多种优化策略，减少LLM调用延迟和token消耗。
    """

    def __init__(
        self,
        llm_client: Optional[Any] = None,
        enable_cache: bool = True,
        enable_summary: bool = True,
        enable_preload: bool = True,
        cache_size: int = 100,
        cache_ttl: float = 300.0,
        summary_threshold: int = 10,
    ):
        """
        初始化性能优化器

        Args:
            llm_client: LLM客户端
            enable_cache: 启用响应缓存
            enable_summary: 启用对话摘要
            enable_preload: 启用问题预加载
            cache_size: 缓存大小
            cache_ttl: 缓存过期时间（秒）
            summary_threshold: 摘要触发阈值（消息数）
        """
        self._llm_client = llm_client
        self._enable_cache = enable_cache
        self._enable_summary = enable_summary
        self._enable_preload = enable_preload

        # 初始化各模块
        self._cache = ResponseCache(max_size=cache_size, default_ttl=cache_ttl) if enable_cache else None
        self._summarizer = DialogueSummarizer(llm_client=llm_client) if enable_summary else None
        self._preloader: Optional[QuestionPreloader] = None

        # 摘要状态
        self._current_summary: Optional[DialogueSummary] = None
        self._summary_threshold = summary_threshold

        # 统计
        self._stats = PerformanceStats()

    def set_question_selector(
        self,
        selector: Callable[[str], Optional[Dict[str, Any]]],
    ) -> None:
        """
        设置问题选择器（用于预加载）

        Args:
            selector: 问题选择函数
        """
        if self._enable_preload:
            self._preloader = QuestionPreloader(
                question_selector=selector,
                max_preload=2,
                preload_ahead=1,
            )

    def get_cached_client(self) -> Optional[CachedLLMClient]:
        """
        获取带缓存的LLM客户端

        Returns:
            CachedLLMClient实例，如果缓存禁用则返回None
        """
        if not self._llm_client or not self._enable_cache:
            return None

        return CachedLLMClient(
            llm_client=self._llm_client,
            cache=self._cache,
            cache_enabled=True,
        )

    def should_summarize(self, message_count: int) -> bool:
        """
        判断是否应该进行摘要

        Args:
            message_count: 当前消息数量

        Returns:
            是否应该摘要
        """
        if not self._enable_summary or not self._summarizer:
            return False

        return self._summarizer.should_summarize(message_count, self._summary_threshold)

    def summarize_messages(
        self,
        messages: list,
        keep_recent: int = 4,
    ) -> Optional[DialogueSummary]:
        """
        对消息进行摘要

        Args:
            messages: 消息列表
            keep_recent: 保留最近N轮

        Returns:
            摘要结果
        """
        if not self._enable_summary or not self._summarizer:
            return None

        summary = self._summarizer.summarize(messages, keep_recent)
        if summary and summary.summary:
            self._current_summary = summary
            self._stats.summarizations += 1

        return summary

    def get_optimized_context(
        self,
        messages: list,
        max_recent: int = 4,
    ) -> list:
        """
        获取优化后的LLM上下文

        Args:
            messages: 完整消息列表
            max_recent: 保留最近N轮

        Returns:
            优化后的上下文
        """
        if not self._enable_summary or not self._summarizer:
            return messages[-max_recent * 2:] if messages else []

        return self._summarizer.get_context_for_llm(
            messages,
            self._current_summary,
            max_recent,
        )

    def trigger_preload(self, difficulty: str) -> None:
        """
        触发问题预加载

        Args:
            difficulty: 当前难度级别
        """
        if not self._enable_preload or not self._preloader:
            return

        self._preloader.preload(difficulty)
        self._stats.preloads += 1

    def get_preloaded_question(self) -> Optional[Dict[str, Any]]:
        """
        获取预加载的问题

        Returns:
            预加载的问题，没有则返回None
        """
        if not self._enable_preload or not self._preloader:
            return None

        pq = self._preloader.get_preloaded()
        if pq:
            self._stats.total_llm_calls_saved += 1
            return pq.question

        return None

    def has_preloaded_question(self) -> bool:
        """检查是否有预加载的问题可用"""
        if not self._enable_preload or not self._preloader:
            return False
        return self._preloader.is_preloaded()

    def get_stats(self) -> Dict[str, Any]:
        """
        获取性能统计

        Returns:
            统计字典
        """
        cache_stats = self._cache.get_stats() if self._cache else {}

        return {
            "cache": cache_stats,
            "summarizations": self._stats.summarizations,
            "preloads": self._stats.preloads,
            "llm_calls_saved": self._stats.total_llm_calls_saved,
            "current_summary_available": self._current_summary is not None,
        }

    def clear_cache(self) -> None:
        """清空缓存"""
        if self._cache:
            self._cache.clear()

    def reset(self) -> None:
        """重置优化器状态"""
        if self._cache:
            self._cache.clear()
        if self._preloader:
            self._preloader.clear()
        self._current_summary = None
        self._stats = PerformanceStats()


# 全局性能优化器实例（单例）
_global_optimizer: Optional[PerformanceOptimizer] = None


def get_optimizer() -> Optional[PerformanceOptimizer]:
    """获取全局性能优化器实例"""
    return _global_optimizer


def init_optimizer(
    llm_client: Optional[Any] = None,
    **kwargs,
) -> PerformanceOptimizer:
    """
    初始化全局性能优化器

    Args:
        llm_client: LLM客户端
        **kwargs: 其他参数

    Returns:
        PerformanceOptimizer实例
    """
    global _global_optimizer
    _global_optimizer = PerformanceOptimizer(
        llm_client=llm_client,
        **kwargs,
    )
    return _global_optimizer