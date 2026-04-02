"""
评审场景配置验证器

验证评审场景配置的合法性。
"""

from dataclasses import dataclass
from typing import List, Optional
from .review_scenario import ReviewScenario, ScenarioType, ReviewRole, DifficultyLevel


@dataclass
class ValidationError:
    """验证错误"""
    field: str           # 错误字段
    message: str         # 错误信息
    error_code: str      # 错误代码


@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    errors: List[ValidationError]

    @classmethod
    def success(cls) -> "ValidationResult":
        """创建成功的验证结果"""
        return cls(is_valid=True, errors=[])

    @classmethod
    def failure(cls, errors: List[ValidationError]) -> "ValidationResult":
        """创建失败的验证结果"""
        return cls(is_valid=False, errors=errors)

    def add_error(self, field: str, message: str, error_code: str = "UNKNOWN"):
        """添加错误"""
        self.errors.append(ValidationError(field=field, message=message, error_code=error_code))
        self.is_valid = False

    def get_error_messages(self) -> List[str]:
        """获取错误消息列表"""
        return [f"[{e.error_code}] {e.field}: {e.message}" for e in self.errors]


class ScenarioValidator:
    """评审场景配置验证器"""

    # 支持的场景类型
    SUPPORTED_SCENARIO_TYPES = [e.value for e in ScenarioType]

    # 支持的角色类型
    SUPPORTED_ROLES = [e.value for e in ReviewRole]

    # 支持的难度级别
    SUPPORTED_DIFFICULTIES = [e.name_cn for e in DifficultyLevel]

    # 最大轮次范围
    MAX_ROUNDS_RANGE = (1, 20)

    # 时间限制范围（秒）
    TIME_LIMIT_RANGE = (30, 600)

    @classmethod
    def validate(cls, scenario: ReviewScenario) -> ValidationResult:
        """
        验证评审场景配置的合法性

        Args:
            scenario: 评审场景配置

        Returns:
            ValidationResult: 验证结果
        """
        result = ValidationResult.success()

        # 验证场景类型
        cls._validate_scenario_type(scenario, result)

        # 验证角色类型
        cls._validate_role(scenario, result)

        # 验证难度级别
        cls._validate_difficulty(scenario, result)

        # 验证最大轮次
        cls._validate_max_rounds(scenario, result)

        # 验证时间限制
        cls._validate_time_limit(scenario, result)

        return result

    @classmethod
    def _validate_scenario_type(cls, scenario: ReviewScenario, result: ValidationResult):
        """验证场景类型"""
        if scenario.scenario_type is None:
            result.add_error(
                "scenario_type",
                "场景类型不能为空",
                "SCENARIO_TYPE_REQUIRED"
            )
        elif not isinstance(scenario.scenario_type, ScenarioType):
            result.add_error(
                "scenario_type",
                f"场景类型格式错误，支持的类型: {', '.join(cls.SUPPORTED_SCENARIO_TYPES)}",
                "SCENARIO_TYPE_INVALID"
            )

    @classmethod
    def _validate_role(cls, scenario: ReviewScenario, result: ValidationResult):
        """验证角色类型"""
        if scenario.review_role is None:
            result.add_error(
                "review_role",
                "被评审角色不能为空",
                "ROLE_REQUIRED"
            )
        elif not isinstance(scenario.review_role, ReviewRole):
            result.add_error(
                "review_role",
                f"角色类型格式错误，支持的角色: {', '.join(cls.SUPPORTED_ROLES)}",
                "ROLE_INVALID"
            )

    @classmethod
    def _validate_difficulty(cls, scenario: ReviewScenario, result: ValidationResult):
        """验证难度级别"""
        if scenario.difficulty is None:
            result.add_error(
                "difficulty",
                "难度级别不能为空",
                "DIFFICULTY_REQUIRED"
            )
        elif not isinstance(scenario.difficulty, DifficultyLevel):
            result.add_error(
                "difficulty",
                f"难度级别格式错误，支持的级别: {', '.join(cls.SUPPORTED_DIFFICULTIES)}",
                "DIFFICULTY_INVALID"
            )

    @classmethod
    def _validate_max_rounds(cls, scenario: ReviewScenario, result: ValidationResult):
        """验证最大轮次"""
        if scenario.max_rounds is None:
            result.add_error(
                "max_rounds",
                "最大问答轮次不能为空",
                "MAX_ROUNDS_REQUIRED"
            )
        elif not isinstance(scenario.max_rounds, int):
            result.add_error(
                "max_rounds",
                "最大问答轮次必须为整数",
                "MAX_ROUNDS_TYPE_ERROR"
            )
        elif scenario.max_rounds < cls.MAX_ROUNDS_RANGE[0] or scenario.max_rounds > cls.MAX_ROUNDS_RANGE[1]:
            result.add_error(
                "max_rounds",
                f"最大问答轮次必须在 {cls.MAX_ROUNDS_RANGE[0]} 到 {cls.MAX_ROUNDS_RANGE[1]} 之间",
                "MAX_ROUNDS_OUT_OF_RANGE"
            )

    @classmethod
    def _validate_time_limit(cls, scenario: ReviewScenario, result: ValidationResult):
        """验证时间限制"""
        if scenario.time_limit_per_question is None:
            result.add_error(
                "time_limit_per_question",
                "每题时间限制不能为空",
                "TIME_LIMIT_REQUIRED"
            )
        elif not isinstance(scenario.time_limit_per_question, int):
            result.add_error(
                "time_limit_per_question",
                "每题时间限制必须为整数（秒）",
                "TIME_LIMIT_TYPE_ERROR"
            )
        elif (scenario.time_limit_per_question < cls.TIME_LIMIT_RANGE[0] or
              scenario.time_limit_per_question > cls.TIME_LIMIT_RANGE[1]):
            result.add_error(
                "time_limit_per_question",
                f"每题时间限制必须在 {cls.TIME_LIMIT_RANGE[0]} 到 {cls.TIME_LIMIT_RANGE[1]} 秒之间",
                "TIME_LIMIT_OUT_OF_RANGE"
            )

    @classmethod
    def get_supported_options(cls) -> dict:
        """获取所有支持的配置选项"""
        return {
            "scenario_types": cls.SUPPORTED_SCENARIO_TYPES,
            "roles": cls.SUPPORTED_ROLES,
            "difficulties": cls.SUPPORTED_DIFFICULTIES,
            "max_rounds_range": cls.MAX_ROUNDS_RANGE,
            "time_limit_range": cls.TIME_LIMIT_RANGE,
        }