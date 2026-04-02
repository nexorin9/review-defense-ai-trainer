"""
评审场景配置类

定义评审场景的类型、被评审角色、难度级别等核心配置。
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


class ScenarioType(Enum):
    """评审场景类型"""
    GRADING_REVIEW = "等级评审"      # 医院等级评审
    INSPECTION = "飞检"              # 飞行检查
    SPOT_CHECK = "抽查"              # 日常抽查

    @classmethod
    def from_string(cls, value: str) -> "ScenarioType":
        """从字符串转换为枚举值（支持模糊匹配）"""
        value = value.strip().lower()
        mapping = {
            "等级评审": cls.GRADING_REVIEW,
            "等级评审": cls.GRADING_REVIEW,
            "grading": cls.GRADING_REVIEW,
            "grading_review": cls.GRADING_REVIEW,
            "飞检": cls.INSPECTION,
            "飞行检查": cls.INSPECTION,
            "inspection": cls.INSPECTION,
            "抽查": cls.SPOT_CHECK,
            "spot_check": cls.SPOT_CHECK,
        }
        result = mapping.get(value)
        if result is None:
            raise ValueError(f"不支持的场景类型: {value}，支持的类型: 等级评审、飞检、抽查")
        return result

    def get_knowledge_base_file(self) -> str:
        """获取对应的知识库文件"""
        mapping = {
            self.GRADING_REVIEW: "data/grading_review_qa.json",
            self.INSPECTION: "data/inspection_qa.json",
            self.SPOT_CHECK: "data/inspection_qa.json",  # 抽查使用飞检知识库
        }
        return mapping[self]

    def get_description(self) -> str:
        """获取场景描述"""
        descriptions = {
            self.GRADING_REVIEW: "医院等级评审全面模拟，包括知情人访谈和文档检查",
            self.INSPECTION: "飞行检查现场模拟，考察核心制度执行情况",
            self.SPOT_CHECK: "日常监督检查模拟",
        }
        return descriptions[self]


class ReviewRole(Enum):
    """被评审角色类型"""
    DEPARTMENT_DIRECTOR = "科主任"           # 临床科室主任
    NURSE_MANAGER = "护士长"                 # 护理管理者
    MEDICAL_AFFAIRS_DIRECTOR = "医务科主任"  # 医务管理部门
    LAB_DIRECTOR = "检验科主任"              # 医技科室主任
    PHARMACY_DIRECTOR = "药剂科主任"          # 药事管理
    INFECTION_DIRECTOR = "院感科主任"        # 感染管理

    @classmethod
    def from_string(cls, value: str) -> "ReviewRole":
        """从字符串转换为枚举值（支持模糊匹配）"""
        value = value.strip()
        mapping = {
            "科主任": cls.DEPARTMENT_DIRECTOR,
            "department_director": cls.DEPARTMENT_DIRECTOR,
            "护士长": cls.NURSE_MANAGER,
            "nurse_manager": cls.NURSE_MANAGER,
            "医务科主任": cls.MEDICAL_AFFAIRS_DIRECTOR,
            "medical_affairs_director": cls.MEDICAL_AFFAIRS_DIRECTOR,
            "检验科主任": cls.LAB_DIRECTOR,
            "lab_director": cls.LAB_DIRECTOR,
            "药剂科主任": cls.PHARMACY_DIRECTOR,
            "pharmacy_director": cls.PHARMACY_DIRECTOR,
            "院感科主任": cls.INFECTION_DIRECTOR,
            "infection_director": cls.INFECTION_DIRECTOR,
        }
        result = mapping.get(value)
        if result is None:
            raise ValueError(f"不支持的角色类型: {value}，支持的角色: 科主任、护士长、医务科主任、检验科主任、药剂科主任、院感科主任")
        return result

    def get_role_file(self) -> str:
        """获取对应的角色定义文件"""
        mapping = {
            self.DEPARTMENT_DIRECTOR: "src/roles/department_director.json",
            self.NURSE_MANAGER: "src/roles/nurse_manager.json",
            self.MEDICAL_AFFAIRS_DIRECTOR: "src/roles/medical_affairs_director.json",
            self.LAB_DIRECTOR: "src/roles/lab_director.json",
            self.PHARMACY_DIRECTOR: "src/roles/pharmacy_director.json",
            self.INFECTION_DIRECTOR: "src/roles/infection_director.json",
        }
        return mapping[self]

    def get_description(self) -> str:
        """获取角色描述"""
        descriptions = {
            self.DEPARTMENT_DIRECTOR: "临床科室主任，负责科室医疗质量管理和学科建设",
            self.NURSE_MANAGER: "护理管理者，负责护理质量管理和护理人员培训",
            self.MEDICAL_AFFAIRS_DIRECTOR: "医务科主任，负责全院医疗质量管理和医政工作",
            self.LAB_DIRECTOR: "检验科主任，负责检验质量管理和实验室认可工作",
            self.PHARMACY_DIRECTOR: "药剂科主任，负责药事管理和合理用药工作",
            self.INFECTION_DIRECTOR: "院感科主任，负责医院感染防控工作",
        }
        return descriptions[self]


class DifficultyLevel(Enum):
    """难度级别"""
    BASIC = ("基础", "basic", 1)
    APPLIED = ("应用", "applied", 2)
    ANALYSIS = ("分析", "analysis", 3)

    def __init__(self, name_cn: str, code: str, level: int):
        self.name_cn = name_cn
        self.code = code
        self.level = level

    @classmethod
    def from_string(cls, value: str) -> "DifficultyLevel":
        """从字符串转换为枚举值（支持模糊匹配）"""
        value = value.strip().lower()
        mapping = {
            "基础": cls.BASIC,
            "basic": cls.BASIC,
            "了解": cls.BASIC,
            "应用": cls.APPLIED,
            "applied": cls.APPLIED,
            "理解": cls.APPLIED,
            "分析": cls.ANALYSIS,
            "analysis": cls.ANALYSIS,
        }
        result = mapping.get(value)
        if result is None:
            raise ValueError(f"不支持的难度级别: {value}，支持的级别: 基础、应用、分析")
        return result

    @classmethod
    def from_level(cls, level: int) -> "DifficultyLevel":
        """从等级数字转换为枚举值"""
        mapping = {1: cls.BASIC, 2: cls.APPLIED, 3: cls.ANALYSIS}
        result = mapping.get(level)
        if result is None:
            raise ValueError(f"不支持的难度等级数字: {level}，支持的等级: 1、2、3")
        return result

    def get_score_range(self) -> tuple:
        """获取评分范围（与难度级别对应）"""
        ranges = {
            self.BASIC: (1, 4),
            self.APPLIED: (4, 7),
            self.ANALYSIS: (7, 10),
        }
        return ranges[self]

    def get_description(self) -> str:
        """获取难度描述"""
        descriptions = {
            self.BASIC: "基础（了解级）：考察对基本概念、制度名称、流程步骤的了解程度",
            self.APPLIED: "应用（理解级）：考察对制度的理解程度和应用能力",
            self.ANALYSIS: "分析（分析级）：考察对制度的深度理解和综合分析能力",
        }
        return descriptions[self]


@dataclass
class ReviewScenario:
    """评审场景配置"""

    scenario_type: ScenarioType = ScenarioType.GRADING_REVIEW
    review_role: ReviewRole = ReviewRole.DEPARTMENT_DIRECTOR
    difficulty: DifficultyLevel = DifficultyLevel.APPLIED

    # 扩展配置
    max_rounds: int = 5                    # 最大问答轮次
    time_limit_per_question: int = 120    # 每题时间限制（秒）
    enable_follow_up: bool = True         # 是否启用追问
    enable_time_pressure: bool = False    # 是否启用时间压力
    custom_prompt: Optional[str] = None   # 自定义提示词

    # 元数据
    session_id: Optional[str] = None       # 会话ID
    created_at: Optional[str] = None       # 创建时间

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "scenario_type": self.scenario_type.value,
            "review_role": self.review_role.value,
            "difficulty": self.difficulty.value,
            "max_rounds": self.max_rounds,
            "time_limit_per_question": self.time_limit_per_question,
            "enable_follow_up": self.enable_follow_up,
            "enable_time_pressure": self.enable_time_pressure,
            "custom_prompt": self.custom_prompt,
            "session_id": self.session_id,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReviewScenario":
        """从字典创建"""
        return cls(
            scenario_type=ScenarioType.from_string(data.get("scenario_type", "等级评审")),
            review_role=ReviewRole.from_string(data.get("review_role", "科主任")),
            difficulty=DifficultyLevel.from_string(data.get("difficulty", "应用")),
            max_rounds=data.get("max_rounds", 5),
            time_limit_per_question=data.get("time_limit_per_question", 120),
            enable_follow_up=data.get("enable_follow_up", True),
            enable_time_pressure=data.get("enable_time_pressure", False),
            custom_prompt=data.get("custom_prompt"),
            session_id=data.get("session_id"),
            created_at=data.get("created_at"),
        )

    def get_knowledge_base_path(self) -> str:
        """获取知识库文件路径"""
        return self.scenario_type.get_knowledge_base_file()

    def get_role_file_path(self) -> str:
        """获取角色定义文件路径"""
        return self.review_role.get_role_file()

    def get_summary(self) -> str:
        """获取场景摘要"""
        return (
            f"{self.scenario_type.value} - {self.review_role.value} - "
            f"{self.difficulty.name_cn}难度"
        )