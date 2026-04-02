"""
难度自适应器

根据历史回答质量动态调整后续问题难度，实现个性化学习路径。
"""

from typing import List, Optional, Dict, Any
from enum import Enum
from dataclasses import dataclass, field


class DifficultyLevel(Enum):
    """难度级别枚举"""
    BASIC = ("基础", "basic", 1)
    APPLIED = ("应用", "applied", 2)
    ANALYSIS = ("分析", "analysis", 3)

    def __init__(self, name_cn: str, code: str, level: int):
        self._name_cn = name_cn
        self._code = code
        self._level = level

    @property
    def name_cn(self) -> str:
        return self._name_cn

    @property
    def code(self) -> str:
        return self._code

    @property
    def level(self) -> int:
        return self._level

    @classmethod
    def from_string(cls, value: str) -> "DifficultyLevel":
        """从字符串获取难度级别"""
        mapping = {
            "基础": cls.BASIC,
            "basic": cls.BASIC,
            "应用": cls.APPLIED,
            "applied": cls.APPLIED,
            "分析": cls.ANALYSIS,
            "analysis": cls.ANALYSIS,
        }
        return mapping.get(value, cls.APPLIED)

    @classmethod
    def from_level(cls, level: int) -> "DifficultyLevel":
        """从等级数字获取难度级别"""
        mapping = {1: cls.BASIC, 2: cls.APPLIED, 3: cls.ANALYSIS}
        return mapping.get(level, cls.APPLIED)


class AnswerQualityScore(Enum):
    """回答质量分数枚举"""
    EXCELLENT = 3  # 优秀：全面、准确、有深度
    GOOD = 2       # 良好：基本准确，但不够深入
    ACCEPTABLE = 1 # 可接受：有明显遗漏
    POOR = 0       # 较差：回答错误或严重遗漏


@dataclass
class DifficultyTransition:
    """难度过渡记录"""
    from_difficulty: DifficultyLevel
    to_difficulty: DifficultyLevel
    reason: str
    round_number: int


@dataclass
class DifficultyAdapterState:
    """难度适配器状态"""
    current_difficulty: DifficultyLevel = DifficultyLevel.APPLIED
    consecutive_excellent: int = 0
    consecutive_poor: int = 0
    recent_qualities: List[AnswerQualityScore] = field(default_factory=list)
    transitions: List[DifficultyTransition] = field(default_factory=list)
    total_rounds: int = 0


class DifficultyAdapter:
    """
    难度自适应器

    根据被评审者最近几轮的回答质量，动态调整后续问题的难度级别。
    实现策略：
    - 连续优秀回答（3次及以上）：提升难度
    - 连续较差回答（3次及以上）：降低难度
    - 波动较大：保持当前难度
    """

    # 连续优秀次数阈值（达到此阈值则提升难度）
    EXCELLENT_THRESHOLD = 3

    # 连续较差次数阈值（达到此阈值则降低难度）
    POOR_THRESHOLD = 3

    # 难度递进路径
    DIFFICULTY_ASCENT_PATH = [
        DifficultyLevel.BASIC,
        DifficultyLevel.APPLIED,
        DifficultyLevel.ANALYSIS,
    ]

    # 难度下降路径
    DIFFICULTY_DESCENT_PATH = [
        DifficultyLevel.ANALYSIS,
        DifficultyLevel.APPLIED,
        DifficultyLevel.BASIC,
    ]

    def __init__(
        self,
        initial_difficulty: DifficultyLevel = DifficultyLevel.APPLIED,
        enable_adaptation: bool = True,
    ):
        """
        初始化难度自适应器

        Args:
            initial_difficulty: 初始难度级别
            enable_adaptation: 是否启用自适应调整
        """
        self._state = DifficultyAdapterState(current_difficulty=initial_difficulty)
        self._enable_adaptation = enable_adaptation

    @property
    def current_difficulty(self) -> DifficultyLevel:
        """获取当前难度级别"""
        return self._state.current_difficulty

    @property
    def state(self) -> DifficultyAdapterState:
        """获取完整状态"""
        return self._state

    def record_answer_quality(
        self, quality: AnswerQualityScore, round_number: int
    ) -> Optional[DifficultyTransition]:
        """
        记录一轮回答质量，并返回是否发生了难度变化

        Args:
            quality: 回答质量
            round_number: 当前轮次

        Returns:
            难度变化记录，若无变化则返回None
        """
        self._state.total_rounds += 1
        self._state.recent_qualities.append(quality)

        # 只保留最近5次记录
        if len(self._state.recent_qualities) > 5:
            self._state.recent_qualities.pop(0)

        # 更新连续计数
        if quality == AnswerQualityScore.EXCELLENT:
            self._state.consecutive_excellent += 1
            self._state.consecutive_poor = 0
        elif quality == AnswerQualityScore.POOR:
            self._state.consecutive_poor += 1
            self._state.consecutive_excellent = 0
        else:
            self._state.consecutive_excellent = 0
            self._state.consecutive_poor = 0

        # 根据计数判断是否需要调整难度
        return self._evaluate_difficulty_change(round_number)

    def _evaluate_difficulty_change(
        self, round_number: int
    ) -> Optional[DifficultyTransition]:
        """
        评估是否需要调整难度

        Args:
            round_number: 当前轮次

        Returns:
            难度变化记录
        """
        if not self._enable_adaptation:
            return None

        current = self._state.current_difficulty

        # 检查是否满足提升条件
        if self._should_increase_difficulty():
            new_difficulty = self._get_next_higher_difficulty(current)
            if new_difficulty and new_difficulty != current:
                transition = DifficultyTransition(
                    from_difficulty=current,
                    to_difficulty=new_difficulty,
                    reason=f"连续{self.EXCELLENT_THRESHOLD}次优秀回答，提升难度",
                    round_number=round_number,
                )
                self._state.transitions.append(transition)
                self._state.current_difficulty = new_difficulty
                return transition

        # 检查是否满足降低条件
        if self._should_decrease_difficulty():
            new_difficulty = self._get_next_lower_difficulty(current)
            if new_difficulty and new_difficulty != current:
                transition = DifficultyTransition(
                    from_difficulty=current,
                    to_difficulty=new_difficulty,
                    reason=f"连续{self.POOR_THRESHOLD}次较差回答，降低难度",
                    round_number=round_number,
                )
                self._state.transitions.append(transition)
                self._state.current_difficulty = new_difficulty
                return transition

        return None

    def _should_increase_difficulty(self) -> bool:
        """判断是否应该提升难度"""
        return (
            self._state.consecutive_excellent >= self.EXCELLENT_THRESHOLD
            and self._state.current_difficulty != DifficultyLevel.ANALYSIS
        )

    def _should_decrease_difficulty(self) -> bool:
        """判断是否应该降低难度"""
        return (
            self._state.consecutive_poor >= self.POOR_THRESHOLD
            and self._state.current_difficulty != DifficultyLevel.BASIC
        )

    def _get_next_higher_difficulty(
        self, current: DifficultyLevel
    ) -> Optional[DifficultyLevel]:
        """获取下一个更高难度"""
        try:
            idx = self.DIFFICULTY_ASCENT_PATH.index(current)
            if idx < len(self.DIFFICULTY_ASCENT_PATH) - 1:
                return self.DIFFICULTY_ASCENT_PATH[idx + 1]
        except ValueError:
            pass
        return None

    def _get_next_lower_difficulty(
        self, current: DifficultyLevel
    ) -> Optional[DifficultyLevel]:
        """获取下一个更低难度"""
        try:
            idx = self.DIFFICULTY_DESCENT_PATH.index(current)
            if idx < len(self.DIFFICULTY_DESCENT_PATH) - 1:
                return self.DIFFICULTY_DESCENT_PATH[idx + 1]
        except ValueError:
            pass
        return None

    def get_recommended_difficulty(self) -> DifficultyLevel:
        """获取推荐的难度级别"""
        return self._state.current_difficulty

    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "current_difficulty": self._state.current_difficulty.name_cn,
            "total_rounds": self._state.total_rounds,
            "consecutive_excellent": self._state.consecutive_excellent,
            "consecutive_poor": self._state.consecutive_poor,
            "transitions_count": len(self._state.transitions),
            "recent_qualities": [q.name for q in self._state.recent_qualities[-5:]],
        }

    def get_transition_history(self) -> List[Dict[str, Any]]:
        """获取难度变化历史"""
        return [
            {
                "from": t.from_difficulty.name_cn,
                "to": t.to_difficulty.name_cn,
                "reason": t.reason,
                "round": t.round_number,
            }
            for t in self._state.transitions
        ]

    def reset(self, initial_difficulty: DifficultyLevel = DifficultyLevel.APPLIED) -> None:
        """重置自适应器状态"""
        self._state = DifficultyAdapterState(current_difficulty=initial_difficulty)

    def set_difficulty(self, difficulty: DifficultyLevel) -> None:
        """手动设置难度"""
        self._state.current_difficulty = difficulty
        self._state.consecutive_excellent = 0
        self._state.consecutive_poor = 0

    def get_difficulty_hint(self) -> str:
        """
        获取当前难度的提示信息

        Returns:
            难度提示字符串
        """
        difficulty_hints = {
            DifficultyLevel.BASIC: "当前难度为基础级别，重点考察基本概念和制度记忆",
            DifficultyLevel.APPLIED: "当前难度为应用级别，重点考察流程理解和实际应用",
            DifficultyLevel.ANALYSIS: "当前难度为分析级别，重点考察深度思考和管理视角",
        }
        return difficulty_hints.get(self._state.current_difficulty, "")