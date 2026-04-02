"""
评审场景配置加载器

从JSON文件或字典加载评审场景配置。
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any

from .review_scenario import ReviewScenario
from .validators import ScenarioValidator, ValidationResult


class ConfigLoadError(Exception):
    """配置加载错误"""
    pass


class ConfigLoader:
    """评审场景配置加载器"""

    DEFAULT_CONFIG_DIR = "data"
    SCENARIO_CONFIG_FILE = "scenario_config.json"

    @classmethod
    def load_from_file(cls, file_path: str) -> ReviewScenario:
        """
        从JSON文件加载评审场景配置

        Args:
            file_path: 配置文件路径

        Returns:
            ReviewScenario: 评审场景配置

        Raises:
            ConfigLoadError: 配置加载错误
        """
        if not os.path.exists(file_path):
            raise ConfigLoadError(f"配置文件不存在: {file_path}")

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise ConfigLoadError(f"配置文件JSON格式错误: {e}")
        except Exception as e:
            raise ConfigLoadError(f"读取配置文件失败: {e}")

        return cls.load_from_dict(data)

    @classmethod
    def load_from_dict(cls, data: Dict[str, Any]) -> ReviewScenario:
        """
        从字典加载评审场景配置

        Args:
            data: 配置字典

        Returns:
            ReviewScenario: 评审场景配置

        Raises:
            ConfigLoadError: 配置加载或验证错误
        """
        try:
            scenario = ReviewScenario.from_dict(data)
        except (ValueError, TypeError) as e:
            raise ConfigLoadError(f"配置数据格式错误: {e}")

        # 验证配置
        validation_result = ScenarioValidator.validate(scenario)
        if not validation_result.is_valid:
            error_messages = "\n".join(validation_result.get_error_messages())
            raise ConfigLoadError(f"配置验证失败:\n{error_messages}")

        return scenario

    @classmethod
    def load_default(cls) -> ReviewScenario:
        """
        加载默认评审场景配置

        Returns:
            ReviewScenario: 默认评审场景配置
        """
        return ReviewScenario(
            scenario_type=None,  # 将由用户选择
            review_role=None,     # 将由用户选择
            difficulty=None,      # 将由用户选择
            max_rounds=5,
            time_limit_per_question=120,
            enable_follow_up=True,
            enable_time_pressure=False,
        )

    @classmethod
    def save_to_file(cls, scenario: ReviewScenario, file_path: str) -> None:
        """
        保存评审场景配置到JSON文件

        Args:
            scenario: 评审场景配置
            file_path: 配置文件路径

        Raises:
            ConfigLoadError: 保存失败
        """
        try:
            # 确保目录存在
            parent_dir = os.path.dirname(file_path)
            if parent_dir and not os.path.exists(parent_dir):
                os.makedirs(parent_dir, exist_ok=True)

            data = scenario.to_dict()
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            raise ConfigLoadError(f"保存配置文件失败: {e}")

    @classmethod
    def interactive_load(cls) -> ReviewScenario:
        """
        交互式加载评审场景配置（通过命令行输入）

        Returns:
            ReviewScenario: 用户配置的评审场景
        """
        print("=" * 50)
        print("评审场景配置向导")
        print("=" * 50)

        # 选择场景类型
        print("\n请选择评审场景类型:")
        for i, st in enumerate(["等级评审", "飞检", "抽查"], 1):
            print(f"  {i}. {st}")
        scenario_input = input("请输入选项 (1-3，默认1): ").strip() or "1"
        scenario_map = {"1": "等级评审", "2": "飞检", "3": "抽查"}
        scenario_type = scenario_map.get(scenario_input, "等级评审")

        # 选择角色
        print("\n请选择被评审角色:")
        for i, role in enumerate(["科主任", "护士长", "医务科主任", "检验科主任", "药剂科主任", "院感科主任"], 1):
            print(f"  {i}. {role}")
        role_input = input("请输入选项 (1-6，默认1): ").strip() or "1"
        role_map = {"1": "科主任", "2": "护士长", "3": "医务科主任", "4": "检验科主任", "5": "药剂科主任", "6": "院感科主任"}
        review_role = role_map.get(role_input, "科主任")

        # 选择难度
        print("\n请选择难度级别:")
        for i, diff in enumerate(["基础", "应用", "分析"], 1):
            print(f"  {i}. {diff}")
        diff_input = input("请输入选项 (1-3，默认2): ").strip() or "2"
        diff_map = {"1": "基础", "2": "应用", "3": "分析"}
        difficulty = diff_map.get(diff_input, "应用")

        # 其他配置
        print("\n其他配置 (直接回车使用默认值):")

        max_rounds_input = input("最大问答轮次 (默认5): ").strip()
        max_rounds = int(max_rounds_input) if max_rounds_input else 5

        time_limit_input = input("每题时间限制(秒，默认120): ").strip()
        time_limit = int(time_limit_input) if time_limit_input else 120

        follow_up_input = input("启用追问 (y/n，默认y): ").strip().lower()
        enable_follow_up = follow_up_input != "n"

        time_pressure_input = input("启用时间压力 (y/n，默认n): ").strip().lower()
        enable_time_pressure = time_pressure_input == "y"

        # 构建配置
        from .review_scenario import ScenarioType, ReviewRole, DifficultyLevel

        scenario = ReviewScenario(
            scenario_type=ScenarioType.from_string(scenario_type),
            review_role=ReviewRole.from_string(review_role),
            difficulty=DifficultyLevel.from_string(difficulty),
            max_rounds=max_rounds,
            time_limit_per_question=time_limit,
            enable_follow_up=enable_follow_up,
            enable_time_pressure=enable_time_pressure,
            created_at=datetime.now().isoformat(),
        )

        # 验证
        validation_result = ScenarioValidator.validate(scenario)
        if not validation_result.is_valid:
            print("\n配置验证失败:")
            for msg in validation_result.get_error_messages():
                print(f"  - {msg}")
            raise ConfigLoadError("配置验证失败")

        print("\n配置加载成功!")
        print(f"场景: {scenario.get_summary()}")
        print("=" * 50)

        return scenario


def load_scenario_from_dict(data: Dict[str, Any]) -> ReviewScenario:
    """
    从字典加载评审场景配置的便捷函数

    Args:
        data: 配置字典

    Returns:
        ReviewScenario: 评审场景配置
    """
    return ConfigLoader.load_from_dict(data)