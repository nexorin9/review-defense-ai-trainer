"""
时间压力评估器

评估回答是否因时间压力而受影响，生成时间压力分析报告。
"""

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from enum import Enum

from .timer_controller import TimerStats, TimerState
from .time_pressure_notifier import TimePressureLevel


class TimePressureImpact(Enum):
    """时间压力影响程度"""
    NONE = ("none", "无影响", 0)
    MINOR = ("minor", "轻微影响", 1)
    MODERATE = ("moderate", "中等影响", 2)
    SEVERE = ("severe", "严重影响", 3)

    def __init__(self, code: str, name_cn: str, level: int):
        self.code = code
        self.name_cn = name_cn
        self.level = level


@dataclass
class TimePressureResult:
    """时间压力评估结果"""
    was_rushed: bool                           # 是否匆忙回答
    time_utilization_rate: float               # 时间利用率（0.0-1.0）
    impact_level: TimePressureImpact           # 影响等级
    impact_reason: str                         # 影响原因
    time_management_score: float               # 时间管理评分（0-10）
    suggestions: List[str]                     # 改进建议

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "was_rushed": self.was_rushed,
            "time_utilization_rate": self.time_utilization_rate,
            "impact_level": self.impact_level.name_cn,
            "impact_code": self.impact_level.code,
            "impact_reason": self.impact_reason,
            "time_management_score": self.time_management_score,
            "suggestions": self.suggestions,
        }


class TimePressureEvaluation:
    """
    时间压力评估器

    评估回答是否因时间压力而受影响，生成分析报告和改进建议。
    """

    def __init__(self):
        """初始化时间压力评估器"""
        self._answer_record: Optional[Dict[str, Any]] = None

    def record_answer_timing(
        self,
        question_id: str,
        answer: str,
        stats: TimerStats,
        notification_count: int,
    ) -> None:
        """
        记录回答时序信息

        Args:
            question_id: 问题ID
            answer: 用户回答
            stats: 计时器状态
            notification_count: 通知次数
        """
        self._answer_record = {
            "question_id": question_id,
            "answer": answer,
            "answer_length": len(answer) if answer else 0,
            "stats": stats,
            "notification_count": notification_count,
            "was_answered": bool(answer and answer.strip()),
        }

    def evaluate(self) -> TimePressureResult:
        """
        评估时间压力对回答的影响

        Returns:
            时间压力评估结果
        """
        if self._answer_record is None:
            return self._create_default_result()

        stats = self._answer_record["stats"]
        answer = self._answer_record["answer"]
        notification_count = self._answer_record["notification_count"]
        answer_length = self._answer_record["answer_length"]

        # 计算各项指标
        was_rushed = self._calculate_was_rushed(stats, notification_count)
        utilization_rate = self._calculate_utilization_rate(stats)
        impact_level = self._calculate_impact_level(
            was_rushed, stats, notification_count
        )
        impact_reason = self._generate_impact_reason(
            was_rushed, stats, answer_length
        )
        time_score = self._calculate_time_score(was_rushed, stats, utilization_rate)
        suggestions = self._generate_suggestions(impact_level, was_rushed, stats)

        return TimePressureResult(
            was_rushed=was_rushed,
            time_utilization_rate=utilization_rate,
            impact_level=impact_level,
            impact_reason=impact_reason,
            time_management_score=time_score,
            suggestions=suggestions,
        )

    def _calculate_was_rushed(
        self, stats: TimerStats, notification_count: int
    ) -> bool:
        """
        计算是否匆忙回答

        Args:
            stats: 计时器状态
            notification_count: 通知次数

        Returns:
            True表示匆忙回答
        """
        # 如果收到过紧急或危急通知，说明时间紧张
        if notification_count > 0:
            return True

        # 如果时间用尽或接近用尽
        if stats.is_per_question_expired:
            return True

        # 如果时间利用率很低（回答很短且时间还剩很多，可能是跳过）
        remaining_ratio = 0.0
        if stats.per_question_limit > 0:
            remaining_ratio = stats.remaining_time / stats.per_question_limit

        answer_length = self._answer_record.get("answer_length", 0) if self._answer_record else 0

        # 极短回答且时间还剩很多（可能被时间压力吓到）
        if answer_length < 20 and remaining_ratio > 0.7:
            return True

        return False

    def _calculate_utilization_rate(self, stats: TimerStats) -> float:
        """
        计算时间利用率

        Args:
            stats: 计时器状态

        Returns:
            时间利用率（0.0-1.0）
        """
        if stats.per_question_limit <= 0:
            return 1.0

        if stats.is_per_question_expired:
            return 1.0

        return min(1.0, stats.elapsed_time / stats.per_question_limit)

    def _calculate_impact_level(
        self,
        was_rushed: bool,
        stats: TimerStats,
        notification_count: int,
    ) -> TimePressureImpact:
        """
        计算影响等级

        Args:
            was_rushed: 是否匆忙
            stats: 计时器状态
            notification_count: 通知次数

        Returns:
            影响等级
        """
        if stats.is_per_question_expired:
            return TimePressureImpact.SEVERE

        if notification_count >= 2:
            return TimePressureImpact.SEVERE

        if notification_count == 1 and was_rushed:
            return TimePressureImpact.MODERATE

        if was_rushed:
            return TimePressureImpact.MINOR

        return TimePressureImpact.NONE

    def _generate_impact_reason(
        self,
        was_rushed: bool,
        stats: TimerStats,
        answer_length: int,
    ) -> str:
        """
        生成影响原因

        Args:
            was_rushed: 是否匆忙
            stats: 计时器状态
            answer_length: 回答长度

        Returns:
            影响原因描述
        """
        if stats.is_per_question_expired:
            return "回答在时间截止前未能完整呈现，可能遗漏了重要内容"

        remaining_ratio = 0.0
        if stats.per_question_limit > 0:
            remaining_ratio = stats.remaining_time / stats.per_question_limit

        if remaining_ratio < 0.1:
            return "时间即将用尽时才开始正式回答，可能影响发挥"

        if answer_length < 30 and remaining_ratio < 0.5:
            return "回答内容较短，可能因时间压力未能充分展开"

        if was_rushed:
            return "感受到时间压力，回答节奏偏快，可能影响条理性"

        return "时间安排合理，回答较为从容"

    def _calculate_time_score(
        self,
        was_rushed: bool,
        stats: TimerStats,
        utilization_rate: float,
    ) -> float:
        """
        计算时间管理评分

        Args:
            was_rushed: 是否匆忙
            stats: 计时器状态
            utilization_rate: 时间利用率

        Returns:
            时间管理评分（0-10）
        """
        score = 10.0

        # 时间用尽
        if stats.is_per_question_expired:
            score -= 4.0
        else:
            # 理想情况是用到70%-90%的时间
            if utilization_rate < 0.5:
                score -= (0.5 - utilization_rate) * 4
            elif utilization_rate > 0.95:
                score -= (utilization_rate - 0.95) * 6

        # 匆忙状态
        if was_rushed:
            score -= 1.5

        return max(0.0, min(10.0, score))

    def _generate_suggestions(
        self,
        impact_level: TimePressureImpact,
        was_rushed: bool,
        stats: TimerStats,
    ) -> List[str]:
        """
        生成改进建议

        Args:
            impact_level: 影响等级
            was_rushed: 是否匆忙
            stats: 计时器状态

        Returns:
            改进建议列表
        """
        suggestions = []

        if impact_level == TimePressureImpact.SEVERE:
            suggestions.append("建议在听到问题时先在脑中快速列出回答要点，避免因组织语言而浪费时间")
            suggestions.append("练习时可以有意识地控制节奏，每道题控制在规定时间的70%-80%内完成")
            suggestions.append("正式评审时如果时间紧张，可以先给出结论再补充细节")

        elif impact_level == TimePressureImpact.MODERATE:
            suggestions.append("建议加强时间意识，听到问题后先构思框架再展开回答")
            suggestions.append("练习时可以采用「先多后少」的原则：先给出较全面的回答，根据剩余时间调整详略")

        elif impact_level == TimePressureImpact.MINOR:
            suggestions.append("整体时间管理良好，可以尝试在回答中加入更多细节以提升评分")

        else:
            suggestions.append("时间管理优秀，建议继续保持这种从容的答题节奏")

        # 基于利用率的建议
        utilization = self._calculate_utilization_rate(stats)
        if utilization < 0.6:
            suggestions.append("回答时间利用不充分，建议适当延展回答内容以展示更多知识储备")
        elif utilization > 0.9 and not stats.is_per_question_expired:
            suggestions.append("回答非常充分，时间利用合理，如果能更好地控制节奏效果会更好")

        return suggestions

    def _create_default_result(self) -> TimePressureResult:
        """创建默认结果（无记录时）"""
        return TimePressureResult(
            was_rushed=False,
            time_utilization_rate=0.0,
            impact_level=TimePressureImpact.NONE,
            impact_reason="无时间压力记录",
            time_management_score=10.0,
            suggestions=["无法评估时间压力影响"],
        )

    def get_summary_text(self, result: TimePressureResult) -> str:
        """
        获取评估摘要文本

        Args:
            result: 评估结果

        Returns:
            摘要文本
        """
        lines = []
        lines.append(f"时间管理评分：{result.time_management_score:.1f}/10")
        lines.append(f"影响程度：{result.impact_level.name_cn}")

        if result.was_rushed:
            lines.append(f"具体情况：{result.impact_reason}")

        if result.suggestions:
            lines.append("改进建议：")
            for suggestion in result.suggestions[:2]:
                lines.append(f"  - {suggestion}")

        return "\n".join(lines)


class TimePressureReportGenerator:
    """
    时间压力报告生成器

    生成多轮演练的时间压力综合分析报告。
    """

    def __init__(self):
        """初始化报告生成器"""
        self._round_results: List[TimePressureResult] = []

    def add_round_result(self, result: TimePressureResult) -> None:
        """
        添加单轮评估结果

        Args:
            result: 时间压力评估结果
        """
        self._round_results.append(result)

    def generate_report(self) -> Dict[str, Any]:
        """
        生成综合报告

        Returns:
            综合分析报告字典
        """
        if not self._round_results:
            return {
                "total_rounds": 0,
                "summary": "无时间压力评估数据",
                "overall_assessment": "无数据",
                "recommendations": [],
            }

        # 计算统计数据
        total_rounds = len(self._round_results)
        rushed_count = sum(1 for r in self._round_results if r.was_rushed)
        avg_time_score = sum(r.time_management_score for r in self._round_results) / total_rounds
        avg_utilization = sum(r.time_utilization_rate for r in self._round_results) / total_rounds

        # 统计影响等级分布
        impact_distribution = {}
        for impact in TimePressureImpact:
            impact_distribution[impact.name_cn] = sum(
                1 for r in self._round_results if r.impact_level == impact
            )

        # 生成总体评估
        overall_assessment = self._generate_overall_assessment(
            rushed_count, avg_time_score, impact_distribution
        )

        # 生成综合建议
        recommendations = self._generate_recommendations(
            rushed_count, avg_time_score, avg_utilization, impact_distribution
        )

        return {
            "total_rounds": total_rounds,
            "rushed_rounds": rushed_count,
            "calm_rounds": total_rounds - rushed_count,
            "avg_time_management_score": round(avg_time_score, 1),
            "avg_time_utilization": round(avg_utilization * 100, 1),
            "impact_distribution": impact_distribution,
            "overall_assessment": overall_assessment,
            "recommendations": recommendations,
        }

    def _generate_overall_assessment(
        self,
        rushed_count: int,
        avg_time_score: float,
        impact_distribution: Dict[str, int],
    ) -> str:
        """生成总体评估"""
        if avg_time_score >= 8.5:
            return "时间管理能力优秀，能够从容应对评审的时间压力"
        elif avg_time_score >= 7.0:
            return "时间管理能力良好，能较好地把握答题节奏"
        elif avg_time_score >= 5.0:
            return "时间管理能力一般，部分轮次感受到时间压力"
        else:
            return "时间管理能力有待加强，建议加强时间控制的练习"

    def _generate_recommendations(
        self,
        rushed_count: int,
        avg_time_score: float,
        avg_utilization: float,
        impact_distribution: Dict[str, int],
    ) -> List[str]:
        """生成综合建议"""
        recommendations = []

        if rushed_count > 3:
            recommendations.append("您有较多轮次感到时间紧张，建议在练习中着重培养时间意识")

        severe_count = impact_distribution.get("严重影响", 0)
        if severe_count > 0:
            recommendations.append(f"有{severe_count}轮受到严重时间影响，建议学习「先结论后细节」的答题策略")

        if avg_time_score < 7.0:
            recommendations.append("建议进行专项的时间压力训练，逐步适应评审的节奏")

        if avg_utilization < 0.6:
            recommendations.append("回答内容略显单薄，建议在保持条理的同时适当展开")

        if avg_utilization > 0.95 and rushed_count > 0:
            recommendations.append("时间利用过于充分反而导致紧张，建议适当控制答题详略")

        if not recommendations:
            recommendations.append("继续保持当前的答题节奏和状态")

        return recommendations