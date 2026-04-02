"""
综合评分报告生成器

生成结构化的评审评分报告，包含各维度得分、总分、评语和改进建议。
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any

from .answer_evaluator import EvaluationResult
from .improvement_generator import ImprovementSuggestion, ImprovementGenerator
from .evaluation_criteria import ScoreDimension, ScoreLevel


@dataclass
class RoundScore:
    """单轮评分详情"""
    round_number: int
    question_preview: str  # 问题摘要（前50字）
    answer_preview: str   # 回答摘要（前50字）
    evaluation: EvaluationResult


@dataclass
class ScoreReport:
    """
    综合评分报告

    包含多轮对话的完整评分报告。
    """

    # 报告ID
    report_id: str

    # 场景类型
    scenario_type: str

    # 被评审角色
    review_role: str

    # 总问答轮次
    total_rounds: int

    # 各轮评分
    round_scores: List[RoundScore]

    # 综合评分（所有轮次的加权平均）
    overall_score: float

    # 综合评分等级
    overall_level: ScoreLevel

    # 综合评语
    overall_comment: str

    # 各维度平均得分
    dimension_averages: Dict[str, float]

    # 亮点总结
    strengths: List[str] = field(default_factory=list)

    # 不足总结
    weaknesses: List[str] = field(default_factory=list)

    # 改进建议
    improvement_suggestions: List[Dict[str, Any]] = field(default_factory=list)

    # 练习计划（可选）
    practice_plan: Optional[Dict[str, Any]] = None

    # 报告生成时间
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    # 元数据
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """导出为字典"""
        return {
            "report_id": self.report_id,
            "scenario_type": self.scenario_type,
            "review_role": self.review_role,
            "total_rounds": self.total_rounds,
            "round_scores": [
                {
                    "round_number": rs.round_number,
                    "question_preview": rs.question_preview,
                    "answer_preview": rs.answer_preview,
                    "evaluation": rs.evaluation.to_dict(),
                }
                for rs in self.round_scores
            ],
            "overall_score": self.overall_score,
            "overall_level": self.overall_level.value,
            "overall_comment": self.overall_comment,
            "dimension_averages": self.dimension_averages,
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
            "improvement_suggestions": self.improvement_suggestions,
            "practice_plan": self.practice_plan,
            "generated_at": self.generated_at,
            "metadata": self.metadata or {},
        }

    def to_json(self) -> str:
        """导出为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def get_summary(self) -> str:
        """获取简洁的摘要"""
        return (
            f"评审类型：{self.scenario_type}\n"
            f"被评审角色：{self.review_role}\n"
            f"问答轮次：{self.total_rounds}轮\n"
            f"综合评分：{self.overall_score}/10 ({self.overall_level.value})\n"
        )


class ScoreReportGenerator:
    """
    综合评分报告生成器

    生成完整的评审评分报告。
    """

    # 各维度权重
    DIMENSION_WEIGHTS = {
        ScoreDimension.COMPLETENESS: 0.30,
        ScoreDimension.ACCURACY: 0.30,
        ScoreDimension.ORGANIZATION: 0.20,
        ScoreDimension.PROFESSIONALISM: 0.20,
    }

    def __init__(self):
        """初始化报告生成器"""
        self.improvement_generator = ImprovementGenerator()

    def generate_report(
        self,
        scenario_type: str,
        review_role: str,
        round_evaluations: List[Dict[str, Any]],
    ) -> ScoreReport:
        """
        生成综合评分报告

        Args:
            scenario_type: 场景类型
            review_role: 被评审角色
            round_evaluations: 每轮评估的列表，每项包含:
                - question: 问题
                - answer: 回答
                - evaluation: EvaluationResult

        Returns:
            ScoreReport: 综合评分报告
        """
        import uuid

        round_scores = []
        all_dimensions: Dict[ScoreDimension, List[float]] = {d: [] for d in ScoreDimension}
        all_strengths: List[str] = []
        all_weaknesses: List[str] = []

        for i, round_data in enumerate(round_evaluations, 1):
            evaluation = round_data["evaluation"]
            question = round_data["question"]
            answer = round_data["answer"]

            # 记录各维度得分
            for dim_score in evaluation.dimension_scores:
                all_dimensions[dim_score.dimension].append(dim_score.score)

            # 收集亮点和不足
            all_strengths.extend(evaluation.strengths)
            all_weaknesses.extend(evaluation.weaknesses)

            # 创建轮次评分
            round_scores.append(RoundScore(
                round_number=i,
                question_preview=question[:50] + "..." if len(question) > 50 else question,
                answer_preview=answer[:50] + "..." if len(answer) > 50 else answer,
                evaluation=evaluation,
            ))

        # 计算各维度平均分
        dimension_averages = {}
        for dim, scores in all_dimensions.items():
            if scores:
                dimension_averages[dim.value] = round(sum(scores) / len(scores), 1)
            else:
                dimension_averages[dim.value] = 0.0

        # 计算综合评分
        overall_score = sum(
            dimension_averages[dim.value] * weight
            for dim, weight in self.DIMENSION_WEIGHTS.items()
        )
        overall_score = round(overall_score, 1)
        overall_level = self._get_level_from_score(overall_score)

        # 生成综合评语
        overall_comment = self._generate_overall_comment(
            overall_score,
            dimension_averages,
            len(round_evaluations),
        )

        # 提取高频亮点和不足
        strengths = self._aggregate_strengths(all_strengths)
        weaknesses = self._aggregate_weaknesses(all_weaknesses)

        # 生成改进建议（基于最后一轮评估）
        improvement_suggestions = []
        if round_evaluations:
            last_evaluation = round_evaluations[-1]["evaluation"]
            suggestions = self.improvement_generator.generate(
                last_evaluation,
                scenario_type,
                review_role,
            )
            improvement_suggestions = [s.to_dict() for s in suggestions]

        # 生成练习计划
        practice_plan = None
        if round_evaluations:
            last_evaluation = round_evaluations[-1]["evaluation"]
            practice_plan = self.improvement_generator.generate_practice_plan(
                last_evaluation,
            )

        return ScoreReport(
            report_id=str(uuid.uuid4())[:8],
            scenario_type=scenario_type,
            review_role=review_role,
            total_rounds=len(round_evaluations),
            round_scores=round_scores,
            overall_score=overall_score,
            overall_level=overall_level,
            overall_comment=overall_comment,
            dimension_averages=dimension_averages,
            strengths=strengths,
            weaknesses=weaknesses,
            improvement_suggestions=improvement_suggestions,
            practice_plan=practice_plan,
        )

    def _get_level_from_score(self, score: float) -> ScoreLevel:
        """根据得分获取等级"""
        if score >= 9:
            return ScoreLevel.EXCELLENT
        elif score >= 7:
            return ScoreLevel.GOOD
        elif score >= 5:
            return ScoreLevel.FAIR
        elif score >= 3:
            return ScoreLevel.POOR
        else:
            return ScoreLevel.VERY_POOR

    def _generate_overall_comment(
        self,
        overall_score: float,
        dimension_averages: Dict[str, float],
        round_count: int,
    ) -> str:
        """生成综合评语"""
        comments = []

        # 总体评价
        if overall_score >= 9:
            comments.append("整体表现优秀，展现了扎实的专业知识和良好的应变能力。")
        elif overall_score >= 7:
            comments.append("整体表现良好，基本满足评审要求。")
        elif overall_score >= 5:
            comments.append("整体表现一般，需要针对薄弱环节加强练习。")
        else:
            comments.append("整体表现未能达到评审要求，建议系统复习后再练习。")

        # 维度分析
        lowest_dims = sorted(
            dimension_averages.items(),
            key=lambda x: x[1]
        )[:2]

        if lowest_dims:
            dim_names = {
                "completeness": "完整性",
                "accuracy": "准确性",
                "organization": "条理性",
                "professionalism": "专业性",
            }
            lowest_names = [dim_names.get(d[0], d[0]) for d in lowest_dims]
            comments.append(f"建议重点关注：{'/'.join(lowest_names)}。")

        # 轮次建议
        if round_count < 3:
            comments.append("建议增加练习轮次，熟能生巧。")

        return " ".join(comments)

    def _aggregate_strengths(self, all_strengths: List[str]) -> List[str]:
        """汇总亮点，取前3个"""
        # 简单的频率统计
        strength_count: Dict[str, int] = {}
        for s in all_strengths:
            strength_count[s] = strength_count.get(s, 0) + 1

        sorted_strengths = sorted(
            strength_count.items(),
            key=lambda x: x[1],
            reverse=True
        )

        return [s[0] for s in sorted_strengths[:3]]

    def _aggregate_weaknesses(self, all_weaknesses: List[str]) -> List[str]:
        """汇总不足，取前3个"""
        weakness_count: Dict[str, int] = {}
        for w in all_weaknesses:
            weakness_count[w] = weakness_count.get(w, 0) + 1

        sorted_weaknesses = sorted(
            weakness_count.items(),
            key=lambda x: x[1],
            reverse=True
        )

        return [w[0] for w in sorted_weaknesses[:3]]

    def format_report_as_text(self, report: ScoreReport) -> str:
        """
        将报告格式化为易读的文本

        Args:
            report: 评分报告

        Returns:
            str: 格式化后的文本
        """
        lines = []
        lines.append("=" * 60)
        lines.append("评审评分报告")
        lines.append("=" * 60)
        lines.append("")
        lines.append(f"报告编号：{report.report_id}")
        lines.append(f"生成时间：{report.generated_at}")
        lines.append("")
        lines.append("-" * 40)
        lines.append("基本信息")
        lines.append("-" * 40)
        lines.append(f"评审类型：{report.scenario_type}")
        lines.append(f"被评审角色：{report.review_role}")
        lines.append(f"问答轮次：{report.total_rounds}轮")
        lines.append("")
        lines.append("-" * 40)
        lines.append("综合评分")
        lines.append("-" * 40)

        # 评分条形图
        score_bar = "█" * int(report.overall_score) + "░" * (10 - int(report.overall_score))
        lines.append(f"[{score_bar}] {report.overall_score}/10")
        lines.append(f"评级：{report.overall_level.value}")
        lines.append("")
        lines.append(report.overall_comment)
        lines.append("")
        lines.append("-" * 40)
        lines.append("各维度得分")
        lines.append("-" * 40)

        dim_names = {
            "completeness": "完整性",
            "accuracy": "准确性",
            "organization": "条理性",
            "professionalism": "专业性",
        }

        for dim_key, score in report.dimension_averages.items():
            dim_name = dim_names.get(dim_key, dim_key)
            bar = "█" * int(score) + "░" * (10 - int(score))
            lines.append(f"{dim_name}：[{bar}] {score}")

        lines.append("")
        lines.append("-" * 40)
        lines.append("亮点与不足")
        lines.append("-" * 40)

        if report.strengths:
            lines.append("亮点：")
            for i, s in enumerate(report.strengths, 1):
                lines.append(f"  {i}. {s}")
        lines.append("")

        if report.weaknesses:
            lines.append("不足：")
            for i, w in enumerate(report.weaknesses, 1):
                lines.append(f"  {i}. {w}")
        lines.append("")

        if report.improvement_suggestions:
            lines.append("-" * 40)
            lines.append("改进建议")
            lines.append("-" * 40)
            for i, suggestion in enumerate(report.improvement_suggestions, 1):
                priority = "⭐" * suggestion.get("priority", 1)
                lines.append(f"{i}. {suggestion.get('title', '')} {priority}")
                lines.append(f"   {suggestion.get('description', '')}")
                lines.append("   具体措施：")
                for j, action in enumerate(suggestion.get('actions', []), 1):
                    lines.append(f"   {j}) {action}")
                lines.append("")
        else:
            lines.append("-" * 40)
            lines.append("改进建议")
            lines.append("-" * 40)
            lines.append("您的表现非常出色，暂无需强制改进的地方！")
            lines.append("")

        lines.append("=" * 60)
        lines.append("报告结束")
        lines.append("=" * 60)

        return "\n".join(lines)