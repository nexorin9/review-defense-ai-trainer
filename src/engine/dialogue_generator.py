"""
对话生成器

基于场景配置、知识库生成评审问答。
"""

import json
import random
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
from ..config.review_scenario import ReviewScenario, ScenarioType, DifficultyLevel


class DialogueGenerator:
    """
    对话生成器

    根据场景配置从知识库选择问题，生成评审问答对话。
    """

    def __init__(self, scenario: ReviewScenario):
        self.scenario = scenario
        self.knowledge_base: Dict[str, Any] = {}
        self.role_specific_qa: Dict[str, Any] = {}
        self.used_question_ids: set = set()
        self._load_knowledge_base()

    def _load_knowledge_base(self) -> None:
        """加载知识库"""
        # 获取知识库文件路径
        kb_path = self.scenario.get_knowledge_base_path()
        full_path = Path(__file__).parent.parent.parent / kb_path

        if full_path.exists():
            with open(full_path, "r", encoding="utf-8") as f:
                self.knowledge_base = json.load(f)

        # 尝试加载角色特定知识库
        role_path = self.scenario.get_role_file_path()
        role_full_path = Path(__file__).parent.parent.parent / role_path
        if role_full_path.exists():
            with open(role_full_path, "r", encoding="utf-8") as f:
                self.role_specific_qa = json.load(f)

    def get_available_categories(self) -> List[str]:
        """获取可用的问题分类"""
        categories = self.knowledge_base.get("categories", {})
        return list(categories.keys())

    def get_questions_by_category(
        self, category: str, difficulty: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取指定分类的问题列表

        Args:
            category: 分类名称
            difficulty: 难度级别过滤
        """
        categories = self.knowledge_base.get("categories", {})
        category_data = categories.get(category, {})
        questions = category_data.get("questions", [])

        if difficulty:
            questions = [q for q in questions if q.get("difficulty") == difficulty]

        # 过滤掉已使用的问题
        questions = [q for q in questions if q.get("id") not in self.used_question_ids]

        return questions

    def get_all_questions(self, difficulty: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取所有可用问题"""
        all_questions = []
        categories = self.knowledge_base.get("categories", {})

        for category_data in categories.values():
            questions = category_data.get("questions", [])
            if difficulty:
                questions = [q for q in questions if q.get("difficulty") == difficulty]
            questions = [q for q in questions if q.get("id") not in self.used_question_ids]
            all_questions.extend(questions)

        return all_questions

    def select_next_question(
        self, difficulty: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        选择下一个问题

        Args:
            difficulty: 指定难度级别，若不指定则根据配置选择

        Returns:
            问题字典，包含 id, question, difficulty, keywords 等
        """
        if difficulty is None:
            difficulty = self.scenario.difficulty.name_cn

        # 优先从角色特定知识库选择
        role_questions = self._get_role_questions(difficulty)
        if role_questions:
            available = [q for q in role_questions if q.get("id") not in self.used_question_ids]
            if available:
                question = random.choice(available)
                self.used_question_ids.add(question.get("id"))
                return question

        # 从通用知识库选择
        # 先尝试获取匹配难度的问题
        questions = self.get_all_questions(difficulty)

        # 如果没有匹配难度的问题，放宽到所有难度
        if not questions:
            questions = self.get_all_questions()

        if not questions:
            return None

        # 随机选择一个问题
        question = random.choice(questions)
        self.used_question_ids.add(question.get("id"))
        return question

    def _get_role_questions(self, difficulty: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        从角色特定知识库获取问题列表

        Args:
            difficulty: 难度级别过滤

        Returns:
            问题列表
        """
        if not self.role_specific_qa:
            return []

        # 角色知识库可能使用 categories 结构（与通用知识库一致）或 questions 扁平结构
        categories = self.role_specific_qa.get("categories", {})
        if categories:
            # 使用 categories 结构
            all_questions = []
            for category_data in categories.values():
                questions = category_data.get("questions", [])
                if difficulty:
                    questions = [q for q in questions if q.get("difficulty") == difficulty]
                all_questions.extend(questions)
            return all_questions

        # 使用扁平 questions 结构
        questions = self.role_specific_qa.get("questions", [])
        if difficulty:
            questions = [q for q in questions if q.get("difficulty") == difficulty]
        return questions

    def generate_intro_message(self) -> str:
        """生成开场白"""
        intro_templates = {
            ScenarioType.GRADING_REVIEW: [
                "您好，欢迎参加等级医院评审模拟演练。我是今天的评审专家，我们将通过问答形式考察您对本科室工作的熟悉程度。请您如实回答，如有不清楚的可以说明。",
                "您好，请坐。我们现在开始评审访谈，请您介绍一下本科室的基本情况和工作开展情况。",
            ],
            ScenarioType.INSPECTION: [
                "您好，现在开始飞行检查。请您介绍一下本科室危急值管理制度和执行情况。",
                "您好，请带我看一下科室的核心制度执行记录。",
            ],
            ScenarioType.SPOT_CHECK: [
                "您好，现在进行日常抽查。请简要介绍一下本科室的质量管理工作。",
                "您好，请您配合我们了解一下日常工作情况。",
            ],
        }

        templates = intro_templates.get(self.scenario.scenario_type, intro_templates[ScenarioType.GRADING_REVIEW])
        return random.choice(templates)

    def format_question_for_display(self, question: Dict[str, Any]) -> str:
        """
        格式化问题用于显示

        Args:
            question: 问题字典

        Returns:
            格式化后的问题字符串
        """
        q_text = question.get("question", "")
        difficulty = question.get("difficulty", "")

        # 根据难度添加提示
        difficulty_hints = {
            "基础": "（基础知识考察）",
            "应用": "（应用能力考察）",
            "分析": "（综合分析考察）",
        }
        hint = difficulty_hints.get(difficulty, "")

        return f"{q_text}{hint}"

    def get_question_with_context(
        self, question: Dict[str, Any], context: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """
        获取带上下文的问题文本

        Args:
            question: 问题字典
            context: 对话上下文（用于生成连贯的追问）
        """
        base_question = question.get("question", "")

        # 如果有上下文，生成更自然的追问
        if context and len(context) > 0:
            # 简单策略：根据轮次添加递进式问题
            round_num = len(context) // 2  # 近似轮次
            if round_num == 1:
                return f"{base_question}，能举一个具体例子说明吗？"
            elif round_num >= 2:
                return f"{base_question}，在这方面你们还有什么具体措施吗？"

        return base_question

    def generate_followup_based_on_answer(
        self, question: Dict[str, Any], answer: str
    ) -> str:
        """
        根据回答生成追问

        Args:
            question: 原问题
            answer: 被评审者回答

        Returns:
            追问内容
        """
        # 简单策略：根据关键词生成追问
        keywords = question.get("keywords", [])
        answer_lower = answer.lower()

        # 检查是否提到了关键词
        mentioned_keywords = [k for k in keywords if k in answer_lower]

        if not mentioned_keywords:
            # 未提到关键词，追问关键词相关
            if keywords:
                return f"您刚才的回答中没有具体提到 {keywords[0]}，能详细说说这方面的内容吗？"

        # 根据问题类型生成追问
        difficulty = question.get("difficulty", "应用")
        if difficulty == "基础":
            return "能举个具体例子说明是怎么执行的吗？"
        elif difficulty == "应用":
            return "有什么记录可以证明吗？能带我看看吗？"
        else:  # 分析
            return "您认为还有哪些可以改进的地方？如果遇到困难怎么处理？"

    def get_max_rounds(self) -> int:
        """获取最大问答轮次"""
        return self.scenario.max_rounds

    def is_session_complete(self, current_round: int) -> bool:
        """检查会话是否完成"""
        return current_round >= self.scenario.max_rounds

    def reset_used_questions(self) -> None:
        """重置已使用问题记录"""
        self.used_question_ids.clear()