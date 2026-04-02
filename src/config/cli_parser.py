"""
CLI参数解析器

解析命令行参数，支持 --scenario, --role, --difficulty 等选项。
"""

import argparse
import sys
from dataclasses import dataclass
from typing import Optional, List

from .review_scenario import ReviewScenario, ScenarioType, ReviewRole, DifficultyLevel
from .validators import ScenarioValidator
from .loaders import ConfigLoader, ConfigLoadError


@dataclass
class CLIConfig:
    """CLI配置"""
    scenario: Optional[ReviewScenario]  # 解析后的场景配置
    interactive: bool                    # 是否交互模式
    config_file: Optional[str]           # 配置文件路径
    show_help: bool                      # 是否显示帮助
    show_options: bool                  # 是否显示支持的选项
    # 历史管理命令
    history_list: bool = False          # --history list
    history_stats: bool = False          # --history stats
    history_search: Optional[str] = None # --history search <keyword>
    history_progress: bool = False       # --history progress
    history_export_session: Optional[str] = None  # --history export <session_id>
    history_export_output: Optional[str] = None    # --history export --output <path>
    history_export_format: str = "txt"    # --history export --format json|txt
    history_report: bool = False         # --history report
    history_report_output: Optional[str] = None
    history_report_days: Optional[int] = None
    history_delete_session: Optional[str] = None
    history_delete_force: bool = False
    replay_session: Optional[str] = None # --replay <session_id>


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog="review-defense-ai-trainer",
        description="评审答辩AI陪练系统 - 模拟评审环境，AI扮演评审专家角色",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 使用交互式向导配置
  python src/cli/main.py

  # 指定场景类型和角色
  python src/cli/main.py --scenario 等级评审 --role 科主任 --difficulty 应用

  # 指定所有参数
  python src/cli/main.py --scenario 飞检 --role 护士长 --difficulty 分析 \\
                          --max-rounds 8 --time-limit 180

  # 从配置文件加载
  python src/cli/main.py --config data/my_scenario.json

  # 显示支持的选项
  python src/cli/main.py --show-options
        """
    )

    # 场景配置参数
    parser.add_argument(
        "--scenario", "-s",
        type=str,
        choices=["等级评审", "飞检", "抽查", "grading", "inspection", "spot_check"],
        help="评审场景类型 (默认: 等级评审)"
    )

    parser.add_argument(
        "--role", "-r",
        type=str,
        choices=["科主任", "护士长", "医务科主任", "检验科主任", "药剂科主任", "院感科主任"],
        help="被评审角色 (默认: 科主任)"
    )

    parser.add_argument(
        "--difficulty", "-d",
        type=str,
        choices=["基础", "应用", "分析", "basic", "applied", "analysis"],
        help="难度级别 (默认: 应用)"
    )

    # 高级配置参数
    parser.add_argument(
        "--max-rounds",
        type=int,
        default=5,
        help="最大问答轮次 (1-20，默认: 5)"
    )

    parser.add_argument(
        "--time-limit",
        type=int,
        default=120,
        help="每题时间限制(秒) (30-600，默认: 120)"
    )

    parser.add_argument(
        "--no-follow-up",
        action="store_true",
        help="禁用追问功能"
    )

    parser.add_argument(
        "--time-pressure",
        action="store_true",
        help="启用时间压力模式"
    )

    parser.add_argument(
        "--custom-prompt",
        type=str,
        default=None,
        help="自定义系统提示词"
    )

    # 配置和帮助参数
    parser.add_argument(
        "--config", "-c",
        type=str,
        default=None,
        help="从JSON配置文件加载场景配置"
    )

    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="使用交互式配置向导"
    )

    parser.add_argument(
        "--show-options",
        action="store_true",
        help="显示所有支持的配置选项"
    )

    # 历史管理命令
    parser.add_argument(
        "--history",
        action="store_true",
        help="显示对话历史列表"
    )

    parser.add_argument(
        "--history-stats",
        action="store_true",
        help="显示历史统计信息"
    )

    parser.add_argument(
        "--history-search",
        type=str,
        default=None,
        metavar="KEYWORD",
        help="搜索对话内容中的关键词"
    )

    parser.add_argument(
        "--history-progress",
        action="store_true",
        help="显示进步轨迹"
    )

    parser.add_argument(
        "--history-export",
        type=str,
        default=None,
        metavar="SESSION_ID",
        help="导出会话 (需要指定session_id)"
    )

    parser.add_argument(
        "--history-output",
        type=str,
        default=None,
        metavar="PATH",
        help="导出文件路径"
    )

    parser.add_argument(
        "--history-format",
        type=str,
        choices=["json", "txt"],
        default="txt",
        help="导出格式 (默认txt)"
    )

    parser.add_argument(
        "--history-report",
        action="store_true",
        help="导出学习报告"
    )

    parser.add_argument(
        "--history-report-days",
        type=int,
        default=30,
        metavar="DAYS",
        help="报告统计天数 (默认30)"
    )

    parser.add_argument(
        "--history-delete",
        type=str,
        default=None,
        metavar="SESSION_ID",
        help="删除会话"
    )

    parser.add_argument(
        "--history-force",
        action="store_true",
        help="强制删除无需确认"
    )

    parser.add_argument(
        "--replay",
        type=str,
        default=None,
        metavar="SESSION_ID",
        help="回放历史对话"
    )

    return parser


def parse_cli_args(args: Optional[List[str]] = None) -> CLIConfig:
    """
    解析命令行参数

    Args:
        args: 命令行参数列表（默认为sys.argv）

    Returns:
        CLIConfig: CLI配置对象
    """
    parser = create_parser()
    parsed = parser.parse_args(args)

    # 显示帮助时直接返回
    if getattr(parsed, 'help', False):
        parser.print_help()
        return CLIConfig(
            scenario=None,
            interactive=False,
            config_file=None,
            show_help=True,
            show_options=False
        )

    # 显示支持的选项
    if parsed.show_options:
        options = ScenarioValidator.get_supported_options()
        print("\n支持的配置选项:")
        print(f"  场景类型: {', '.join(options['scenario_types'])}")
        print(f"  角色类型: {', '.join(options['roles'])}")
        print(f"  难度级别: {', '.join(options['difficulties'])}")
        print(f"  最大轮次范围: {options['max_rounds_range']}")
        print(f"  时间限制范围: {options['time_limit_range']} 秒")
        return CLIConfig(
            scenario=None,
            interactive=False,
            config_file=None,
            show_help=False,
            show_options=True
        )

    # 历史管理命令
    if parsed.history:
        return CLIConfig(
            scenario=None,
            interactive=False,
            config_file=None,
            show_help=False,
            show_options=False,
            history_list=True,
        )

    if parsed.history_stats:
        return CLIConfig(
            scenario=None,
            interactive=False,
            config_file=None,
            show_help=False,
            show_options=False,
            history_stats=True,
        )

    if parsed.history_search:
        return CLIConfig(
            scenario=None,
            interactive=False,
            config_file=None,
            show_help=False,
            show_options=False,
            history_search=parsed.history_search,
        )

    if parsed.history_progress:
        return CLIConfig(
            scenario=None,
            interactive=False,
            config_file=None,
            show_help=False,
            show_options=False,
            history_progress=True,
        )

    if parsed.history_export:
        return CLIConfig(
            scenario=None,
            interactive=False,
            config_file=None,
            show_help=False,
            show_options=False,
            history_export_session=parsed.history_export,
            history_export_output=parsed.history_output,
            history_export_format=parsed.history_format,
        )

    if parsed.history_report:
        return CLIConfig(
            scenario=None,
            interactive=False,
            config_file=None,
            show_help=False,
            show_options=False,
            history_report=True,
            history_report_output=parsed.history_output,
            history_report_days=parsed.history_report_days,
        )

    if parsed.history_delete:
        return CLIConfig(
            scenario=None,
            interactive=False,
            config_file=None,
            show_help=False,
            show_options=False,
            history_delete_session=parsed.history_delete,
            history_delete_force=parsed.history_force,
        )

    if parsed.replay:
        return CLIConfig(
            scenario=None,
            interactive=False,
            config_file=None,
            show_help=False,
            show_options=False,
            replay_session=parsed.replay,
        )

    # 从配置文件加载
    if parsed.config:
        try:
            scenario = ConfigLoader.load_from_file(parsed.config)
            return CLIConfig(
                scenario=scenario,
                interactive=False,
                config_file=parsed.config,
                show_help=False,
                show_options=False
            )
        except ConfigLoadError as e:
            print(f"错误: {e}", file=sys.stderr)
            sys.exit(1)

    # 交互式配置
    if parsed.interactive:
        try:
            scenario = ConfigLoader.interactive_load()
            return CLIConfig(
                scenario=scenario,
                interactive=True,
                config_file=None,
                show_help=False,
                show_options=False
            )
        except (ConfigLoadError, KeyboardInterrupt):
            print("\n\n配置已取消。")
            sys.exit(0)

    # 从命令行参数构建场景配置
    try:
        scenario_type_str = parsed.scenario or "等级评审"
        role_str = parsed.role or "科主任"
        difficulty_str = parsed.difficulty or "应用"

        scenario = ReviewScenario(
            scenario_type=ScenarioType.from_string(scenario_type_str),
            review_role=ReviewRole.from_string(role_str),
            difficulty=DifficultyLevel.from_string(difficulty_str),
            max_rounds=parsed.max_rounds,
            time_limit_per_question=parsed.time_limit,
            enable_follow_up=not parsed.no_follow_up,
            enable_time_pressure=parsed.time_pressure,
            custom_prompt=parsed.custom_prompt,
        )

        # 验证配置
        validation_result = ScenarioValidator.validate(scenario)
        if not validation_result.is_valid:
            print("配置验证失败:")
            for msg in validation_result.get_error_messages():
                print(f"  - {msg}")
            sys.exit(1)

        return CLIConfig(
            scenario=scenario,
            interactive=False,
            config_file=None,
            show_help=False,
            show_options=False
        )

    except ValueError as e:
        print(f"错误: {e}", file=sys.stderr)
        print("\n使用 --show-options 查看支持的选项。")
        sys.exit(1)


def main():
    """CLI入口"""
    config = parse_cli_args()

    if config.show_options:
        return

    if config.scenario:
        print(f"场景配置:")
        print(f"  类型: {config.scenario.scenario_type.value}")
        print(f"  角色: {config.scenario.review_role.value}")
        print(f"  难度: {config.scenario.difficulty.name_cn}")
        print(f"  最大轮次: {config.scenario.max_rounds}")
        print(f"  时间限制: {config.scenario.time_limit_per_question}秒")
        print(f"  追问: {'启用' if config.scenario.enable_follow_up else '禁用'}")
        print(f"  时间压力: {'启用' if config.scenario.enable_time_pressure else '禁用'}")


if __name__ == "__main__":
    main()