"""
问题预加载器

在用户回答当前问题的同时，预取下一问题，减少等待时间。
"""

import threading
import time
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass, field
from queue import Queue, Empty


@dataclass
class PreloadedQuestion:
    """预加载的问题"""
    question: Optional[Dict[str, Any]]  # 问题内容
    loaded_at: float = field(default_factory=time.time)
    difficulty: Optional[str] = None
    is_ready: bool = False

    def age(self) -> float:
        """获取预加载时间（秒）"""
        return time.time() - self.loaded_at


class QuestionPreloader:
    """
    问题预加载器

    在用户回答当前问题时，后台预取下一问题，减少感知延迟。
    """

    def __init__(
        self,
        question_selector: Callable,
        max_preload: int = 2,
        preload_ahead: int = 1,
    ):
        """
        初始化预加载器

        Args:
            question_selector: 问题选择函数，签名：(difficulty: str) -> Optional[Dict]
            max_preload: 最大预加载问题数
            preload_ahead: 提前预加载轮数
        """
        self._question_selector = question_selector
        self._max_preload = max_preload
        self._preload_ahead = preload_ahead

        # 预加载队列
        self._preloaded: Dict[str, PreloadedQuestion] = {}
        self._current_difficulty: Optional[str] = None

        # 预加载线程控制
        self._lock = threading.Lock()
        self._loading_event = threading.Event()

    def preload(
        self,
        difficulty: str,
        force: bool = False,
    ) -> None:
        """
        触发预加载

        Args:
            difficulty: 当前难度级别
            force: 是否强制重新预加载
        """
        with self._lock:
            # 如果已经有足够的预加载，无需重复
            if not force and len(self._preloaded) >= self._preload_ahead:
                return

            self._current_difficulty = difficulty

            # 在后台线程执行预加载
            thread = threading.Thread(
                target=self._preload_in_background,
                args=(difficulty,),
                daemon=True,
            )
            thread.start()

    def _preload_in_background(self, difficulty: str) -> None:
        """在后台线程预加载问题"""
        try:
            question = self._question_selector(difficulty)

            with self._lock:
                # 生成简化的缓存键
                cache_key = f"preload_{len(self._preloaded)}"

                self._preloaded[cache_key] = PreloadedQuestion(
                    question=question,
                    difficulty=difficulty,
                    is_ready=question is not None,
                )

                self._loading_event.set()

        except Exception as e:
            # 预加载失败不影响主流程
            pass

    def get_preloaded(self) -> Optional[PreloadedQuestion]:
        """
        获取已预加载的问题

        Returns:
            预加载的问题，如果没有则返回None
        """
        with self._lock:
            if not self._preloaded:
                return None

            # 返回最老的新鲜预加载
            for key, pq in self._preloaded.items():
                # 跳过太旧的预加载（超过30秒）
                if pq.age() > 30:
                    del self._preloaded[key]
                    continue

                if pq.is_ready:
                    # 从队列移除
                    del self._preloaded[key]
                    return pq

            return None

    def clear(self) -> None:
        """清空预加载队列"""
        with self._lock:
            self._preloaded.clear()

    def is_preloaded(self) -> bool:
        """检查是否有预加载的问题可用"""
        with self._lock:
            for pq in self._preloaded.values():
                if pq.is_ready and pq.age() <= 30:
                    return True
            return False

    def get_status(self) -> Dict[str, Any]:
        """获取预加载状态"""
        with self._lock:
            return {
                "preloaded_count": len(self._preloaded),
                "current_difficulty": self._current_difficulty,
                "ready_count": sum(1 for pq in self._preloaded.values() if pq.is_ready),
                "has_fresh": self.is_preloaded(),
            }


class AsyncPreloader:
    """
    异步问题预加载器

    使用异步方式预加载问题，适用于异步框架。
    """

    def __init__(
        self,
        question_selector: Callable,
        max_preload: int = 2,
    ):
        """
        初始化

        Args:
            question_selector: 异步问题选择函数
            max_preload: 最大预加载数
        """
        self._selector = question_selector
        self._max_preload = max_preload
        self._queue: Queue = Queue(maxsize=max_preload)
        self._loading = False

    async def preload(self, difficulty: str) -> None:
        """
        预加载下一问题

        Args:
            difficulty: 难度级别
        """
        if self._loading:
            return

        self._loading = True
        try:
            # 使用异步调用
            question = await self._selector(difficulty)
            if question:
                try:
                    self._queue.put_nowait(question)
                except:
                    # 队列满，移除最旧的
                    try:
                        self._queue.get_nowait()
                        self._queue.put_nowait(question)
                    except:
                        pass
        finally:
            self._loading = False

    async def get_preloaded(self) -> Optional[Dict[str, Any]]:
        """
        获取预加载的问题

        Returns:
            预加载的问题，没有则返回None
        """
        try:
            return self._queue.get_nowait()
        except Empty:
            return None

    def clear(self) -> None:
        """清空队列"""
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except Empty:
                break