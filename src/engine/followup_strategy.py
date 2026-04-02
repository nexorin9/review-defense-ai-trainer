"""
追问策略器

根据上一轮回答质量决定追问方向，支持动态难度调整。
"""

import random
from typing import Dict, Any, Optional, List, Tuple
from enum import Enum


class FollowUpDecision(Enum):
    """追问决策"""
    FOLLOW_UP = "follow_up"  # 追问
    CHANGE_QUESTION = "change_question"  # 换问题
    END_TOPIC = "end_topic"  # 结束该话题
    PRAISE_AND_MOVE_ON = "praise_and_move_on"  # 表扬后换话题


class AnswerQuality(Enum):
    """回答质量等级"""
    EXCELLENT = "excellent"  # 优秀：全面、准确、有深度
    GOOD = "good"  # 良好：基本准确，但不够深入
    ACCEPTABLE = "acceptable"  # 可接受：有明显遗漏
    POOR = "poor"  # 较差：回答错误或严重遗漏
    IRRELEVANT = "irrelevant"  # 不相关：答非所问


class FollowUpStrategy:
    """
    追问策略器

    分析被评审者回答质量，决定是否追问、追问方向。
    """

    # 质量评估关键词
    QUALITY_KEYWORDS = {
        AnswerQuality.EXCELLENT: ["完整", "全面", "具体", "详细", "有数据", "有例子", "有分析"],
        AnswerQuality.GOOD: ["正确", "准确", "基本", "大致", "还好"],
        AnswerQuality.ACCEPTABLE: ["部分", "有点", "不足", "不够", "可能", "一般"],
        AnswerQuality.POOR: ["错误", "不对", "没有", "不清楚", "不知道", "遗漏"],
        AnswerQuality.IRRELEVANT: ["跑题", "答非所问", "说别的", "转移话题"],
    }

    # 追问方向
    FOLLOW_UP_DIRECTIONS = [
        "具体例子",
        "执行细节",
        "证明材料",
        "改进建议",
        "对比分析",
        "原因分析",
        "困难和挑战",
        "数据支撑",
    ]

    # 转移话题提示词
    TRANSITION_PHRASES = [
        "好的，我们来看下一个问题。",
        "明白了，换一个话题。",
        "了解，下面请问您另一个问题。",
    ]

    # 表扬用语
    PRAISE_PHRASES = [
        "您回答得很好！",
        "这个回答很到位！",
        "您对这方面工作很熟悉！",
        "回答得很专业！",
    ]

    def __init__(self, base_follow_up_probability: float = 0.7):
        """
        初始化追问策略器

        Args:
            base_follow_up_probability: 基础追问概率（0.0-1.0）
        """
        self.base_follow_up_probability = base_follow_up_probability
        self.current_difficulty = "应用"
        self.consecutive_good_answers = 0  # 连续正确回答次数

    def evaluate_answer_quality(
        self, answer: str, question: Dict[str, Any]
    ) -> Tuple[AnswerQuality, str]:
        """
        评估回答质量

        Args:
            answer: 被评审者回答
            question: 对应问题

        Returns:
            (质量等级, 评估理由)
        """
        answer_lower = answer.lower()
        keywords = question.get("keywords", [])
        difficulty = question.get("difficulty", "应用")

        # 检查关键词覆盖率
        mentioned_keywords = [k for k in keywords if k in answer_lower]
        keyword_coverage = len(mentioned_keywords) / len(keywords) if keywords else 0

        # 检查回答长度
        min_length = {"基础": 10, "应用": 30, "分析": 50}
        answer_length = len(answer)

        # 多维度评估
        score = 0
        reasons = []

        # 关键词覆盖评分
        if keyword_coverage >= 0.8:
            score += 3
            reasons.append("关键词覆盖完整")
        elif keyword_coverage >= 0.5:
            score += 2
            reasons.append("关键词覆盖一般")
        elif keyword_coverage > 0:
            score += 1
            reasons.append("关键词覆盖不足")
        else:
            reasons.append("未提到关键信息")

        # 回答长度评分
        min_len = min_length.get(difficulty, 30)
        if answer_length >= min_len * 2:
            score += 2
            reasons.append("回答详细")
        elif answer_length >= min_len:
            score += 1
            reasons.append("回答长度适中")
        else:
            reasons.append("回答过于简短")

        # 检查是否答非所问
        if "不知道" in answer or "不清楚" in answer:
            score = max(0, score - 2)
            reasons.append("表示不清楚")

        # 根据得分判断质量
        if score >= 5:
            return AnswerQuality.EXCELLENT, "；".join(reasons)
        elif score >= 3:
            return AnswerQuality.GOOD, "；".join(reasons)
        elif score >= 2:
            return AnswerQuality.ACCEPTABLE, "；".join(reasons)
        elif score >= 1:
            return AnswerQuality.POOR, "；".join(reasons)
        else:
            return AnswerQuality.IRRELEVANT, "；".join(reasons)

    def decide_follow_up(
        self,
        quality: AnswerQuality,
        current_round: int,
        max_rounds: int,
    ) -> FollowUpDecision:
        """
        决定是否追问

        Args:
            quality: 回答质量
            current_round: 当前轮次
            max_rounds: 最大轮次

        Returns:
            追问决策
        """
        # 计算追问概率
        probability = self._calculate_follow_up_probability(quality, current_round, max_rounds)

        # 最后一轮不做追问
        if current_round >= max_rounds - 1:
            return FollowUpDecision.PRAISE_AND_MOVE_ON

        # 根据质量决定
        if quality == AnswerQuality.EXCELLENT:
            if random.random() < 0.3:  # 30%概率追问深度问题
                return FollowUpDecision.FOLLOW_UP
            else:
                return FollowUpDecision.PRAISE_AND_MOVE_ON
        elif quality == AnswerQuality.GOOD:
            if random.random() < probability:
                return FollowUpDecision.FOLLOW_UP
            else:
                return FollowUpDecision.PRAISE_AND_MOVE_ON
        elif quality == AnswerQuality.ACCEPTABLE:
            if random.random() < probability * 1.2:  # 提高追问概率
                return FollowUpDecision.FOLLOW_UP
            else:
                return FollowUpDecision.END_TOPIC
        else:  # POOR or IRRELEVANT
            if random.random() < 0.8:  # 80%概率追问
                return FollowUpDecision.FOLLOW_UP
            else:
                return FollowUpDecision.END_TOPIC

    def _calculate_follow_up_probability(
        self, quality: AnswerQuality, current_round: int, max_rounds: int
    ) -> float:
        """计算追问概率"""
        # 基础概率
        prob = self.base_follow_up_probability

        # 根据质量调整
        quality_adjustments = {
            AnswerQuality.EXCELLENT: -0.3,
            AnswerQuality.GOOD: 0.0,
            AnswerQuality.ACCEPTABLE: 0.1,
            AnswerQuality.POOR: 0.2,
            AnswerQuality.IRRELEVANT: 0.3,
        }
        prob += quality_adjustments.get(quality, 0)

        # 根据轮次调整（后面轮次降低追问概率）
        if current_round >= max_rounds // 2:
            prob -= 0.1

        # 确保在0-1范围内
        return max(0.0, min(1.0, prob))

    def generate_follow_up_direction(
        self,
        quality: AnswerQuality,
        question: Dict[str, Any],
        answer: str,
    ) -> str:
        """
        生成追问方向

        Args:
            quality: 回答质量
            question: 原问题
            answer: 被评审者回答

        Returns:
            追问方向描述
        """
        keywords = question.get("keywords", [])
        mentioned = [k for k in keywords if k in answer.lower()]
        missing = [k for k in keywords if k not in answer.lower()]
        difficulty = question.get("difficulty", "应用")

        if quality == AnswerQuality.EXCELLENT:
            # 优秀回答，追问更深层次
            deep_questions = [
                "能再深入分析一下原因吗？",
                "您认为还有什么可以改进的地方？",
                "和其他科室相比有什么特色？",
            ]
            return random.choice(deep_questions)

        elif quality == AnswerQuality.GOOD:
            # 良好回答，追问细节或举例
            if missing:
                mentioned_item = mentioned[0] if mentioned else '相关内容'
                return f"您提到了{mentioned_item}，能详细说说{missing[0]}方面的内容吗？"
            else:
                return "能举个具体例子说明吗？"

        elif quality == AnswerQuality.ACCEPTABLE:
            # 一般回答，追问遗漏点
            if missing:
                return f"您对{keywords[0]}方面介绍得不多，能详细说说吗？"
            else:
                return "能具体说说是怎么执行的吗？有什么困难？"

        elif quality == AnswerQuality.POOR:
            # 较差回答，温和追问
            return "您对这个问题的回答有些模糊，能重新说明一下吗？"

        else:  # IRRELEVANT
            return "您说的内容似乎和这个问题不太相关，能重新回答一下吗？"

    def get_follow_up_question(
        self,
        original_question: str,
        question: Dict[str, Any],
        answer: str,
        quality: AnswerQuality,
    ) -> str:
        """
        生成追问问题

        Args:
            original_question: 原问题（用于上下文）
            question: 问题字典
            answer: 被评审者回答
            quality: 回答质量

        Returns:
            追问问题文本
        """
        direction = self.generate_follow_up_direction(quality, question, answer)

        # 根据质量构建不同的追问
        if quality == AnswerQuality.EXCELLENT:
            return f"好的，您回答得很好！{direction}"
        elif quality == AnswerQuality.GOOD:
            return f"了解了。{direction}"
        elif quality == AnswerQuality.ACCEPTABLE:
            return f"好的，{direction}"
        else:
            return f"请注意，{direction}"

    def get_praise_phrase(self) -> str:
        """获取表扬用语"""
        return random.choice(self.PRAISE_PHRASES)

    def get_transition_phrase(self) -> str:
        """获取转换话题用语"""
        return random.choice(self.TRANSITION_PHRASES)

    def update_difficulty_recommendation(
        self, recent_qualities: List[AnswerQuality]
    ) -> Optional[str]:
        """
        根据最近回答质量更新难度建议

        Args:
            recent_qualities: 最近几轮的回答质量列表

        Returns:
            建议的新难度级别，若无需调整则返回None
        """
        if len(recent_qualities) < 3:
            return None

        # 计算最近3轮的平均质量
        quality_scores = {
            AnswerQuality.EXCELLENT: 3,
            AnswerQuality.GOOD: 2,
            AnswerQuality.ACCEPTABLE: 1,
            AnswerQuality.POOR: 0,
            AnswerQuality.IRRELEVANT: -1,
        }
        avg_score = sum(quality_scores.get(q, 0) for q in recent_qualities[-3:]) / 3

        # 连续优秀建议提高难度
        if all(q == AnswerQuality.EXCELLENT for q in recent_qualities[-3:]):
            if self.current_difficulty == "基础":
                return "应用"
            elif self.current_difficulty == "应用":
                return "分析"

        # 连续较差建议降低难度
        if all(q in [AnswerQuality.POOR, AnswerQuality.IRRELEVANT] for q in recent_qualities[-3:]):
            if self.current_difficulty == "分析":
                return "应用"
            elif self.current_difficulty == "应用":
                return "基础"

        return None

    def set_current_difficulty(self, difficulty: str) -> None:
        """设置当前难度"""
        self.current_difficulty = difficulty

    def get_evaluation_summary(
        self, quality: AnswerQuality, question: Dict[str, Any]
    ) -> str:
        """
        获取评估摘要

        Args:
            quality: 回答质量
            question: 对应问题

        Returns:
            评估摘要文本
        """
        quality_descriptions = {
            AnswerQuality.EXCELLENT: "回答非常出色，全面准确，例子具体，有深度分析",
            AnswerQuality.GOOD: "回答基本正确，能说明执行情况，但可以更具体深入",
            AnswerQuality.ACCEPTABLE: "回答有遗漏，需要补充更多细节",
            AnswerQuality.POOR: "回答有明显错误或严重遗漏，需要重新学习",
            AnswerQuality.IRRELEVANT: "回答与问题不相关，需要重新理解问题",
        }
        return quality_descriptions.get(quality, "无法评估")