"""
评分标准定义

定义评审回答质量的四个核心维度：完整性、准确性、条理性，专业性。
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Any


class ScoreDimension(str, Enum):
    """评分维度枚举"""
    COMPLETENESS = "completeness"  # 完整性
    ACCURACY = "accuracy"          # 准确性
    ORGANIZATION = "organization"  # 条理性
    PROFESSIONALISM = "professionalism"  # 专业性


class ScoreLevel(str, Enum):
    """评分等级"""
    EXCELLENT = "excellent"   # 优秀（9-10分）
    GOOD = "good"            # 良好（7-8分）
    FAIR = "fair"            # 一般（5-6分）
    POOR = "poor"            # 较差（3-4分）
    VERY_POOR = "very_poor"  # 很差（1-2分）


@dataclass
class DimensionWeight:
    """维度权重配置"""
    dimension: ScoreDimension
    weight: float  # 权重（0-1之间，所有维度权重和应为1）
    description: str


@dataclass
class ScoringGuide:
    """评分指南：描述每个等级的具体表现"""
    level: ScoreLevel
    min_score: int
    max_score: int
    description: str
    indicators: List[str]  # 具体指标


# 模块级常量
_DIMENSIONS = [
    ScoreDimension.COMPLETENESS,
    ScoreDimension.ACCURACY,
    ScoreDimension.ORGANIZATION,
    ScoreDimension.PROFESSIONALISM,
]

_DEFAULT_WEIGHTS = {
    ScoreDimension.COMPLETENESS: 0.30,
    ScoreDimension.ACCURACY: 0.30,
    ScoreDimension.ORGANIZATION: 0.20,
    ScoreDimension.PROFESSIONALISM: 0.20,
}

_DIMENSION_DESCRIPTIONS = {
    ScoreDimension.COMPLETENESS: "回答是否涵盖问题要求的全部内容要点",
    ScoreDimension.ACCURACY: "回答内容是否准确无误，符合评审标准要求",
    ScoreDimension.ORGANIZATION: "回答是否条理清晰、逻辑分明、层次分明",
    ScoreDimension.PROFESSIONALISM: "回答是否体现专业素养，使用规范术语",
}

_SCORING_GUIDES = {
    ScoreLevel.EXCELLENT: ScoringGuide(
        level=ScoreLevel.EXCELLENT,
        min_score=9,
        max_score=10,
        description="回答非常出色，全面、准确、条理清晰，专业性强",
        indicators=[
            "完整涵盖所有要点，无遗漏",
            "内容准确无误，符合标准",
            "条理非常清晰，逻辑性强",
            "专业术语使用准确恰当",
        ]
    ),
    ScoreLevel.GOOD: ScoringGuide(
        level=ScoreLevel.GOOD,
        min_score=7,
        max_score=8,
        description="回答良好，基本满足要求，有少量改进空间",
        indicators=[
            "涵盖大部分要点，少量遗漏",
            "内容基本准确，有小瑕疵",
            "条理清晰，偶有混乱",
            "专业术语使用基本正确",
        ]
    ),
    ScoreLevel.FAIR: ScoringGuide(
        level=ScoreLevel.FAIR,
        min_score=5,
        max_score=6,
        description="回答一般，基本可用，但有明显改进空间",
        indicators=[
            "只涵盖部分要点，有较多遗漏",
            "内容存在一定错误或模糊",
            "条理性一般，需要梳理",
            "专业术语使用不够准确",
        ]
    ),
    ScoreLevel.POOR: ScoringGuide(
        level=ScoreLevel.POOR,
        min_score=3,
        max_score=4,
        description="回答较差，不能满足评审要求",
        indicators=[
            "严重遗漏重要要点",
            "内容存在明显错误",
            "条理混乱，难以理解",
            "缺乏专业性，表述不规范",
        ]
    ),
    ScoreLevel.VERY_POOR: ScoringGuide(
        level=ScoreLevel.VERY_POOR,
        min_score=1,
        max_score=2,
        description="回答很差，几乎没有参考价值",
        indicators=[
            "几乎未回答问题要点",
            "内容严重错误或完全不相关",
            "毫无条理，无法理解",
            "完全缺乏专业性",
        ]
    ),
}


class EvaluationCriteria:
    """
    评分标准定义

    封装四个核心维度的评分规则和权重配置。
    """

    # 四个核心维度
    DIMENSIONS: List[ScoreDimension] = _DIMENSIONS

    # 默认权重配置
    DEFAULT_WEIGHTS: Dict[ScoreDimension, float] = _DEFAULT_WEIGHTS

    # 各维度描述
    DIMENSION_DESCRIPTIONS: Dict[ScoreDimension, str] = _DIMENSION_DESCRIPTIONS

    # 评分等级指南
    SCORING_GUIDES: Dict[ScoreLevel, ScoringGuide] = _SCORING_GUIDES

    def __init__(
        self,
        weights: Optional[Dict[ScoreDimension, float]] = None,
        custom_guides: Optional[Dict[ScoreLevel, ScoringGuide]] = None,
    ):
        """
        初始化评分标准

        Args:
            weights: 自定义权重（可选）
            custom_guides: 自定义评分指南（可选）
        """
        self.weights = weights or _DEFAULT_WEIGHTS.copy()
        self.scoring_guides = custom_guides or _SCORING_GUIDES.copy()

    def get_weight(self, dimension: ScoreDimension) -> float:
        """获取指定维度的权重"""
        return self.weights.get(dimension, 0.0)

    def get_dimension_description(self, dimension: ScoreDimension) -> str:
        """获取指定维度的描述"""
        return _DIMENSION_DESCRIPTIONS.get(dimension, "")

    def get_level_from_score(self, score: float) -> ScoreLevel:
        """
        根据得分获取评分等级

        Args:
            score: 得分（1-10）
        """
        for level, guide in self.scoring_guides.items():
            if guide.min_score <= score <= guide.max_score:
                return level
        return ScoreLevel.POOR

    def get_level_guide(self, level: ScoreLevel) -> ScoringGuide:
        """获取指定等级的评分指南"""
        return self.scoring_guides.get(level)

    def validate_weights(self) -> bool:
        """验证权重配置是否有效（总和应为1）"""
        total = sum(self.weights.values())
        return 0.99 <= total <= 1.01

    def calculate_weighted_score(
        self,
        dimension_scores: Dict[ScoreDimension, float]
    ) -> float:
        """
        计算加权总分

        Args:
            dimension_scores: 各维度得分

        Returns:
            加权总分（1-10）
        """
        total = 0.0
        for dimension, score in dimension_scores.items():
            weight = self.get_weight(dimension)
            total += score * weight
        return round(total, 1)

    def get_all_indicators(self) -> List[str]:
        """获取所有评分等级的指标列表（用于LLM评估提示）"""
        indicators = []
        for level, guide in self.scoring_guides.items():
            indicators.append(f"\n【{level.value}】({guide.min_score}-{guide.max_score}分)")
            for indicator in guide.indicators:
                indicators.append(f"  - {indicator}")
        return indicators

    def to_dict(self) -> Dict[str, Any]:
        """导出为字典"""
        return {
            "dimensions": [d.value for d in _DIMENSIONS],
            "weights": {d.value: w for d, w in self.weights.items()},
            "dimension_descriptions": {d.value: desc for d, desc in _DIMENSION_DESCRIPTIONS.items()},
            "scoring_guides": {
                level.value: {
                    "min_score": guide.min_score,
                    "max_score": guide.max_score,
                    "description": guide.description,
                    "indicators": guide.indicators,
                }
                for level, guide in self.scoring_guides.items()
            },
        }