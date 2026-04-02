"""
计时器控制器

支持单题计时和总时间限制，用于模拟真实评审中的时间压力场景。
"""

import time
import threading
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, Callable, Dict, Any


class TimerState(Enum):
    """计时器状态"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    EXPIRED = "expired"


@dataclass
class TimerConfig:
    """计时器配置"""
    per_question_time_limit: int = 120      # 每题时间限制（秒）
    total_time_limit: Optional[int] = None  # 总时间限制（秒），None表示不限制
    warning_threshold: float = 0.25        # 警告阈值（比例），低于此比例时触发警告
    critical_threshold: float = 0.10        # 紧急阈值（比例），低于此比例时触发紧急警告


@dataclass
class TimerStats:
    """计时器统计信息"""
    state: TimerState = TimerState.IDLE
    elapsed_time: float = 0.0               # 已用时间（秒）
    remaining_time: float = 0.0             # 剩余时间（秒）
    per_question_limit: int = 120           # 本题限制（秒）
    total_limit: Optional[int] = None        # 总限制（秒）
    is_per_question_expired: bool = False   # 本题是否已超时
    is_total_expired: bool = False          # 总时间是否已超时
    pause_count: int = 0                    # 暂停次数


class TimerController:
    """
    计时器控制器

    支持功能：
    - 单题计时：每道题有独立的时间限制
    - 总时间计时：整个演练有总时间限制
    - 暂停/恢复：支持在用户思考时暂停计时
    - 回调通知：通过回调函数通知时间状态变化
    - 多线程安全：计时在独立线程中运行
    """

    def __init__(self, config: Optional[TimerConfig] = None):
        """
        初始化计时器控制器

        Args:
            config: 计时器配置
        """
        self.config = config or TimerConfig()
        self._state = TimerState.IDLE
        self._start_time: Optional[float] = None
        self._pause_time: Optional[float] = None
        self._total_start_time: Optional[float] = None
        self._total_pause_time: Optional[float] = None
        self._question_start_time: Optional[float] = None
        self._elapsed_since_last_check: float = 0.0
        self._total_elapsed: float = 0.0
        self._pause_duration: float = 0.0
        self._total_pause_duration: float = 0.0
        self._is_questionExpired: bool = False
        self._is_total_expired: bool = False
        self._lock = threading.Lock()

        # 回调函数
        self._callbacks: Dict[str, Callable] = {}

        # 统计信息
        self._stats = TimerStats(
            per_question_limit=self.config.per_question_time_limit,
            total_limit=self.config.total_time_limit,
        )

    def start_question_timer(self) -> None:
        """开始单题计时"""
        with self._lock:
            self._question_start_time = time.time()
            self._start_time = time.time()
            self._pause_duration = 0.0
            self._elapsed_since_last_check = 0.0
            self._is_questionExpired = False
            self._state = TimerState.RUNNING
            self._update_stats()

    def start_total_timer(self) -> None:
        """开始总计时"""
        with self._lock:
            self._total_start_time = time.time()
            self._total_pause_duration = 0.0
            self._total_elapsed = 0.0
            self._is_total_expired = False

    def start(self) -> None:
        """同时开始单题计时和总计时"""
        self.start_question_timer()
        self.start_total_timer()

    def pause(self) -> None:
        """暂停计时"""
        with self._lock:
            if self._state == TimerState.RUNNING:
                self._pause_time = time.time()
                self._state = TimerState.PAUSED
                self._update_stats()

    def resume(self) -> None:
        """恢复计时"""
        with self._lock:
            if self._state == TimerState.PAUSED and self._pause_time is not None:
                pause_length = time.time() - self._pause_time
                self._pause_duration += pause_length
                self._total_pause_duration += pause_length
                self._pause_time = None
                self._state = TimerState.RUNNING
                self._update_stats()

    def stop_question(self) -> None:
        """停止单题计时"""
        with self._lock:
            if self._state in [TimerState.RUNNING, TimerState.PAUSED]:
                self._state = TimerState.STOPPED
                self._update_stats()

    def stop_total(self) -> None:
        """停止总计时"""
        with self._lock:
            self._is_total_expired = True

    def reset_question(self) -> None:
        """重置单题计时（进入下一题）"""
        with self._lock:
            self._question_start_time = time.time()
            self._start_time = time.time()
            self._pause_duration = 0.0
            self._elapsed_since_last_check = 0.0
            self._is_questionExpired = False
            self._state = TimerState.RUNNING
            self._update_stats()

    def reset_total(self) -> None:
        """重置总计时"""
        with self._lock:
            self._total_start_time = time.time()
            self._total_pause_duration = 0.0
            self._total_elapsed = 0.0
            self._is_total_expired = False

    def reset(self) -> None:
        """同时重置单题和总计时"""
        self.reset_question()
        self.reset_total()

    def check_time(self) -> TimerStats:
        """
        检查当前时间状态

        Returns:
            TimerStats: 当前计时器统计信息
        """
        with self._lock:
            self._update_stats()
            return self._stats

    def get_remaining_percentage(self) -> float:
        """
        获取剩余时间百分比

        Returns:
            剩余时间百分比（0.0 - 1.0）
        """
        with self._lock:
            self._update_stats_no_lock()
            if self._stats.per_question_limit <= 0:
                return 0.0
            return max(0.0, self._stats.remaining_time / self._stats.per_question_limit)

    def is_expired(self) -> bool:
        """
        检查是否已超时

        Returns:
            True表示已超时
        """
        with self._lock:
            self._update_stats_no_lock()
            return self._stats.is_per_question_expired or self._stats.is_total_expired

    def register_callback(self, event: str, callback: Callable[[TimerStats], None]) -> None:
        """
        注册回调函数

        Args:
            event: 事件类型（warning, critical, expired）
            callback: 回调函数
        """
        self._callbacks[event] = callback

    def _update_stats(self) -> None:
        """更新统计信息（带锁）"""
        self._stats.state = self._state
        self._stats.per_question_limit = self.config.per_question_time_limit
        self._stats.total_limit = self.config.total_time_limit
        self._stats.pause_count = (
            1 if self._pause_time else 0
        ) + (1 if self._total_pause_time else 0)

    def _update_stats_no_lock(self) -> None:
        """更新统计信息（不带锁，由调用方保证线程安全）"""
        current_time = time.time()

        # 计算单题已用时间
        if self._start_time is not None:
            base_elapsed = current_time - self._start_time - self._pause_duration
            self._elapsed_since_last_check = max(0.0, base_elapsed)
        else:
            self._elapsed_since_last_check = 0.0

        self._stats.elapsed_time = self._elapsed_since_last_check
        self._stats.remaining_time = max(
            0.0,
            self.config.per_question_time_limit - self._elapsed_since_last_check
        )
        self._stats.is_per_question_expired = (
            self._elapsed_since_last_check >= self.config.per_question_time_limit
        )
        self._is_questionExpired = self._stats.is_per_question_expired

        # 计算总时间
        if self._total_start_time is not None and self.config.total_time_limit is not None:
            total_elapsed = current_time - self._total_start_time - self._total_pause_duration
            self._total_elapsed = max(0.0, total_elapsed)
            self._stats.is_total_expired = (
                self._total_elapsed >= self.config.total_time_limit
            )
            self._is_total_expired = self._stats.is_total_expired

        # 检查是否触发回调
        remaining_ratio = self.get_remaining_percentage()

        if remaining_ratio <= self.config.critical_threshold and not self._is_questionExpired:
            if "critical" in self._callbacks:
                self._callbacks["critical"](self._stats)

        elif remaining_ratio <= self.config.warning_threshold and not self._is_questionExpired:
            if "warning" in self._callbacks:
                self._callbacks["warning"](self._stats)

        if self._is_questionExpired and self._state == TimerState.RUNNING:
            self._state = TimerState.EXPIRED
            if "expired" in self._callbacks:
                self._callbacks["expired"](self._stats)

    def get_stats(self) -> TimerStats:
        """
        获取计时器统计信息

        Returns:
            TimerStats: 计时器统计信息
        """
        with self._lock:
            self._update_stats_no_lock()
            return self._stats

    def format_time(self, seconds: float) -> str:
        """
        格式化时间显示

        Args:
            seconds: 秒数

        Returns:
            格式化的时间字符串（MM:SS）
        """
        minutes = int(seconds) // 60
        secs = int(seconds) % 60
        return f"{minutes:02d}:{secs:02d}"

    def get_time_display(self) -> Dict[str, Any]:
        """
        获取时间显示信息

        Returns:
            包含时间显示信息的字典
        """
        stats = self.get_stats()
        return {
            "elapsed": self.format_time(stats.elapsed_time),
            "remaining": self.format_time(stats.remaining_time),
            "percentage": self.get_remaining_percentage(),
            "is_expired": stats.is_per_question_expired or stats.is_total_expired,
            "state": stats.state.value,
        }