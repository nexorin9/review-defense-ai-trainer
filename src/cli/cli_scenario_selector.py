"""
CLI场景选择器模块

提供交互式场景配置向导。
"""

from typing import Optional, Tuple
from ..config.review_scenario import (
    ReviewScenario,
    ScenarioType,
    ReviewRole,
    DifficultyLevel,
)
from ..config.validators import ScenarioValidator


class CLIScenarioSelector:
    """交互式场景选择器"""

    SCENARIO_PROMPT = """
【步骤 1/4】选择评审场景类型

  1. 等级评审（知情人访谈）
  2. 飞行检查（现场检查）
  3. 日常抽查

请选择 (1-3): """

    ROLE_PROMPT = """
【步骤 2/4】选择被评审角色

  1. 科主任
  2. 护士长
  3. 医务科主任
  4. 检验科主任
  5. 药剂科主任
  6. 院感科主任

请选择 (1-6): """

    DIFFICULTY_PROMPT = """
【步骤 3/4】选择难度级别

  1. 基础（了解）  - 考察基本概念和制度知晓
  2. 应用（理解）  - 考察实际应用和分析能力
  3. 分析（综合）  - 考察深度理解和综合应用

请选择 (1-3): """

    ROUNDS_PROMPT = """
【步骤 4/4】设置问答轮次

  请输入问答轮次 (1-20，默认 5): """

    FOLLOWUP_PROMPT = """
【额外选项】是否启用追问功能？

  1. 启用追问（推荐）  - 评审专家会根据回答继续追问
  2. 禁用追问        - 仅回答指定问题

请选择 (1-2，默认 1): """

    SCENARIO_MAP = {
        "1": ScenarioType.GRADING_REVIEW,
        "2": ScenarioType.INSPECTION,
        "3": ScenarioType.SPOT_CHECK,
    }

    ROLE_MAP = {
        "1": ReviewRole.DEPARTMENT_DIRECTOR,
        "2": ReviewRole.NURSE_MANAGER,
        "3": ReviewRole.MEDICAL_AFFAIRS_DIRECTOR,
        "4": ReviewRole.LAB_DIRECTOR,
        "5": ReviewRole.PHARMACY_DIRECTOR,
        "6": ReviewRole.INFECTION_DIRECTOR,
    }

    DIFFICULTY_MAP = {
        "1": DifficultyLevel.BASIC,
        "2": DifficultyLevel.APPLIED,
        "3": DifficultyLevel.ANALYSIS,
    }

    FOLLOWUP_MAP = {
        "1": True,
        "2": False,
    }

    @classmethod
    def select_scenario(cls) -> Optional[ReviewScenario]:
        """
        交互式选择场景配置

        Returns:
            ReviewScenario: 配置好的场景对象，None表示取消
        """
        print("\n" + "=" * 50)
        print("交互式场景配置")
        print("=" * 50)

        try:
            # 选择场景类型
            scenario_type = cls._select_scenario_type()
            if scenario_type is None:
                return None

            # 选择角色
            review_role = cls._select_role()
            if review_role is None:
                return None

            # 选择难度
            difficulty = cls._select_difficulty()
            if difficulty is None:
                return None

            # 选择轮次
            max_rounds = cls._select_rounds()
            if max_rounds is None:
                return None

            # 选择追问
            enable_follow_up = cls._select_followup()
            if enable_follow_up is None:
                enable_follow_up = True

            # 构建场景配置
            scenario = ReviewScenario(
                scenario_type=scenario_type,
                review_role=review_role,
                difficulty=difficulty,
                max_rounds=max_rounds,
                enable_follow_up=enable_follow_up,
            )

            # 验证配置
            validation = ScenarioValidator.validate(scenario)
            if not validation.is_valid:
                print("\n配置验证失败:")
                for err in validation.get_error_messages():
                    print(f"  - {err}")
                return None

            return scenario

        except (KeyboardInterrupt, EOFError):
            print("\n\n配置已取消。")
            return None

    @classmethod
    def _select_scenario_type(cls) -> Optional[ScenarioType]:
        """选择场景类型"""
        while True:
            try:
                choice = input(cls.SCENARIO_PROMPT).strip()
                if choice in ["q", "quit", "exit"]:
                    return None
                if choice == "":
                    choice = "1"

                if choice in cls.SCENARIO_MAP:
                    scenario_value = cls.SCENARIO_MAP[choice].value
                    print(f"  已选择：{scenario_value}")
                    return cls.SCENARIO_MAP[choice]
                else:
                    print("  无效选择，请重新输入。")
            except (KeyboardInterrupt, EOFError):
                return None

    @classmethod
    def _select_role(cls) -> Optional[ReviewRole]:
        """选择角色"""
        while True:
            try:
                choice = input(cls.ROLE_PROMPT).strip()
                if choice in ["q", "quit", "exit"]:
                    return None
                if choice == "":
                    choice = "1"

                if choice in cls.ROLE_MAP:
                    print(f"  已选择：{cls.ROLE_MAP[choice].value}")
                    return cls.ROLE_MAP[choice]
                else:
                    print("  无效选择，请重新输入。")
            except (KeyboardInterrupt, EOFError):
                return None

    @classmethod
    def _select_difficulty(cls) -> Optional[DifficultyLevel]:
        """选择难度级别"""
        while True:
            try:
                choice = input(cls.DIFFICULTY_PROMPT).strip()
                if choice in ["q", "quit", "exit"]:
                    return None
                if choice == "":
                    choice = "2"

                if choice in cls.DIFFICULTY_MAP:
                    print(f"  已选择：{cls.DIFFICULTY_MAP[choice].name_cn}")
                    return cls.DIFFICULTY_MAP[choice]
                else:
                    print("  无效选择，请重新输入。")
            except (KeyboardInterrupt, EOFError):
                return None

    @classmethod
    def _select_rounds(cls) -> Optional[int]:
        """选择问答轮次"""
        while True:
            try:
                choice = input(cls.ROUNDS_PROMPT).strip()
                if choice in ["q", "quit", "exit"]:
                    return None
                if choice == "":
                    return 5

                try:
                    rounds = int(choice)
                    if 1 <= rounds <= 20:
                        print(f"  已设置：{rounds}轮")
                        return rounds
                    else:
                        print("  请输入 1-20 之间的数字。")
                except ValueError:
                    print("  无效输入，请输入数字。")
            except (KeyboardInterrupt, EOFError):
                return None

    @classmethod
    def _select_followup(cls) -> Optional[bool]:
        """选择是否启用追问"""
        while True:
            try:
                choice = input(cls.FOLLOWUP_PROMPT).strip()
                if choice in ["q", "quit", "exit"]:
                    return None
                if choice == "":
                    choice = "1"

                if choice in cls.FOLLOWUP_MAP:
                    print(f"  已选择：{'启用追问' if cls.FOLLOWUP_MAP[choice] else '禁用追问'}")
                    return cls.FOLLOWUP_MAP[choice]
                else:
                    print("  无效选择，请重新输入。")
            except (KeyboardInterrupt, EOFError):
                return None

    @classmethod
    def confirm_scenario(cls, scenario: ReviewScenario) -> bool:
        """
        确认场景配置

        Args:
            scenario: 待确认的场景

        Returns:
            True表示确认，False表示重新选择
        """
        print("\n" + "-" * 40)
        print("场景配置确认")
        print("-" * 40)
        print(f"  评审类型：{scenario.scenario_type.value}")
        print(f"  被评审角色：{scenario.review_role.value}")
        print(f"  难度级别：{scenario.difficulty.name_cn}")
        print(f"  问答轮次：{scenario.max_rounds}轮")
        print(f"  追问功能：{'启用' if scenario.enable_follow_up else '禁用'}")
        print("-" * 40)

        while True:
            try:
                choice = input("\n确认使用以上配置？(Y/n): ").strip().lower()
                if choice in ["", "y", "yes", "是"]:
                    return True
                elif choice in ["n", "no", "否"]:
                    return False
                else:
                    print("  请输入 Y 或 n。")
            except (KeyboardInterrupt, EOFError):
                return False