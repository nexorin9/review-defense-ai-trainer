"""
评审答辩AI陪练系统 - 配置管理模块

提供评审场景配置管理、被评审角色选择、难度级别配置等功能。
"""

from .review_scenario import ReviewScenario, ScenarioType, ReviewRole, DifficultyLevel
from .validators import ScenarioValidator, ValidationResult
from .loaders import ConfigLoader, load_scenario_from_dict
from .cli_parser import parse_cli_args, CLIConfig

__all__ = [
    "ReviewScenario",
    "ScenarioType",
    "ReviewRole",
    "DifficultyLevel",
    "ScenarioValidator",
    "ValidationResult",
    "ConfigLoader",
    "load_scenario_from_dict",
    "parse_cli_args",
    "CLIConfig",
]