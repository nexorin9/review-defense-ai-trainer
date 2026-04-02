"""
对话管理器

负责管理多轮对话历史、上下文窗口维护、消息持久化。
"""

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional


@dataclass
class DialogueMessage:
    """对话消息"""
    role: str  # "reviewer" | "candidate" | "system"
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    message_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp,
            "message_id": self.message_id,
            "metadata": self.metadata or {},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DialogueMessage":
        return cls(
            role=data["role"],
            content=data["content"],
            timestamp=data.get("timestamp", datetime.now().isoformat()),
            message_id=data.get("message_id", str(uuid.uuid4())[:8]),
            metadata=data.get("metadata"),
        )


class ConversationManager:
    """
    对话管理器

    管理多轮对话历史，支持上下文窗口裁剪、消息持久化、角色定制。
    """

    def __init__(
        self,
        session_id: Optional[str] = None,
        max_history: int = 20,
        max_context_messages: int = 10,
        review_role: Optional[str] = None,
    ):
        self.session_id = session_id or str(uuid.uuid4())[:8]
        self.messages: List[DialogueMessage] = []
        self.max_history = max_history
        self.max_context_messages = max_context_messages
        self.created_at = datetime.now().isoformat()
        self.round_count = 0
        self.current_question_id: Optional[str] = None
        self.current_difficulty: Optional[str] = None
        self.review_role: Optional[str] = review_role  # 当前评审角色

    def add_message(
        self,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> DialogueMessage:
        """添加一条消息"""
        msg = DialogueMessage(role=role, content=content, metadata=metadata)
        self.messages.append(msg)
        self._trim_history()
        return msg

    def add_reviewers_question(
        self, content: str, question_id: Optional[str] = None, difficulty: Optional[str] = None
    ) -> DialogueMessage:
        """添加评审专家提问"""
        metadata = {"question_id": question_id, "difficulty": difficulty}
        self.current_question_id = question_id
        self.current_difficulty = difficulty
        return self.add_message(role="reviewer", content=content, metadata=metadata)

    def add_candidates_answer(self, content: str) -> DialogueMessage:
        """添加候选人回答"""
        metadata = {
            "question_id": self.current_question_id,
            "difficulty": self.current_difficulty,
            "round": self.round_count,
        }
        return self.add_message(role="candidate", content=content, metadata=metadata)

    def add_system_message(self, content: str) -> DialogueMessage:
        """添加系统消息"""
        return self.add_message(role="system", content=content)

    def increment_round(self) -> None:
        """增加问答轮次计数"""
        self.round_count += 1

    def get_recent_messages(self, count: int = 10) -> List[DialogueMessage]:
        """获取最近N条消息"""
        return self.messages[-count:] if self.messages else []

    def get_context_for_llm(self) -> List[Dict[str, str]]:
        """
        获取用于LLM的上下文格式消息列表

        只返回最近max_context_messages条消息，避免超出token限制。
        """
        recent = self.get_recent_messages(self.max_context_messages)
        return [{"role": m.role, "content": m.content} for m in recent]

    def get_full_history(self) -> List[Dict[str, Any]]:
        """获取完整对话历史（用于存储）"""
        return [m.to_dict() for m in self.messages]

    def get_dialogue_for_evaluation(self) -> List[Dict[str, Any]]:
        """
        获取用于评估的对话历史

        包含完整信息，便于评估器分析。
        """
        return [m.to_dict() for m in self.messages]

    def _trim_history(self) -> None:
        """裁剪过长的历史记录"""
        if len(self.messages) > self.max_history:
            self.messages = self.messages[-self.max_history:]

    def to_dict(self) -> Dict[str, Any]:
        """导出为字典（用于JSON序列化）"""
        return {
            "session_id": self.session_id,
            "messages": self.get_full_history(),
            "round_count": self.round_count,
            "created_at": self.created_at,
            "current_question_id": self.current_question_id,
            "current_difficulty": self.current_difficulty,
            "review_role": self.review_role,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConversationManager":
        """从字典恢复（用于反序列化）"""
        manager = cls(session_id=data.get("session_id"))
        manager.messages = [
            DialogueMessage.from_dict(m) for m in data.get("messages", [])
        ]
        manager.round_count = data.get("round_count", 0)
        manager.created_at = data.get("created_at", datetime.now().isoformat())
        manager.current_question_id = data.get("current_question_id")
        manager.current_difficulty = data.get("current_difficulty")
        manager.review_role = data.get("review_role")
        return manager

    def load_from_json(self, json_str: str) -> None:
        """从JSON字符串加载"""
        data = json.loads(json_str)
        loaded = self.from_dict(data)
        self.session_id = loaded.session_id
        self.messages = loaded.messages
        self.round_count = loaded.round_count
        self.created_at = loaded.created_at
        self.current_question_id = loaded.current_question_id
        self.current_difficulty = loaded.current_difficulty
        self.review_role = loaded.review_role

    def export_to_json(self) -> str:
        """导出为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def clear(self) -> None:
        """清空对话历史"""
        self.messages.clear()
        self.round_count = 0
        self.current_question_id = None
        self.current_difficulty = None
        self.review_role = None

    def is_empty(self) -> bool:
        """检查是否为空对话"""
        return len(self.messages) == 0

    def get_round_summary(self) -> Dict[str, Any]:
        """获取当前轮次摘要"""
        reviewer_msgs = [m for m in self.messages if m.role == "reviewer"]
        candidate_msgs = [m for m in self.messages if m.role == "candidate"]

        return {
            "session_id": self.session_id,
            "total_rounds": self.round_count,
            "total_messages": len(self.messages),
            "reviewer_messages": len(reviewer_msgs),
            "candidate_messages": len(candidate_msgs),
            "created_at": self.created_at,
        }