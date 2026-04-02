"""
时间压力提示器

在时间不足时给予视觉/文字提示，帮助用户感知时间压力。
"""

import sys
from enum import Enum
from typing import Optional, Callable, List, Dict, Any
from .timer_controller import TimerStats, TimerState


class TimePressureLevel(Enum):
    """时间压力等级"""
    NORMAL = ("normal", "正常", 0)
    WARNING = ("warning", "提醒", 1)
    URGENT = ("urgent", "紧急", 2)
    CRITICAL = ("critical", "危急", 3)

    def __init__(self, code: str, name_cn: str, level: int):
        self.code = code
        self.name_cn = name_cn
        self.level = level


class TimePressureNotifier:
    """
    时间压力提示器

    提供多种提示方式：
    - 控制台颜色输出（ANSI）
    - 进度条显示
    - 闪烁提示
    - 自定义回调
    """

    # ANSI 颜色码
    COLOR_RESET = "\033[0m"
    COLOR_RED = "\033[91m"
    COLOR_YELLOW = "\033[93m"
    COLOR_GREEN = "\033[92m"
    COLOR_CYAN = "\033[96m"

    # 进度条配置
    PROGRESS_BAR_LENGTH = 20

    def __init__(
        self,
        use_color: bool = True,
        show_progress_bar: bool = True,
        enable_blink: bool = False,
    ):
        """
        初始化时间压力提示器

        Args:
            use_color: 是否使用颜色输出
            show_progress_bar: 是否显示进度条
            enable_blink: 是否启用闪烁提示
        """
        self.use_color = use_color and self._supports_color()
        self.show_progress_bar = show_progress_bar
        self.enable_blink = enable_blink
        self._last_level = TimePressureLevel.NORMAL
        self._notification_count = 0
        self._callbacks: List[Callable[[TimePressureLevel, TimerStats], None]] = []

    def _supports_color(self) -> bool:
        """检查终端是否支持颜色"""
        return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()

    def register_callback(
        self, callback: Callable[[TimePressureLevel, TimerStats], None]
    ) -> None:
        """
        注册通知回调

        Args:
            callback: 回调函数，接收时间压力等级和计时器状态
        """
        self._callbacks.append(callback)

    def notify(self, stats: TimerStats) -> TimePressureLevel:
        """
        根据计时器状态发送通知

        Args:
            stats: 计时器状态

        Returns:
            当前时间压力等级
        """
        level = self._calculate_level(stats)

        # 等级变化时发送通知
        if level.level > self._last_level.level:
            self._send_notification(level, stats)
            self._last_level = level

        # 每当检查时都更新显示
        if stats.state == TimerState.RUNNING:
            self._update_display(level, stats)

        return level

    def _calculate_level(self, stats: TimerStats) -> TimePressureLevel:
        """
        计算时间压力等级

        Args:
            stats: 计时器状态

        Returns:
            时间压力等级
        """
        remaining_ratio = 0.0
        if stats.per_question_limit > 0:
            remaining_ratio = stats.remaining_time / stats.per_question_limit

        if remaining_ratio <= 0.10:
            return TimePressureLevel.CRITICAL
        elif remaining_ratio <= 0.25:
            return TimePressureLevel.URGENT
        elif remaining_ratio <= 0.50:
            return TimePressureLevel.WARNING
        else:
            return TimePressureLevel.NORMAL

    def _send_notification(self, level: TimePressureLevel, stats: TimerStats) -> None:
        """
        发送通知

        Args:
            level: 时间压力等级
            stats: 计时器状态
        """
        self._notification_count += 1

        # 调用回调
        for callback in self._callbacks:
            try:
                callback(level, stats)
            except Exception:
                pass

        # 显示控制台通知
        if level == TimePressureLevel.CRITICAL:
            self._show_critical_alert(stats)
        elif level == TimePressureLevel.URGENT:
            self._show_urgent_warning(stats)

    def _update_display(self, level: TimePressureLevel, stats: TimerStats) -> None:
        """
        更新时间显示

        Args:
            level: 时间压力等级
            stats: 计时器状态
        """
        # 回到行首并清除
        sys.stdout.write("\r")
        sys.stdout.write(" " * 80)
        sys.stdout.write("\r")

        # 构建显示字符串
        display = self._build_display_string(level, stats)

        # 输出
        sys.stdout.write(display)
        sys.stdout.flush()

    def _build_display_string(
        self, level: TimePressureLevel, stats: TimerStats
    ) -> str:
        """
        构建显示字符串

        Args:
            level: 时间压力等级
            stats: 计时器状态

        Returns:
            显示字符串
        """
        remaining = int(stats.remaining_time)
        total = stats.per_question_limit
        elapsed = int(stats.elapsed_time)

        # 格式化时间
        time_str = f"剩余: {remaining}秒 / {total}秒"

        # 颜色
        if self.use_color:
            if level == TimePressureLevel.CRITICAL:
                color = self.COLOR_RED
            elif level == TimePressureLevel.URGENT:
                color = self.COLOR_YELLOW
            elif level == TimePressureLevel.WARNING:
                color = self.COLOR_CYAN
            else:
                color = self.COLOR_GREEN
            time_str = f"{color}{time_str}{self.COLOR_RESET}"

        # 进度条
        if self.show_progress_bar:
            progress = self._build_progress_bar(stats.remaining_time, total, level)
            return f"{time_str} {progress}"

        return time_str

    def _build_progress_bar(
        self, remaining: float, total: int, level: TimePressureLevel
    ) -> str:
        """
        构建进度条

        Args:
            remaining: 剩余时间
            total: 总时间
            level: 时间压力等级

        Returns:
            进度条字符串
        """
        if total <= 0:
            total = 1

        remaining_ratio = max(0.0, min(1.0, remaining / total))
        filled_length = int(self.PROGRESS_BAR_LENGTH * remaining_ratio)
        empty_length = self.PROGRESS_BAR_LENGTH - filled_length

        # 颜色块字符
        if self.use_color:
            if level == TimePressureLevel.CRITICAL:
                bar_color = self.COLOR_RED
            elif level == TimePressureLevel.URGENT:
                bar_color = self.COLOR_YELLOW
            elif level == TimePressureLevel.WARNING:
                bar_color = self.COLOR_CYAN
            else:
                bar_color = self.COLOR_GREEN

            bar = f"{bar_color}{'█' * filled_length}{self.COLOR_RESET}{'░' * empty_length}"
        else:
            bar = f"{'#' * filled_length}{'-' * empty_length}"

        return f"[{bar}]"

    def _show_critical_alert(self, stats: TimerStats) -> None:
        """显示危急警报"""
        print()
        alert_msg = "【时间到！请立即回答！】"
        if self.use_color:
            alert_msg = f"{self.COLOR_RED}{self._blink_text(alert_msg)}{self.COLOR_RESET}"
        print(alert_msg)

    def _show_urgent_warning(self, stats: TimerStats) -> None:
        """显示紧急警告"""
        print()
        remaining = int(stats.remaining_time)
        warning_msg = f"【时间紧张！还剩 {remaining} 秒】"
        if self.use_color:
            warning_msg = f"{self.COLOR_YELLOW}{warning_msg}{self.COLOR_RESET}"
        print(warning_msg)

    def _blink_text(self, text: str) -> str:
        """
        生成闪烁文本（模拟）

        Args:
            text: 文本内容

        Returns:
            闪烁文本
        """
        if self.enable_blink:
            # ANSI 闪烁代码（部分终端不支持）
            return f"\033[5m{text}\033[0m"
        return text

    def clear_display(self) -> None:
        """清除时间显示"""
        sys.stdout.write("\r")
        sys.stdout.write(" " * 80)
        sys.stdout.write("\r")
        sys.stdout.flush()

    def reset(self) -> None:
        """重置提示器状态"""
        self._last_level = TimePressureLevel.NORMAL
        self._notification_count = 0
        self.clear_display()

    def get_notification_count(self) -> int:
        """
        获取通知计数

        Returns:
            发送的通知数量
        """
        return self._notification_count

    def get_current_level(self) -> TimePressureLevel:
        """
        获取当前时间压力等级

        Returns:
            当前时间压力等级
        """
        return self._last_level

    def get_level_info(self, level: TimePressureLevel) -> Dict[str, Any]:
        """
        获取时间压力等级信息

        Args:
            level: 时间压力等级

        Returns:
            等级信息字典
        """
        info_map = {
            TimePressureLevel.NORMAL: {
                "name": "正常",
                "color": "green",
                "description": "时间充裕，可以仔细思考",
                "suggestion": "建议有条理地组织回答",
            },
            TimePressureLevel.WARNING: {
                "name": "提醒",
                "color": "cyan",
                "description": "时间过半，需要注意节奏",
                "suggestion": "建议抓紧时间组织要点",
            },
            TimePressureLevel.URGENT: {
                "name": "紧急",
                "color": "yellow",
                "description": "时间不多，需要加快速度",
                "suggestion": "建议先回答要点，后续补充",
            },
            TimePressureLevel.CRITICAL: {
                "name": "危急",
                "color": "red",
                "description": "时间即将用完",
                "suggestion": "请立即给出简要回答",
            },
        }
        return info_map.get(level, info_map[TimePressureLevel.NORMAL])


class TimePressureDisplay:
    """
    时间压力显示（用于Web/HTML集成）

    提供JSON格式的时间压力信息，供前端渲染使用。
    """

    @staticmethod
    def get_display_data(stats: TimerStats, level: TimePressureLevel) -> Dict[str, Any]:
        """
        获取显示数据

        Args:
            stats: 计时器状态
            level: 时间压力等级

        Returns:
            显示数据字典
        """
        remaining_ratio = 0.0
        if stats.per_question_limit > 0:
            remaining_ratio = stats.remaining_time / stats.per_question_limit

        return {
            "elapsed_seconds": stats.elapsed_time,
            "remaining_seconds": stats.remaining_time,
            "total_seconds": stats.per_question_limit,
            "remaining_percentage": remaining_ratio * 100,
            "level": level.code,
            "level_name": level.name_cn,
            "level_color": TimePressureDisplay._get_level_color(level),
            "is_expired": stats.is_per_question_expired or stats.is_total_expired,
            "state": stats.state.value,
        }

    @staticmethod
    def _get_level_color(level: TimePressureLevel) -> str:
        """获取等级对应的颜色"""
        color_map = {
            TimePressureLevel.NORMAL: "#4CAF50",    # 绿色
            TimePressureLevel.WARNING: "#00BCD4",    # 青色
            TimePressureLevel.URGENT: "#FF9800",    # 橙色
            TimePressureLevel.CRITICAL: "#F44336",  # 红色
        }
        return color_map.get(level, "#4CAF50")

    @staticmethod
    def get_progress_bar_data(stats: TimerStats, level: TimePressureLevel) -> Dict[str, Any]:
        """
        获取进度条数据

        Args:
            stats: 计时器状态
            level: 时间压力等级

        Returns:
            进度条数据字典
        """
        remaining_ratio = 0.0
        if stats.per_question_limit > 0:
            remaining_ratio = stats.remaining_time / stats.per_question_limit

        return {
            "percentage": remaining_ratio * 100,
            "color": TimePressureDisplay._get_level_color(level),
            "segments": TimePressureDisplay._get_progress_segments(remaining_ratio, level),
        }

    @staticmethod
    def _get_progress_segments(ratio: float, level: TimePressureLevel) -> List[Dict[str, Any]]:
        """获取进度条分段数据"""
        total_segments = 10
        filled = int(ratio * total_segments)

        segments = []
        for i in range(total_segments):
            is_filled = i < filled
            is_critical = level == TimePressureLevel.CRITICAL and is_filled
            segments.append({
                "index": i,
                "filled": is_filled,
                "critical": is_critical,
            })

        return segments