"""
改进建议生成器

基于评估结果生成具体、可操作的改进建议。
"""

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any

from .answer_evaluator import EvaluationResult, DimensionScore
from .evaluation_criteria import ScoreDimension, ScoreLevel


@dataclass
class ImprovementSuggestion:
    """
    改进建议

    针对特定维度的具体改进建议。
    """

    # 建议ID
    suggestion_id: str

    # 关联的评分维度
    dimension: ScoreDimension

    # 优先级（1-5，5最高）
    priority: int

    # 建议标题
    title: str

    # 建议详细描述
    description: str

    # 具体改进措施
    actions: List[str]

    # 改进后的预期效果
    expected_improvement: str

    # 适用场景
    applicable_scenarios: List[str] = field(default_factory=list)

    # 创建时间
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        """导出为字典"""
        return {
            "suggestion_id": self.suggestion_id,
            "dimension": self.dimension.value,
            "priority": self.priority,
            "title": self.title,
            "description": self.description,
            "actions": self.actions,
            "expected_improvement": self.expected_improvement,
            "applicable_scenarios": self.applicable_scenarios,
            "created_at": self.created_at,
        }


class ImprovementGenerator:
    """
    改进建议生成器

    基于评估结果，为医务人员生成有针对性的改进建议。
    """

    # 各维度的通用改进建议模板
    SUGGESTION_TEMPLATES: Dict[ScoreDimension, List[Dict[str, Any]]] = {
        ScoreDimension.COMPLETENESS: [
            {
                "title": "补充遗漏要点",
                "description": "回答中遗漏了一些重要内容，建议对照评审标准自查。",
                "actions": [
                    "仔细阅读评审标准，列出所有必须涵盖的要点",
                    "针对每个要点准备30秒到1分钟的陈述",
                    "练习时录音，回放检查是否涵盖所有要点",
                ],
                "expected_improvement": "回答更全面，无重要遗漏",
                "applicable_scenarios": ["等级评审", "飞检", "抽查"],
            },
            {
                "title": "增加具体案例",
                "description": "回答偏理论，缺乏实际案例支撑。",
                "actions": [
                    "整理本科室近期的典型案例（脱敏处理）",
                    "为每个主要观点准备1-2个具体例子",
                    "案例要包含背景、做法、效果",
                ],
                "expected_improvement": "用案例支撑观点，更有说服力",
                "applicable_scenarios": ["等级评审"],
            },
        ],
        ScoreDimension.ACCURACY: [
            {
                "title": "核实关键数据",
                "description": "回答中涉及的数据或表述需要核实准确性。",
                "actions": [
                    "核对回答中涉及的所有数字、比例、指标",
                    "查阅最新的制度文件或标准规范",
                    "不确定的内容不要强答，可以说明后续核实",
                ],
                "expected_improvement": "回答准确无误，经得起追问",
                "applicable_scenarios": ["等级评审", "飞检"],
            },
            {
                "title": "避免模糊表述",
                "description": "回答中有模糊、不确定的表述。",
                "actions": [
                    '用确定性的语言代替"大概"、"可能"等词',
                    "制度描述要精确到具体的条款和要点",
                    "不确定时如实说明，不要猜测",
                ],
                "expected_improvement": "表述更准确自信",
                "applicable_scenarios": ["等级评审", "飞检", "抽查"],
            },
        ],
        ScoreDimension.ORGANIZATION: [
            {
                "title": "采用结构化表达",
                "description": "建议采用清晰的结构来组织回答。",
                "actions": [
                    '使用"总-分-总"结构：先说结论，再分点说明，最后总结',
                    '分点时用"第一、第二、第三"或"一是、二是、三是"',
                    "每个要点控制在1-2分钟内",
                ],
                "expected_improvement": "条理更清晰，评委容易理解",
                "applicable_scenarios": ["等级评审", "飞检", "抽查"],
            },
            {
                "title": "控制回答节奏",
                "description": "回答节奏过快或过慢，影响表达效果。",
                "actions": [
                    "每个要点后稍作停顿，给评委消化时间",
                    "关键数据或结论适当放慢语速",
                    "提前练习，控制总时长",
                ],
                "expected_improvement": "节奏适中，重点突出",
                "applicable_scenarios": ["等级评审", "飞检"],
            },
        ],
        ScoreDimension.PROFESSIONALISM: [
            {
                "title": "规范术语使用",
                "description": "回答中专业术语使用不够规范。",
                "actions": [
                    "复习本岗位相关的标准术语和定义",
                    "使用评审标准中的规范表述",
                    "避免使用口语化或网络用语",
                ],
                "expected_improvement": "专业性更强，更符合评审要求",
                "applicable_scenarios": ["等级评审", "飞检", "抽查"],
            },
            {
                "title": "提升管理视角",
                "description": "回答偏执行层，缺乏管理视角。",
                "actions": [
                    "从科室管理角度思考问题",
                    "体现PDCA循环、质量持续改进等管理思维",
                    "展示管理举措的系统性",
                ],
                "expected_improvement": "展现管理视野和思路",
                "applicable_scenarios": ["等级评审"],
            },
        ],
    }

    def __init__(self):
        """初始化改进建议生成器"""
        pass

    def generate(
        self,
        evaluation: EvaluationResult,
        scenario_type: Optional[str] = None,
        review_role: Optional[str] = None,
    ) -> List[ImprovementSuggestion]:
        """
        生成改进建议

        Args:
            evaluation: 评估结果
            scenario_type: 场景类型（等级评审/飞检/抽查）
            review_role: 被评审角色（科主任/护士长等）

        Returns:
            List[ImprovementSuggestion]: 改进建议列表
        """
        suggestions = []

        # 根据各维度得分生成建议
        for dim_score in evaluation.dimension_scores:
            if dim_score.score < 7:  # 得分低于7分才生成建议
                dim_suggestions = self._generate_for_dimension(
                    dim_score,
                    scenario_type,
                    review_role,
                )
                suggestions.extend(dim_suggestions)

        # 按优先级排序
        suggestions.sort(key=lambda s: s.priority, reverse=True)

        # 限制建议数量，最多5条
        return suggestions[:5]

    def _generate_for_dimension(
        self,
        dim_score: DimensionScore,
        scenario_type: Optional[str],
        review_role: Optional[str],
    ) -> List[ImprovementSuggestion]:
        """为特定维度生成建议"""
        suggestions = []
        templates = self.SUGGESTION_TEMPLATES.get(dim_score.dimension, [])

        for i, template in enumerate(templates):
            # 检查适用场景
            if scenario_type and template.get("applicable_scenarios"):
                if scenario_type not in template["applicable_scenarios"]:
                    continue

            # 计算优先级（基于得分，得分越低优先级越高）
            priority = self._calculate_priority(dim_score.score, template)

            suggestion = ImprovementSuggestion(
                suggestion_id=f"{dim_score.dimension.value}_{i+1}",
                dimension=dim_score.dimension,
                priority=priority,
                title=template["title"],
                description=template["description"],
                actions=template["actions"].copy(),
                expected_improvement=template["expected_improvement"],
                applicable_scenarios=template.get("applicable_scenarios", []),
            )
            suggestions.append(suggestion)

        return suggestions

    def _calculate_priority(
        self,
        score: float,
        template: Dict[str, Any],
    ) -> int:
        """计算建议优先级"""
        # 基础优先级
        if score < 3:
            base_priority = 5
        elif score < 5:
            base_priority = 4
        elif score < 6:
            base_priority = 3
        else:
            base_priority = 2

        # 根据模板调整
        if "增加案例" in template.get("title", ""):
            base_priority += 1  # 案例类建议更重要

        return min(base_priority, 5)

    def generate_practice_plan(
        self,
        evaluation: EvaluationResult,
        round_count: int = 3,
    ) -> Dict[str, Any]:
        """
        生成练习计划

        Args:
            evaluation: 评估结果
            round_count: 建议练习轮次

        Returns:
            Dict: 包含练习计划的字典
        """
        suggestions = self.generate(evaluation)
        priorities = [s.priority for s in suggestions]
        avg_priority = sum(priorities) / len(priorities) if priorities else 3

        return {
            "suggested_rounds": round_count,
            "focus_areas": [s.dimension.value for s in suggestions[:3]],
            "priority_score": round(avg_priority, 1),
            "estimated_improvement": self._estimate_improvement(evaluation),
            "suggestions": [s.to_dict() for s in suggestions],
        }

    def _estimate_improvement(self, evaluation: EvaluationResult) -> str:
        """预估改进效果"""
        current = evaluation.overall_score
        if current >= 8:
            return "保持当前水平，继续精进"
        elif current >= 6:
            return "通过针对性练习，预计可提升1-2分"
        elif current >= 4:
            return "需要系统复习，预计可提升2-3分"
        else:
            return "建议全面准备，预计可提升3-4分"

    def format_suggestions_as_text(
        self,
        suggestions: List[ImprovementSuggestion],
    ) -> str:
        """
        将建议格式化为易读的文本

        Args:
            suggestions: 改进建议列表

        Returns:
            str: 格式化后的文本
        """
        if not suggestions:
            return "您的回答表现良好，暂无需强制改进的地方。"

        lines = ["【改进建议】\n"]

        for i, suggestion in enumerate(suggestions, 1):
            priority_marker = "⭐" * suggestion.priority
            lines.append(f"{i}. {suggestion.title} {priority_marker}")
            lines.append(f"   {suggestion.description}")
            lines.append("   具体措施：")
            for j, action in enumerate(suggestion.actions, 1):
                lines.append(f"   {j}) {action}")
            lines.append(f"   预期效果：{suggestion.expected_improvement}")
            lines.append("")

        return "\n".join(lines)