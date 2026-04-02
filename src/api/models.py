"""
API 数据模型

定义请求和响应的数据结构。
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid


@dataclass
class DialogueRequest:
    """对话请求"""
    session_id: str
    answer: str
    round_number: int


@dataclass
class DialogueResponse:
    """对话响应"""
    session_id: str
    question: str
    question_id: Optional[str] = None
    difficulty: Optional[str] = None
    round_number: int = 0
    is_final: bool = False
    evaluation: Optional[Dict[str, Any]] = None


@dataclass
class EvaluateRequest:
    """评估请求"""
    session_id: str
    generate_report: bool = True


@dataclass
class ScenarioConfig:
    """场景配置"""
    scenario_type: str = "等级评审"
    review_role: str = "科主任"
    difficulty: str = "应用"
    max_rounds: int = 5
    enable_follow_up: bool = True
    enable_time_pressure: bool = False


@dataclass
class SessionState:
    """会话状态"""
    session_id: str
    scenario: ScenarioConfig
    conversation_manager: Any = None
    current_round: int = 0
    is_completed: bool = False
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_activity: str = field(default_factory=lambda: datetime.now().isoformat())
    # 难度自适应相关
    difficulty_adapter: Any = None
    question_classifier: Any = None
    followup_depth_controller: Any = None
    difficulty_change_log: list = field(default_factory=list)


@dataclass
class ApiResponse:
    """通用API响应"""
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        result = {"success": self.success}
        if self.data is not None:
            result["data"] = self.data
        if self.error:
            result["error"] = self.error
        if self.message:
            result["message"] = self.message
        return result


def create_error_response(error: str, message: Optional[str] = None) -> Dict[str, Any]:
    """创建错误响应"""
    return ApiResponse(success=False, error=error, message=message).to_dict()


def create_success_response(data: Any, message: Optional[str] = None) -> Dict[str, Any]:
    """创建成功响应"""
    return ApiResponse(success=True, data=data, message=message).to_dict()
