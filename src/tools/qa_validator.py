"""
问答质量校验器

校验抽取的问答对质量，确保符合评审标准要求。
"""

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple


class ValidationLevel(Enum):
    """校验等级"""
    PASS = "pass"
    WARNING = "warning"
    ERROR = "error"


@dataclass
class ValidationIssue:
    """校验问题"""
    field: str
    level: ValidationLevel
    message: str
    suggestion: Optional[str] = None


@dataclass
class QAValidationResult:
    """问答校验结果"""
    question: str
    answer: str
    is_valid: bool
    score: float  # 0-10 质量分
    issues: List[ValidationIssue] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """导出为字典"""
        return {
            "question": self.question,
            "answer": self.answer,
            "is_valid": self.is_valid,
            "score": self.score,
            "issues": [
                {
                    "field": issue.field,
                    "level": issue.level.value,
                    "message": issue.message,
                    "suggestion": issue.suggestion,
                }
                for issue in self.issues
            ],
            "suggestions": self.suggestions,
        }


class QAValidator:
    """
    问答质量校验器

    对问答对进行多维度质量校验，包括：
    - 问题质量（长度、完整性、是否适合口试）
    - 回答质量（长度、准确性、结构化程度）
    - 关键词覆盖
    - 格式规范
    """

    # 问题长度范围
    MIN_QUESTION_LENGTH = 10
    MAX_QUESTION_LENGTH = 200

    # 回答长度范围
    MIN_ANSWER_LENGTH = 20
    MAX_ANSWER_LENGTH = 2000

    # 有效类别
    VALID_CATEGORIES = [
        "科室管理", "医疗质量", "患者安全", "护理管理",
        "药事管理", "设备设施", "教学科研", "其他",
    ]

    # 有效难度级别
    VALID_DIFFICULTIES = ["基础", "应用", "分析"]

    # 评审标准关键词
    REVIEW_KEYWORDS = [
        "制度", "流程", "规范", "标准", "管理", "质量",
        "安全", "记录", "培训", "考核", "监测", "评估",
        "危急值", "院感", "输血", "药品", "护理", "医嘱",
    ]

    def __init__(
        self,
        llm_client: Optional[Any] = None,
        strict_mode: bool = False,
    ):
        """
        初始化校验器

        Args:
            llm_client: LLM客户端（可选，用于深度语义校验）
            strict_mode: 严格模式（问题更严格）
        """
        self.llm_client = llm_client
        self.strict_mode = strict_mode

    def validate(self, qa_dict: Dict[str, Any]) -> QAValidationResult:
        """
        校验单个问答对

        Args:
            qa_dict: 包含 question, answer, category, difficulty, keywords 的字典

        Returns:
            QAValidationResult: 校验结果
        """
        question = qa_dict.get("question", "")
        answer = qa_dict.get("answer", "")
        category = qa_dict.get("category", "")
        difficulty = qa_dict.get("difficulty", "")
        keywords = qa_dict.get("keywords", [])

        issues = []
        suggestions = []

        # 1. 问题校验
        question_issues = self._validate_question(question)
        issues.extend(question_issues)

        # 2. 回答校验
        answer_issues = self._validate_answer(answer)
        issues.extend(answer_issues)

        # 3. 类别校验
        category_issues = self._validate_category(category)
        issues.extend(category_issues)

        # 4. 难度校验
        difficulty_issues = self._validate_difficulty(difficulty)
        issues.extend(difficulty_issues)

        # 5. 关键词校验
        keyword_issues = self._validate_keywords(keywords, question, answer)
        issues.extend(keyword_issues)

        # 6. 语义相关性校验（如果有LLM）
        if self.llm_client:
            semantic_issues = self._validate_semantic_relevance(question, answer)
            issues.extend(semantic_issues)

        # 计算质量分
        score = self._calculate_score(issues)

        # 生成改进建议
        suggestions = self._generate_suggestions(issues)

        # 判断是否通过
        error_count = sum(1 for i in issues if i.level == ValidationLevel.ERROR)
        is_valid = error_count == 0

        return QAValidationResult(
            question=question,
            answer=answer,
            is_valid=is_valid,
            score=score,
            issues=issues,
            suggestions=suggestions,
        )

    def validate_batch(
        self,
        qa_list: List[Dict[str, Any]],
    ) -> List[QAValidationResult]:
        """
        批量校验问答对

        Args:
            qa_list: 问答对列表

        Returns:
            校验结果列表
        """
        return [self.validate(qa) for qa in qa_list]

    def get_validation_report(
        self,
        results: List[QAValidationResult],
    ) -> Dict[str, Any]:
        """
        生成校验报告

        Args:
            results: 校验结果列表

        Returns:
            报告字典
        """
        total = len(results)
        passed = sum(1 for r in results if r.is_valid)
        failed = total - passed

        avg_score = sum(r.score for r in results) / total if total > 0 else 0

        # 按问题类型统计
        issue_stats = {}
        for result in results:
            for issue in result.issues:
                issue_type = issue.field
                issue_stats[issue_type] = issue_stats.get(issue_type, 0) + 1

        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": passed / total if total > 0 else 0,
            "average_score": avg_score,
            "issue_statistics": issue_stats,
            "timestamp": datetime.now().isoformat(),
        }

    def _validate_question(self, question: str) -> List[ValidationIssue]:
        """校验问题质量"""
        issues = []

        # 长度校验
        if len(question) < self.MIN_QUESTION_LENGTH:
            issues.append(ValidationIssue(
                field="question_length",
                level=ValidationLevel.ERROR,
                message=f"问题过短（{len(question)}字），至少需要{self.MIN_QUESTION_LENGTH}字",
                suggestion="请扩展问题，使其更具体明确",
            ))
        elif len(question) > self.MAX_QUESTION_LENGTH:
            issues.append(ValidationIssue(
                field="question_length",
                level=ValidationLevel.WARNING,
                message=f"问题过长（{len(question)}字），建议不超过{self.MAX_QUESTION_LENGTH}字",
                suggestion="请精简问题，使其更简洁",
            ))

        # 完整性校验
        if not question.strip().endswith(("？", "?", "。")):
            issues.append(ValidationIssue(
                field="question_format",
                level=ValidationLevel.WARNING,
                message="问题未以问号结尾",
                suggestion="请在问题末尾添加问号",
            ))

        # 问题类型校验（应该适合口试）
        oral_question_patterns = ["如何", "是什么", "请介绍", "有哪些", "怎样", "为什么"]
        if not any(pattern in question for pattern in oral_question_patterns):
            issues.append(ValidationIssue(
                field="question_type",
                level=ValidationLevel.WARNING,
                message="问题可能不适合口试形式",
                suggestion="建议使用"请介绍"、"如何"、"有哪些"等口试友好表达",
            ))

        return issues

    def _validate_answer(self, answer: str) -> List[ValidationIssue]:
        """校验回答质量"""
        issues = []

        # 长度校验
        if len(answer) < self.MIN_ANSWER_LENGTH:
            issues.append(ValidationIssue(
                field="answer_length",
                level=ValidationLevel.ERROR,
                message=f"回答过短（{len(answer)}字），至少需要{self.MIN_ANSWER_LENGTH}字",
                suggestion="请详细说明，使回答更完整",
            ))
        elif len(answer) > self.MAX_ANSWER_LENGTH:
            issues.append(ValidationIssue(
                field="answer_length",
                level=ValidationLevel.WARNING,
                message=f"回答过长（{len(answer)}字），建议不超过{self.MAX_ANSWER_LENGTH}字",
                suggestion="请精简内容，突出重点",
            ))

        # 结构化程度校验
        structure_markers = [
            "1", "2", "3", "4", "5",
            "第一", "第二", "第三", "第四", "第五",
            "首先", "其次", "最后", "总之",
            "包括", "主要有", "具体如下",
        ]
        has_structure = any(marker in answer for marker in structure_markers)

        if not has_structure:
            issues.append(ValidationIssue(
                field="answer_structure",
                level=ValidationLevel.WARNING,
                message="回答缺乏结构化表达",
                suggestion="建议使用编号或"首先/其次/最后"等连接词组织内容",
            ))

        # 专业性校验
        keyword_count = sum(1 for kw in self.REVIEW_KEYWORDS if kw in answer)
        if keyword_count < 2:
            issues.append(ValidationIssue(
                field="answer_professionalism",
                level=ValidationLevel.WARNING,
                message="回答可能缺乏足够的专业术语",
                suggestion="建议融入更多医疗评审相关术语",
            ))

        return issues

    def _validate_category(self, category: str) -> List[ValidationIssue]:
        """校验类别"""
        issues = []

        if not category:
            issues.append(ValidationIssue(
                field="category",
                level=ValidationLevel.ERROR,
                message="缺少类别标注",
                suggestion="请指定问题类别，如"科室管理"、"医疗质量"等",
            ))
        elif category not in self.VALID_CATEGORIES:
            issues.append(ValidationIssue(
                field="category",
                level=ValidationLevel.WARNING,
                message=f"类别'{category}'不在标准类别列表中",
                suggestion=f"建议使用标准类别：{', '.join(self.VALID_CATEGORIES)}",
            ))

        return issues

    def _validate_difficulty(self, difficulty: str) -> List[ValidationIssue]:
        """校验难度级别"""
        issues = []

        if not difficulty:
            issues.append(ValidationIssue(
                field="difficulty",
                level=ValidationLevel.ERROR,
                message="缺少难度级别标注",
                suggestion="请指定难度级别：基础、应用或分析",
            ))
        elif difficulty not in self.VALID_DIFFICULTIES:
            issues.append(ValidationIssue(
                field="difficulty",
                level=ValidationLevel.WARNING,
                message=f"难度级别'{difficulty}'不在标准级别中",
                suggestion=f"建议使用标准级别：{', '.join(self.VALID_DIFFICULTIES)}",
            ))

        return issues

    def _validate_keywords(
        self,
        keywords: List[str],
        question: str,
        answer: str,
    ) -> List[ValidationIssue]:
        """校验关键词"""
        issues = []

        if not keywords:
            issues.append(ValidationIssue(
                field="keywords",
                level=ValidationLevel.WARNING,
                message="缺少关键词标注",
                suggestion="建议添加3-5个关键词，便于检索和分类",
            ))
        elif len(keywords) < 2:
            issues.append(ValidationIssue(
                field="keywords",
                level=ValidationLevel.WARNING,
                message=f"关键词过少（{len(keywords)}个），建议至少3个",
                suggestion="请添加更多关键词以提高检索准确性",
            ))
        elif len(keywords) > 10:
            issues.append(ValidationIssue(
                field="keywords",
                level=ValidationLevel.WARNING,
                message=f"关键词过多（{len(keywords)}个），建议不超过10个",
                suggestion="请保留最核心的关键词",
            ))

        # 检查关键词是否在问答中出现
        for kw in keywords:
            if kw not in question and kw not in answer:
                issues.append(ValidationIssue(
                    field="keywords",
                    level=ValidationLevel.WARNING,
                    message=f"关键词'{kw}'未在问答中出现",
                    suggestion="关键词应与问答内容相关",
                ))

        return issues

    def _validate_semantic_relevance(
        self,
        question: str,
        answer: str,
    ) -> List[ValidationIssue]:
        """语义相关性校验（需要LLM）"""
        issues = []

        if not self.llm_client:
            return issues

        # 这里可以实现基于LLM的深度语义校验
        # 简化实现：检查回答是否答非所问
        try:
            prompt = f"""请判断以下问答是否语义相关。

问题：{question}
回答：{answer}

请以JSON格式输出：
{{
    "is_relevant": true或false,
    "reason": "判断理由",
    "score": 0-10的相关度评分
}}

直接输出JSON。"""

            response = self.llm_client.invoke(prompt)
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                if not data.get("is_relevant", True):
                    issues.append(ValidationIssue(
                        field="semantic_relevance",
                        level=ValidationLevel.WARNING,
                        message="问答可能不匹配",
                        suggestion=data.get("reason", ""),
                    ))

        except Exception:
            # LLM调用失败，跳过语义校验
            pass

        return issues

    def _calculate_score(self, issues: List[ValidationIssue]) -> float:
        """根据问题计算质量分"""
        score = 10.0

        for issue in issues:
            if issue.level == ValidationLevel.ERROR:
                score -= 2.0
            elif issue.level == ValidationLevel.WARNING:
                score -= 0.5

        return max(0.0, min(10.0, score))

    def _generate_suggestions(self, issues: List[ValidationIssue]) -> List[str]:
        """根据问题生成改进建议"""
        suggestions = []

        for issue in issues:
            if issue.suggestion:
                suggestions.append(issue.suggestion)

        # 去重
        seen = set()
        unique = []
        for s in suggestions:
            if s not in seen:
                seen.add(s)
                unique.append(s)

        return unique