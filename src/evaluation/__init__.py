"""
评审回答质量评估模块

核心组件：
- EvaluationCriteria: 评分标准定义（完整性、准确性、条理性、专业性四个维度）
- AnswerEvaluator: 质量评估器（调用LLM评估回答质量，输出1-10分和详细评语）
- ImprovementGenerator: 改进建议生成器（基于评估结果生成具体改进建议）
- ScoreReportGenerator: 综合评分报告生成器（生成结构化评分报告）
"""

from .evaluation_criteria import EvaluationCriteria, ScoreDimension, ScoreLevel
from .answer_evaluator import AnswerEvaluator, EvaluationResult
from .improvement_generator import ImprovementGenerator, ImprovementSuggestion
from .score_report_generator import ScoreReportGenerator, ScoreReport

__all__ = [
    "EvaluationCriteria",
    "ScoreDimension",
    "ScoreLevel",
    "AnswerEvaluator",
    "EvaluationResult",
    "ImprovementGenerator",
    "ImprovementSuggestion",
    "ScoreReportGenerator",
    "ScoreReport",
]