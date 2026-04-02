"""
问题分类器

将评审问题分为事实型、解释型、分析型、方案型，支持智能分类和难度匹配。
"""

from typing import Dict, Any, List, Optional, Set
from enum import Enum
import re


class QuestionType(Enum):
    """问题类型枚举"""
    FACTUAL = ("事实型", "factual")       # 询问制度、定义、流程等客观事实
    EXPLANATORY = ("解释型", "explanatory") # 要求说明原因、解释机制
    ANALYTICAL = ("分析型", "analytical")   # 要求分析原因、提出方案、对比评价
    SOLUTION = ("方案型", "solution")        # 要求提出解决方案、制定计划

    def __init__(self, name_cn: str, code: str):
        self._name_cn = name_cn
        self._code = code

    @property
    def name_cn(self) -> str:
        return self._name_cn

    @property
    def code(self) -> str:
        return self._code

    @classmethod
    def from_string(cls, value: str) -> "QuestionType":
        """从字符串获取问题类型"""
        mapping = {
            "事实型": cls.FACTUAL,
            "factual": cls.FACTUAL,
            "解释型": cls.EXPLANATORY,
            "explanatory": cls.EXPLANATORY,
            "分析型": cls.ANALYTICAL,
            "analytical": cls.ANALYTICAL,
            "方案型": cls.SOLUTION,
            "solution": cls.SOLUTION,
        }
        return mapping.get(value, cls.EXPLANATORY)


class QuestionClassifier:
    """
    问题分类器

    分析问题文本，判断问题类型，并给出相应的追问提示。
    """

    # 问题类型关键词模式
    TYPE_PATTERNS = {
        QuestionType.FACTUAL: [
            r"什么是",
            r"有哪些",
            r"包括哪些",
            r"是[什咋]么",
            r"定义",
            r"名称",
            r"步骤",
            r"流程",
            r"五个时刻",
            r"危急值.*项目",
            r"核心制度.*哪些",
            r"手卫生",
            r"请问.*是",
            r"介绍一下",
        ],
        QuestionType.EXPLANATORY: [
            r"为什么",
            r"原因",
            r"如何",
            r"怎么",
            r"怎样",
            r"机制",
            r"说明",
            r"解释",
            r"执行.*流程",
            r"是如何",
            r"介绍一下",
            r"谈谈",
        ],
        QuestionType.ANALYTICAL: [
            r"分析",
            r"评价",
            r"比较",
            r"区别",
            r"优势",
            r"不足",
            r"问题",
            r"原因分析",
            r"改进",
            r"建议",
            r"应对",
            r"措施",
            r"特色",
            r"亮点",
        ],
        QuestionType.SOLUTION: [
            r"怎么做",
            r"如何解决",
            r"方案",
            r"计划",
            r"处理",
            r"应对措施",
            r"整改",
            r"措施.*哪些",
            r"遇到.*怎么办",
            r"如果.*怎么办",
        ],
    }

    # 难度匹配
    DIFFICULTY_FOR_TYPE = {
        QuestionType.FACTUAL: ["基础"],
        QuestionType.EXPLANATORY: ["基础", "应用"],
        QuestionType.ANALYTICAL: ["应用", "分析"],
        QuestionType.SOLUTION: ["分析"],
    }

    # 问题类型对应的默认难度
    DEFAULT_DIFFICULTY = {
        QuestionType.FACTUAL: "基础",
        QuestionType.EXPLANATORY: "应用",
        QuestionType.ANALYTICAL: "分析",
        QuestionType.SOLUTION: "分析",
    }

    # 不同难度下的问题类型示例
    TYPE_EXAMPLES = {
        QuestionType.FACTUAL: {
            "基础": ["手卫生的五个时刻是什么？", "危急值包括哪些项目？"],
            "应用": ["手术安全核查制度有哪些要点？"],
            "分析": [],
        },
        QuestionType.EXPLANATORY: {
            "基础": ["什么是DRG分组？"],
            "应用": ["科室危急值报告流程是怎样的？请举例说明。"],
            "分析": [],
        },
        QuestionType.ANALYTICAL: {
            "基础": [],
            "应用": ["科室在质量管理方面有哪些不足？"],
            "分析": ["科室在DRG改革中遇到哪些问题？如何改进？"],
        },
        QuestionType.SOLUTION: {
            "基础": [],
            "应用": [],
            "分析": ["如果遇到危急值漏报，应如何处理？"],
        },
    }

    def __init__(self):
        """初始化问题分类器"""
        self._compiled_patterns: Dict[QuestionType, List[re.Pattern]] = {}
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        """预编译正则表达式模式"""
        for qtype, patterns in self.TYPE_PATTERNS.items():
            self._compiled_patterns[qtype] = [
                re.compile(p, re.IGNORECASE) for p in patterns
            ]

    def classify(self, question_text: str) -> QuestionType:
        """
        分类问题类型

        Args:
            question_text: 问题文本

        Returns:
            问题类型
        """
        scores: Dict[QuestionType, int] = {qt: 0 for qt in QuestionType}

        for qtype, patterns in self._compiled_patterns.items():
            for pattern in patterns:
                if pattern.search(question_text):
                    scores[qtype] += 1

        # 返回得分最高的类型
        max_score = max(scores.values())
        if max_score == 0:
            return QuestionType.EXPLANATORY  # 默认类型

        for qtype, score in scores.items():
            if score == max_score:
                return qtype

        return QuestionType.EXPLANATORY

    def classify_with_confidence(
        self, question_text: str
    ) -> Dict[str, Any]:
        """
        带置信度的分类

        Args:
            question_text: 问题文本

        Returns:
            包含类型、置信度和分析结果的字典
        """
        scores: Dict[QuestionType, int] = {qt: 0 for qt in QuestionType}
        matched_patterns: Dict[QuestionType, List[str]] = {qt: [] for qt in QuestionType}

        for qtype, patterns in self._compiled_patterns.items():
            for pattern in patterns:
                match = pattern.search(question_text)
                if match:
                    scores[qtype] += 1
                    matched_patterns[qtype].append(pattern.pattern)

        # 计算置信度
        total_score = sum(scores.values())
        if total_score == 0:
            confidence = 0.0
            primary_type = QuestionType.EXPLANATORY
        else:
            max_score = max(scores.values())
            confidence = max_score / total_score if total_score > 0 else 0.0
            for qtype, score in scores.items():
                if score == max_score:
                    primary_type = qtype
                    break

        return {
            "type": primary_type,
            "type_name": primary_type.name_cn,
            "confidence": confidence,
            "all_scores": {qt.name_cn: s for qt, s in scores.items()},
            "matched_patterns": matched_patterns[primary_type],
        }

    def get_recommended_difficulty(self, question_type: QuestionType) -> str:
        """
        获取问题类型推荐的难度

        Args:
            question_type: 问题类型

        Returns:
            推荐的难度级别
        """
        return self.DEFAULT_DIFFICULTY.get(question_type, "应用")

    def get_follow_up_prompt(
        self, question_type: QuestionType, difficulty: str
    ) -> str:
        """
        获取问题类型对应的追问提示

        Args:
            question_type: 问题类型
            difficulty: 当前难度

        Returns:
            追问提示文本
        """
        prompts = {
            (QuestionType.FACTUAL, "基础"): [
                "能举个具体例子说明吗？",
                "在日常工作中是如何执行的？",
            ],
            (QuestionType.FACTUAL, "应用"): [
                "能详细说明执行流程吗？",
                "有什么记录可以证明？",
            ],
            (QuestionType.EXPLANATORY, "基础"): [
                "能举个例子说明吗？",
                "在科室中是如何实施的？",
            ],
            (QuestionType.EXPLANATORY, "应用"): [
                "能举1-2个具体例子吗？",
                "执行中有什么困难？",
            ],
            (QuestionType.ANALYTICAL, "应用"): [
                "能深入分析一下原因吗？",
                "您认为还有什么可以改进的？",
            ],
            (QuestionType.ANALYTICAL, "分析"): [
                "能详细说说您的分析和见解吗？",
                "和其他科室相比有什么特色？",
            ],
            (QuestionType.SOLUTION, "分析"): [
                "如果遇到困难怎么处理？",
                "有什么具体的实施方案？",
            ],
        }

        default_prompts = {
            QuestionType.FACTUAL: "能详细说明吗？",
            QuestionType.EXPLANATORY: "能具体说说吗？",
            QuestionType.ANALYTICAL: "能深入分析一下吗？",
            QuestionType.SOLUTION: "能说说具体方案吗？",
        }

        key = (question_type, difficulty)
        if key in prompts:
            return prompts[key][0]
        return default_prompts.get(question_type, "能详细说明吗？")

    def get_suitable_difficulties(self, question_type: QuestionType) -> List[str]:
        """
        获取适合该问题类型的难度列表

        Args:
            question_type: 问题类型

        Returns:
            难度级别列表
        """
        return self.DIFFICULTY_FOR_TYPE.get(question_type, ["应用"])

    def generate_modified_question(
        self,
        original_question: str,
        target_difficulty: str,
    ) -> str:
        """
        生成修改后的问题（调整难度）

        Args:
            original_question: 原问题
            target_difficulty: 目标难度

        Returns:
            修改后的问题文本
        """
        current_type = self.classify(original_question)

        # 根据目标难度添加前缀
        difficulty_prefixes = {
            "基础": "",
            "应用": "请举例说明：",
            "分析": "请深入分析：",
        }

        prefix = difficulty_prefixes.get(target_difficulty, "")
        if prefix and not original_question.startswith(prefix):
            return f"{prefix}{original_question}"

        return original_question

    def get_question_type_info(self) -> Dict[str, Any]:
        """
        获取所有问题类型的信息

        Returns:
            问题类型信息字典
        """
        return {
            qt.name_cn: {
                "description": qt.value[0],
                "default_difficulty": self.DEFAULT_DIFFICULTY[qt],
                "suitable_difficulties": self.DIFFICULTY_FOR_TYPE[qt],
                "examples": self.TYPE_EXAMPLES[qt],
            }
            for qt in QuestionType
        }