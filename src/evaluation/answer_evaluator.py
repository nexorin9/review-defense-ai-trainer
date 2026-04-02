"""
回答质量评估器

调用LLM评估医务人员的回答质量，输出1-10分和详细评语。
"""

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any

from .evaluation_criteria import (
    EvaluationCriteria,
    ScoreDimension,
    ScoreLevel,
)


@dataclass
class DimensionScore:
    """单维度评分结果"""
    dimension: ScoreDimension
    score: float  # 1-10分
    level: ScoreLevel
    comment: str  # 评语
    evidence: Optional[str] = None  # 评分依据


@dataclass
class EvaluationResult:
    """
    评估结果

    包含各维度评分、综合评分和总体评语。
    """

    # 各维度评分
    dimension_scores: List[DimensionScore]

    # 综合评分（1-10分）
    overall_score: float

    # 综合评分等级
    overall_level: ScoreLevel

    # 总体评语
    overall_comment: str

    # 亮点总结
    strengths: List[str] = field(default_factory=list)

    # 不足总结
    weaknesses: List[str] = field(default_factory=list)

    # 评估时间
    evaluated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    # 评估元数据
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """导出为字典"""
        return {
            "dimension_scores": [
                {
                    "dimension": ds.dimension.value,
                    "score": ds.score,
                    "level": ds.level.value,
                    "comment": ds.comment,
                    "evidence": ds.evidence,
                }
                for ds in self.dimension_scores
            ],
            "overall_score": self.overall_score,
            "overall_level": self.overall_level.value,
            "overall_comment": self.overall_comment,
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
            "evaluated_at": self.evaluated_at,
            "metadata": self.metadata or {},
        }

    def get_score_by_dimension(self, dimension: ScoreDimension) -> Optional[float]:
        """获取指定维度的得分"""
        for ds in self.dimension_scores:
            if ds.dimension == dimension:
                return ds.score
        return None

    def get_summary(self) -> str:
        """获取简洁的评估摘要"""
        return f"综合评分: {self.overall_score}/10 ({self.overall_level.value})"


class AnswerEvaluator:
    """
    回答质量评估器

    基于评审标准对医务人员的回答进行多维度评估。
    """

    # 评估提示词模板
    EVALUATION_PROMPT_TEMPLATE = """你是一位严谨的医院评审专家。请对以下评审问答中的候选人回答进行专业评估。

【评审问题】
{question}

【候选人回答】
{answer}

【评估维度说明】
1. 完整性(completeness)：回答是否涵盖问题要求的全部内容要点
2. 准确性(accuracy)：回答内容是否准确无误，符合评审标准要求
3. 条理性(organization)：回答是否条理清晰、逻辑分明、层次分明
4. 专业性(professionalism)：回答是否体现专业素养，使用规范术语

【评分等级标准】
- 优秀(9-10分)：全面准确，条理清晰，专业性强
- 良好(7-8分)：基本满足要求，有少量改进空间
- 一般(5-6分)：基本可用，但有明显改进空间
- 较差(3-4分)：不能满足评审要求
- 很差(1-2分)：几乎没有参考价值

【输出格式要求】
请以JSON格式输出评估结果：
{{
    "completeness": {{
        "score": <1-10分数值>,
        "comment": "<该维度评语>",
        "evidence": "<评分依据>"
    }},
    "accuracy": {{
        "score": <1-10分数值>,
        "comment": "<该维度评语>",
        "evidence": "<评分依据>"
    }},
    "organization": {{
        "score": <1-10分数值>,
        "comment": "<该维度评语>",
        "evidence": "<评分依据>"
    }},
    "professionalism": {{
        "score": <1-10分数值>,
        "comment": "<该维度评语>",
        "evidence": "<评分依据>"
    }},
    "overall_score": <综合评分，1-10，为各维度加权平均>,
    "overall_comment": "<总体评语>",
    "strengths": ["<亮点1>", "<亮点2>"],
    "weaknesses": ["<不足1>", "<不足2>"]
}}

请直接输出JSON，不要有其他内容。"""

    def __init__(
        self,
        criteria: Optional[EvaluationCriteria] = None,
        llm_client: Optional[Any] = None,
    ):
        """
        初始化评估器

        Args:
            criteria: 评分标准（可选，默认使用标准配置）
            llm_client: LLM客户端（可选，如果不提供则使用模拟评估）
        """
        self.criteria = criteria or EvaluationCriteria()
        self.llm_client = llm_client

    def evaluate(
        self,
        question: str,
        answer: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> EvaluationResult:
        """
        评估回答质量

        Args:
            question: 评审问题
            answer: 候选人回答
            context: 额外上下文信息（如难度级别、场景类型等）

        Returns:
            EvaluationResult: 评估结果
        """
        if self.llm_client:
            return self._evaluate_with_llm(question, answer, context)
        else:
            return self._evaluate_with_rules(question, answer, context)

    def _evaluate_with_llm(
        self,
        question: str,
        answer: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> EvaluationResult:
        """使用LLM进行评估"""
        prompt = self._build_prompt(question, answer, context)

        try:
            response = self.llm_client.invoke(prompt)
            return self._parse_llm_response(response, context)
        except Exception as e:
            # 如果LLM调用失败，降级到规则评估
            return self._evaluate_with_rules(question, answer, context, str(e))

    def _build_prompt(
        self,
        question: str,
        answer: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """构建评估提示词"""
        prompt = self.EVALUATION_PROMPT_TEMPLATE.format(
            question=question,
            answer=answer,
        )
        if context:
            context_str = "\n".join([f"- {k}: {v}" for k, v in context.items()])
            prompt += f"\n\n【额外上下文】\n{context_str}"
        return prompt

    def _parse_llm_response(
        self,
        response: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> EvaluationResult:
        """解析LLM响应"""
        try:
            # 提取JSON
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = json.loads(response)

            return self._build_result_from_dict(data, context)
        except json.JSONDecodeError:
            # JSON解析失败，使用规则评估
            return self._evaluate_with_rules(
                "", "", context, f"JSON解析失败: {response[:100]}"
            )

    def _build_result_from_dict(
        self,
        data: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> EvaluationResult:
        """从字典数据构建评估结果"""
        dimension_scores = []

        for dim_str in ["completeness", "accuracy", "organization", "professionalism"]:
            if dim_str in data:
                dim_data = data[dim_str]
                try:
                    dimension = ScoreDimension(dim_str)
                    score = float(dim_data.get("score", 5))
                    score = max(1.0, min(10.0, score))  # 限制在1-10
                    level = self.criteria.get_level_from_score(score)

                    dimension_scores.append(DimensionScore(
                        dimension=dimension,
                        score=score,
                        level=level,
                        comment=dim_data.get("comment", ""),
                        evidence=dim_data.get("evidence"),
                    ))
                except ValueError:
                    continue

        # 计算综合评分
        overall_score = data.get("overall_score", 5.0)
        overall_score = max(1.0, min(10.0, overall_score))
        overall_level = self.criteria.get_level_from_score(overall_score)

        return EvaluationResult(
            dimension_scores=dimension_scores,
            overall_score=overall_score,
            overall_level=overall_level,
            overall_comment=data.get("overall_comment", ""),
            strengths=data.get("strengths", []),
            weaknesses=data.get("weaknesses", []),
            metadata=context,
        )

    def _evaluate_with_rules(
        self,
        question: str,
        answer: str,
        context: Optional[Dict[str, Any]] = None,
        error_msg: Optional[str] = None,
    ) -> EvaluationResult:
        """
        使用规则进行基础评估（无LLM时的降级方案）

        这是一个简化的规则评估器，用于在没有LLM时提供基础评分。
        """
        # 基础分析
        answer_length = len(answer)
        has_keywords = self._check_keywords(answer)
        has_structure = self._check_structure(answer)

        # 各维度评分
        completeness_score = self._score_completeness(answer_length, has_keywords)
        accuracy_score = self._score_accuracy(has_keywords)
        organization_score = self._score_organization(has_structure, answer_length)
        professionalism_score = self._score_professionalism(has_keywords)

        dimension_scores = [
            DimensionScore(
                dimension=ScoreDimension.COMPLETENESS,
                score=completeness_score,
                level=self.criteria.get_level_from_score(completeness_score),
                comment=self._get_completeness_comment(completeness_score),
                evidence=f"回答长度{answer_length}字",
            ),
            DimensionScore(
                dimension=ScoreDimension.ACCURACY,
                score=accuracy_score,
                level=self.criteria.get_level_from_score(accuracy_score),
                comment=self._get_accuracy_comment(accuracy_score),
                evidence=f"关键词覆盖率{has_keywords:.0%}",
            ),
            DimensionScore(
                dimension=ScoreDimension.ORGANIZATION,
                score=organization_score,
                level=self.criteria.get_level_from_score(organization_score),
                comment=self._get_organization_comment(organization_score),
                evidence=f"结构得分{has_structure:.0%}",
            ),
            DimensionScore(
                dimension=ScoreDimension.PROFESSIONALISM,
                score=professionalism_score,
                level=self.criteria.get_level_from_score(professionalism_score),
                comment=self._get_professionalism_comment(professionalism_score),
                evidence=f"专业术语覆盖{has_keywords:.0%}",
            ),
        ]

        # 计算综合评分
        dimension_dict = {ds.dimension: ds.score for ds in dimension_scores}
        overall_score = self.criteria.calculate_weighted_score(dimension_dict)
        overall_level = self.criteria.get_level_from_score(overall_score)

        # 生成评语
        overall_comment = self._generate_comment(
            dimension_scores, overall_score, error_msg
        )

        # 提取亮点和不足
        strengths = self._extract_strengths(dimension_scores)
        weaknesses = self._extract_weaknesses(dimension_scores)

        return EvaluationResult(
            dimension_scores=dimension_scores,
            overall_score=overall_score,
            overall_level=overall_level,
            overall_comment=overall_comment,
            strengths=strengths,
            weaknesses=weaknesses,
            metadata={"fallback": True, "error": error_msg, **(context or {})},
        )

    def _check_keywords(self, answer: str) -> float:
        """检查回答中关键词的覆盖率"""
        medical_keywords = [
            "制度", "流程", "管理", "规范", "标准", "质量", "安全",
            "记录", "培训", "考核", "监测", "评估", "改进",
            "危急值", "院感", "输血", "药品", "护理", "医嘱",
        ]
        answer_lower = answer.lower()
        found = sum(1 for kw in medical_keywords if kw in answer_lower)
        return found / len(medical_keywords)

    def _check_structure(self, answer: str) -> float:
        """检查回答结构化程度"""
        structure_markers = [
            "第一", "第二", "第三", "首先", "其次", "最后",
            "1.", "2.", "3.", "①", "②", "③",
            "一是", "二是", "三是",
            "包括", "包括以下", "主要有",
        ]
        answer_lower = answer.lower()
        found = sum(1 for marker in structure_markers if marker in answer_lower)
        return min(found / 3, 1.0)  # 最多3分

    def _score_completeness(self, length: int, keywords: float) -> float:
        """评分：完整性"""
        # 长度得分
        if length < 20:
            length_score = 2.0
        elif length < 50:
            length_score = 4.0
        elif length < 100:
            length_score = 6.0
        elif length < 200:
            length_score = 8.0
        else:
            length_score = 10.0

        return length_score * 0.6 + keywords * 10 * 0.4

    def _score_accuracy(self, keywords: float) -> float:
        """评分：准确性"""
        return keywords * 10

    def _score_organization(self, structure: float, length: int) -> float:
        """评分：条理性"""
        length_factor = min(length / 100, 1.0)
        return structure * 10 * 0.7 + length_factor * 10 * 0.3

    def _score_professionalism(self, keywords: float) -> float:
        """评分：专业性"""
        return keywords * 10

    def _get_completeness_comment(self, score: float) -> str:
        """获取完整性评语"""
        if score >= 9:
            return "回答非常完整，全面涵盖了问题的各个要点"
        elif score >= 7:
            return "回答较为完整，包含大部分要点"
        elif score >= 5:
            return "回答基本完整，但有少量要点遗漏"
        elif score >= 3:
            return "回答不够完整，遗漏了较多重要内容"
        else:
            return "回答严重不完整，几乎未涵盖问题要点"

    def _get_accuracy_comment(self, score: float) -> str:
        """获取准确性评语"""
        if score >= 9:
            return "回答内容准确无误，完全符合评审标准"
        elif score >= 7:
            return "回答基本准确，有小部分内容需要核实"
        elif score >= 5:
            return "回答准确性一般，部分内容存在偏差"
        elif score >= 3:
            return "回答存在较多错误信息"
        else:
            return "回答内容严重失实"

    def _get_organization_comment(self, score: float) -> str:
        """获取条理性评语"""
        if score >= 9:
            return "回答条理非常清晰，逻辑分明，层次清楚"
        elif score >= 7:
            return "回答条理清晰，逻辑性较好"
        elif score >= 5:
            return "回答有一定条理，但逻辑层次可以更清晰"
        elif score >= 3:
            return "回答条理较混乱，需要重新组织"
        else:
            return "回答毫无条理，难以理解"

    def _get_professionalism_comment(self, score: float) -> str:
        """获取专业性评语"""
        if score >= 9:
            return "专业术语使用非常准确恰当，体现很强的专业素养"
        elif score >= 7:
            return "专业术语使用正确，有较好的专业素养"
        elif score >= 5:
            return "专业术语使用基本正确，可以更规范"
        elif score >= 3:
            return "缺乏专业术语使用，表达不够规范"
        else:
            return "完全缺乏专业性，表述混乱"

    def _generate_comment(
        self,
        dimension_scores: List[DimensionScore],
        overall_score: float,
        error_msg: Optional[str] = None,
    ) -> str:
        """生成总体评语"""
        comment_parts = []

        if error_msg:
            comment_parts.append(f"【注】基于规则评估（LLM不可用）：{error_msg}")

        if overall_score >= 9:
            comment_parts.append("本次回答非常出色，展现了扎实的专业知识和良好的表达能力。")
        elif overall_score >= 7:
            comment_parts.append("本次回答良好，基本满足评审要求，继续保持。")
        elif overall_score >= 5:
            comment_parts.append("本次回答一般，需要针对薄弱环节加强准备。")
        else:
            comment_parts.append("本次回答未能达到评审要求，建议重新准备相关内容。")

        return " ".join(comment_parts)

    def _extract_strengths(self, dimension_scores: List[DimensionScore]) -> List[str]:
        """提取亮点"""
        strengths = []
        for ds in dimension_scores:
            if ds.score >= 8:
                strength_map = {
                    ScoreDimension.COMPLETENESS: "回答完整性好",
                    ScoreDimension.ACCURACY: "回答准确无误",
                    ScoreDimension.ORGANIZATION: "回答条理清晰",
                    ScoreDimension.PROFESSIONALISM: "专业素养优秀",
                }
                strengths.append(strength_map.get(ds.dimension, ""))
        return [s for s in strengths if s]

    def _extract_weaknesses(self, dimension_scores: List[DimensionScore]) -> List[str]:
        """提取不足"""
        weaknesses = []
        for ds in dimension_scores:
            if ds.score < 6:
                weakness_map = {
                    ScoreDimension.COMPLETENESS: "完整性有待提高",
                    ScoreDimension.ACCURACY: "准确性需要加强",
                    ScoreDimension.ORGANIZATION: "条理性需要改善",
                    ScoreDimension.PROFESSIONALISM: "专业性需要提升",
                }
                weaknesses.append(weakness_map.get(ds.dimension, ""))
        return [w for w in weaknesses if w]