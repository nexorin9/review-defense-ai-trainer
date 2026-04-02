"""
评审对话引擎模块

核心组件：
- ConversationManager: 管理多轮对话历史和上下文窗口
- ReviewerPromptTemplate: 评审专家角色Prompt模板
- DialogueGenerator: 基于场景配置生成评审问答
- FollowUpStrategy: 追问策略器
- DifficultyAdapter: 难度自适应器
- QuestionClassifier: 问题分类器
- FollowUpDepthController: 追问深度控制器
"""

from .conversation_manager import ConversationManager
from .reviewer_prompt_template import ReviewerPromptTemplate
from .dialogue_generator import DialogueGenerator
from .followup_strategy import FollowUpStrategy
from .difficulty_adapter import DifficultyAdapter, DifficultyLevel as AdapterDifficultyLevel
from .question_classifier import QuestionClassifier, QuestionType as ClassifierQuestionType
from .followup_depth_controller import FollowUpDepthController, FollowUpDepth

__all__ = [
    "ConversationManager",
    "ReviewerPromptTemplate",
    "DialogueGenerator",
    "FollowUpStrategy",
    "DifficultyAdapter",
    "QuestionClassifier",
    "FollowUpDepthController",
]