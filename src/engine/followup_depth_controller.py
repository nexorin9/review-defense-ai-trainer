"""
追问深度控制器

控制多轮追问的深度和轮次，实现渐进式深入提问。
"""

from typing import Dict, Any, List, Optional, Tuple
from enum import Enum
from dataclasses import dataclass


class FollowUpDepth(Enum):
    """追问深度枚举"""
    SUPERFICIAL = ("浅层", 1)      # 浅层追问：确认、补充
    INTERMEDIATE = ("中层", 2)     # 中层追问：举例、细节
    DEEP = ("深层", 3)            # 深层追问：原因、分析、改进

    def __init__(self, name_cn: str, level: int):
        self._name_cn = name_cn
        self._level = level

    @property
    def name_cn(self) -> str:
        return self._name_cn

    @property
    def level(self) -> int:
        return self._level


@dataclass
class FollowUpRecord:
    """追问记录"""
    round_number: int
    depth: FollowUpDepth
    question: str
    answered: bool
    quality_score: float


class FollowUpDepthController:
    """
    追问深度控制器

    根据回答质量和当前轮次，动态控制追问的深度和轮次。
    策略：
    - 优秀回答：允许深层追问，最多2轮
    - 良好回答：中层追问，最多1-2轮
    - 一般回答：浅层追问，最多1轮
    - 较差回答：一般不追问，或浅层补充
    """

    # 难度级别对应的最大追问轮次
    MAX_FOLLOWUP_ROUNDS = {
        "基础": 1,
        "应用": 2,
        "分析": 3,
    }

    # 难度级别对应的追问深度策略
    DEPTH_STRATEGY = {
        "基础": FollowUpDepth.SUPERFICIAL,
        "应用": FollowUpDepth.INTERMEDIATE,
        "分析": FollowUpDepth.DEEP,
    }

    # 回答质量到初始深度的映射
    QUALITY_TO_DEPTH = {
        9: FollowUpDepth.DEEP,      # 优秀：深层
        7: FollowUpDepth.INTERMEDIATE,  # 良好：中层
        5: FollowUpDepth.INTERMEDIATE,  # 一般：中层
        3: FollowUpDepth.SUPERFICIAL,    # 较差：浅层
        1: FollowUpDepth.SUPERFICIAL,    # 差：浅层
    }

    # 深度追问内容模板
    DEPTH_TEMPLATES = {
        FollowUpDepth.SUPERFICIAL: [
            "能具体说说吗？",
            "有什么补充吗？",
            "还有其他吗？",
        ],
        FollowUpDepth.INTERMEDIATE: [
            "能举个具体例子说明吗？",
            "能详细说说执行流程吗？",
            "有什么记录可以证明吗？",
            "执行中遇到过什么困难吗？",
        ],
        FollowUpDepth.DEEP: [
            "能深入分析一下原因吗？",
            "您认为还有什么可以改进的？",
            "和其他科室相比有什么特色？",
            "如果遇到这种情况怎么处理？",
        ],
    }

    def __init__(
        self,
        max_followup_rounds: int = 2,
        base_depth: FollowUpDepth = FollowUpDepth.INTERMEDIATE,
    ):
        """
        初始化追问深度控制器

        Args:
            max_followup_rounds: 最大追问轮次
            base_depth: 基础追问深度
        """
        self._max_followup_rounds = max_followup_rounds
        self._base_depth = base_depth
        self._followup_records: List[FollowUpRecord] = []
        self._current_followup_count = 0

    @property
    def current_followup_count(self) -> int:
        """获取当前已追问次数"""
        return self._current_followup_count

    def should_follow_up(
        self,
        overall_score: float,
        difficulty: str,
        current_round: int,
        max_rounds: int,
    ) -> bool:
        """
        判断是否应该追问

        Args:
            overall_score: 总体评分 (1-10)
            difficulty: 当前问题难度
            current_round: 当前轮次
            max_rounds: 最大轮次

        Returns:
            是否应该追问
        """
        # 最后一轮一般不追问
        if current_round >= max_rounds - 1:
            return False

        # 获取该难度允许的最大追问轮次
        max_for_difficulty = self.MAX_FOLLOWUP_ROUNDS.get(difficulty, 2)

        # 检查是否还有追问配额
        if self._current_followup_count >= max_for_difficulty:
            return False

        # 根据评分判断
        # 评分极高或极低时，追问策略不同
        if overall_score >= 9:
            # 优秀回答：允许追问深入问题
            return self._current_followup_count < min(max_for_difficulty, 2)
        elif overall_score >= 7:
            # 良好回答：允许1-2轮追问
            return self._current_followup_count < max_for_difficulty - 1
        elif overall_score >= 5:
            # 一般回答：允许1轮追问
            return self._current_followup_count < 1
        else:
            # 较差回答：一般不追问
            return self._current_followup_count < 1 and overall_score >= 3

    def get_next_followup_depth(
        self,
        overall_score: float,
        difficulty: str,
        previous_depth: Optional[FollowUpDepth] = None,
    ) -> FollowUpDepth:
        """
        获取下一轮追问的深度

        Args:
            overall_score: 总体评分
            difficulty: 当前难度
            previous_depth: 上一轮追问深度

        Returns:
            追问深度
        """
        # 如果已经追问过，逐步加深
        if previous_depth == FollowUpDepth.SUPERFICIAL:
            return FollowUpDepth.INTERMEDIATE
        elif previous_depth == FollowUpDepth.INTERMEDIATE:
            return FollowUpDepth.DEEP

        # 根据评分确定初始深度
        initial_depth = self._get_initial_depth(overall_score)

        # 根据难度调整
        difficulty_depth = self.DEPTH_STRATEGY.get(difficulty, FollowUpDepth.INTERMEDIATE)

        # 取评分深度和难度深度的较高者
        if initial_depth.level > difficulty_depth.level:
            return initial_depth
        return difficulty_depth

    def _get_initial_depth(self, overall_score: float) -> FollowUpDepth:
        """根据评分获取初始追问深度"""
        if overall_score >= 9:
            return FollowUpDepth.DEEP
        elif overall_score >= 6:
            return FollowUpDepth.INTERMEDIATE
        else:
            return FollowUpDepth.SUPERFICIAL

    def generate_followup_question(
        self,
        depth: FollowUpDepth,
        context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        生成追问问题

        Args:
            depth: 追问深度
            context: 上下文信息（包含原问题、回答等）

        Returns:
            追问问题文本
        """
        templates = self.DEPTH_TEMPLATES[depth]

        # 如果有上下文，可以生成更个性化的追问
        if context:
            original_question = context.get("original_question", "")
            previous_answer = context.get("previous_answer", "")
            keywords = context.get("keywords", [])

            # 根据关键词生成个性化追问
            if keywords:
                mentioned = [k for k in keywords if k in previous_answer]
                missing = [k for k in keywords if k not in previous_answer]
                if missing and depth == FollowUpDepth.INTERMEDIATE:
                    mentioned_str = mentioned[0] if mentioned else '相关内容'
                    missing_str = missing[0]
                    return f"您提到了{mentioned_str}，能详细说说{missing_str}方面的内容吗？"

        # 返回随机模板
        import random
        return random.choice(templates)

    def record_followup(
        self,
        round_number: int,
        depth: FollowUpDepth,
        question: str,
        answered: bool,
        quality_score: float,
    ) -> None:
        """
        记录一次追问

        Args:
            round_number: 轮次
            depth: 追问深度
            question: 追问内容
            answered: 是否已回答
            quality_score: 回答质量评分
        """
        record = FollowUpRecord(
            round_number=round_number,
            depth=depth,
            question=question,
            answered=answered,
            quality_score=quality_score,
        )
        self._followup_records.append(record)
        self._current_followup_count += 1

    def get_followup_history(self) -> List[Dict[str, Any]]:
        """
        获取追问历史

        Returns:
            追问历史列表
        """
        return [
            {
                "round": r.round_number,
                "depth": r.depth.name_cn,
                "question": r.question,
                "answered": r.answered,
                "quality_score": r.quality_score,
            }
            for r in self._followup_records
        ]

    def can_continue_followup(
        self,
        overall_score: float,
        difficulty: str,
    ) -> Tuple[bool, str]:
        """
        判断是否可以继续追问

        Args:
            overall_score: 总体评分
            difficulty: 当前难度

        Returns:
            (是否可以继续, 原因)
        """
        max_for_difficulty = self.MAX_FOLLOWUP_ROUNDS.get(difficulty, 2)

        if self._current_followup_count >= max_for_difficulty:
            return False, f"已达该难度最大追问次数({max_for_difficulty})"

        # 根据评分判断
        if overall_score >= 9 and self._current_followup_count >= 2:
            return False, "优秀回答已追问充分"
        elif overall_score >= 7 and self._current_followup_count >= 1:
            return False, "良好回答已追问一轮"
        elif overall_score < 3:
            return False, "回答质量较差，不宜继续追问"

        return True, "可以继续追问"

    def reset(self) -> None:
        """重置追问控制器状态"""
        self._followup_records.clear()
        self._current_followup_count = 0

    def get_depth_for_difficulty(self, difficulty: str) -> FollowUpDepth:
        """
        获取难度对应的标准追问深度

        Args:
            difficulty: 难度级别

        Returns:
            追问深度
        """
        return self.DEPTH_STRATEGY.get(difficulty, FollowUpDepth.INTERMEDIATE)

    def get_statistics(self) -> Dict[str, Any]:
        """
        获取追问统计信息

        Returns:
            统计信息字典
        """
        total_followups = len(self._followup_records)
        if total_followups == 0:
            return {
                "total_followups": 0,
                "average_depth": "无",
                "answered_rate": "无",
            }

        depth_counts = {}
        for record in self._followup_records:
            depth_counts[record.depth.name_cn] = depth_counts.get(record.depth.name_cn, 0) + 1

        answered_count = sum(1 for r in self._followup_records if r.answered)

        return {
            "total_followups": total_followups,
            "depth_distribution": depth_counts,
            "average_depth": max(depth_counts, key=depth_counts.get) if depth_counts else "无",
            "answered_rate": f"{answered_count}/{total_followups}",
        }