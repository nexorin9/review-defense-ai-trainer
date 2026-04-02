"""
CLI主入口

评审答辩AI陪练系统的命令行交互界面。
"""

import os
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.cli.cli_welcome import CLIWelcome
from src.cli.cli_scenario_selector import CLIScenarioSelector
from src.cli.cli_dialogue_loop import CLIDialogueLoop
from src.cli.cli_report_output import CLIReportOutput
from src.cli.cli_history import (
    handle_history_list,
    handle_history_stats,
    handle_history_search,
    handle_history_progress,
    handle_replay,
    handle_export,
    handle_delete,
    handle_export_report,
)
from src.config.cli_parser import parse_cli_args, CLIConfig
from src.config.review_scenario import ReviewScenario
from src.evaluation.score_report_generator import ScoreReportGenerator
from src.history.history_store import DialogueHistoryStore


def save_session_to_history(scenario, dialogue_loop):
    """
    保存会话到历史记录

    Args:
        scenario: 场景配置
        dialogue_loop: 对话循环对象
    """
    try:
        store = DialogueHistoryStore()

        # 获取会话ID
        session_id = dialogue_loop.conversation_manager.session_id

        # 计算平均分
        scores = []
        for eval_data in dialogue_loop.round_evaluations:
            if eval_data.get("evaluation"):
                scores.append(eval_data["evaluation"].overall_score)

        average_score = sum(scores) / len(scores) if scores else None

        # 保存会话信息
        store.save_session(
            session_id=session_id,
            scenario_type=scenario.scenario_type.value,
            review_role=scenario.review_role.value,
            difficulty=dialogue_loop.difficulty_adapter.current_difficulty.name_cn,
            max_rounds=scenario.max_rounds,
            enable_follow_up=scenario.enable_follow_up,
            enable_time_pressure=scenario.enable_time_pressure,
            total_rounds=len(dialogue_loop.round_evaluations),
            average_score=average_score,
        )

        # 保存消息
        for msg in dialogue_loop.conversation_manager.messages:
            store.save_message(
                session_id=session_id,
                message_id=msg.message_id,
                role=msg.role,
                content=msg.content,
                timestamp=msg.timestamp,
                round_number=msg.metadata.get("round", 0) if msg.metadata else 0,
                question_id=msg.metadata.get("question_id") if msg.metadata else None,
                difficulty=msg.metadata.get("difficulty") if msg.metadata else None,
                metadata=msg.metadata,
            )

        # 保存评估
        for i, eval_data in enumerate(dialogue_loop.round_evaluations):
            evaluation = eval_data.get("evaluation")
            if evaluation:
                # 提取各维度分数
                completeness = evaluation.get_score_by_dimension(
                    evaluation.dimension_scores[0].dimension
                ) if evaluation.dimension_scores else None

                dim_scores = {}
                for ds in evaluation.dimension_scores:
                    dim_scores[ds.dimension.value] = ds.score

                store.save_evaluation(
                    session_id=session_id,
                    round_number=i + 1,
                    question=eval_data.get("question", ""),
                    answer=eval_data.get("answer", ""),
                    overall_score=evaluation.overall_score,
                    completeness_score=dim_scores.get("completeness"),
                    accuracy_score=dim_scores.get("accuracy"),
                    organization_score=dim_scores.get("organization"),
                    professionalism_score=dim_scores.get("professionalism"),
                    overall_comment=evaluation.overall_comment,
                    strengths=evaluation.strengths,
                    weaknesses=evaluation.weaknesses,
                    difficulty_change=eval_data.get("difficulty_change"),
                    metadata={"current_difficulty": eval_data.get("current_difficulty")},
                )

        # 标记会话为已完成
        store.update_session(session_id, is_completed=True)

        return session_id
    except Exception as e:
        print(f"\n[警告] 保存历史记录失败: {e}")
        return None


def create_llm_client():
    """
    创建LLM客户端

    Returns:
        LLM客户端对象，None表示使用模拟评估
    """
    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")

    if not api_key:
        print("\n[提示] 未检测到 OPENAI_API_KEY 或 ANTHROPIC_API_KEY 环境变量。")
        print("[提示] 将使用规则基础评估（无需API密钥）。")
        print("[提示] 如需使用AI评估，请设置环境变量后重试。\n")
        return None

    try:
        # 尝试导入 LangChain 相关模块
        try:
            from langchain.chat_models import ChatOpenAI
            from langchain.chat_models import ChatAnthropic

            if "OPENAI" in os.environ.get("OPENAI_API_KEY", "").upper():
                return ChatOpenAI(temperature=0.7, model_name="gpt-3.5-turbo")
            elif "ANTHROPIC" in os.environ.get("ANTHROPIC_API_KEY", "").upper():
                return ChatAnthropic(temperature=0.7)

        except ImportError:
            pass

        # 尝试直接使用 OpenAI
        try:
            import openai
            openai.api_key = api_key
            return "openai"
        except ImportError:
            pass

        # 尝试直接使用 Anthropic
        try:
            import anthropic
            return "anthropic"
        except ImportError:
            pass

        return None

    except Exception as e:
        print(f"\n[警告] 初始化LLM客户端时出错：{e}")
        print("[提示] 将使用规则基础评估。\n")
        return None


def run_interactive_mode():
    """运行交互式模式"""
    # 显示欢迎界面
    CLIWelcome.show_welcome()

    # 等待用户确认
    if not CLIWelcome.wait_for_continue():
        return

    # 选择场景
    scenario = CLIScenarioSelector.select_scenario()
    if scenario is None:
        return

    # 确认场景
    if not CLIScenarioSelector.confirm_scenario(scenario):
        # 重新选择
        scenario = CLIScenarioSelector.select_scenario()
        if scenario is None:
            return

    # 创建LLM客户端
    llm_client = create_llm_client()

    # 创建对话循环
    dialogue_loop = CLIDialogueLoop(scenario, llm_client)

    # 运行对话
    dialogue_loop.start()

    # 保存到历史记录
    saved_session_id = save_session_to_history(scenario, dialogue_loop)
    if saved_session_id:
        print(f"\n[系统] 对话已保存，可使用 --replay {saved_session_id} 回放")

    # 生成评估报告
    if dialogue_loop.round_evaluations:
        generator = ScoreReportGenerator()
        report = generator.generate_report(
            scenario_type=scenario.scenario_type.value,
            review_role=scenario.review_role.value,
            round_evaluations=dialogue_loop.get_round_evaluations(),
        )

        # 输出报告
        CLIReportOutput.output_detailed_report(report)

        # 后续建议
        CLIReportOutput.show_next_steps(report)

        # 保存提示
        CLIReportOutput.save_report_prompt(report)
    else:
        print("\n没有评估数据可生成报告。")


def run_quick_start(scenario: ReviewScenario, llm_client=None):
    """
    快速启动模式（命令行参数）

    Args:
        scenario: 场景配置
        llm_client: LLM客户端
    """
    # 显示会话开始
    CLIWelcome.show_session_start(
        scenario_type=scenario.scenario_type.value,
        role=scenario.review_role.value,
        difficulty=scenario.difficulty.name_cn,
        max_rounds=scenario.max_rounds,
    )

    # 创建对话循环
    dialogue_loop = CLIDialogueLoop(scenario, llm_client)

    # 运行对话
    dialogue_loop.start()

    # 保存到历史记录
    saved_session_id = save_session_to_history(scenario, dialogue_loop)
    if saved_session_id:
        print(f"\n[系统] 对话已保存，可使用 --replay {saved_session_id} 回放")

    # 生成评估报告
    if dialogue_loop.round_evaluations:
        generator = ScoreReportGenerator()
        report = generator.generate_report(
            scenario_type=scenario.scenario_type.value,
            review_role=scenario.review_role.value,
            round_evaluations=dialogue_loop.get_round_evaluations(),
        )

        # 输出报告
        CLIReportOutput.output_detailed_report(report)

        # 后续建议
        CLIReportOutput.show_next_steps(report)
    else:
        print("\n没有评估数据可生成报告。")


def run_history_mode(config: CLIConfig):
    """运行历史管理模式"""
    # 创建模拟的args对象以兼容现有处理函数
    class Args:
        pass

    args = Args()
    args.limit = 20
    args.verbose = False
    args.scenario = None
    args.role = None
    args.days = None
    args.completed = False
    args.score = None
    args.keyword = None
    args.session_id = None
    args.output = None
    args.format = "txt"
    args.force = False

    if config.history_list:
        args.scenario = getattr(config, 'history_list', None)
        # 简单列表模式
        from src.cli.cli_history import handle_history_list
        handle_history_list(args)
        return

    if config.history_stats:
        handle_history_stats(args)
        return

    if config.history_search:
        args.keyword = config.history_search
        handle_history_search(args)
        return

    if config.history_progress:
        handle_history_progress(args)
        return

    if config.history_export_session:
        args.session_id = config.history_export_session
        args.output = config.history_export_output
        args.format = config.history_export_format
        handle_export(args)
        return

    if config.history_report:
        args.output = config.history_report_output
        args.days = config.history_report_days
        handle_export_report(args)
        return

    if config.history_delete_session:
        args.session_id = config.history_delete_session
        args.force = config.history_delete_force
        handle_delete(args)
        return

    if config.replay_session:
        args.session_id = config.replay_session
        handle_replay(args)
        return


def main():
    """CLI主入口"""
    # 解析命令行参数
    config = parse_cli_args()

    # 显示选项后直接退出
    if config.show_options:
        return

    # 显示帮助后直接退出
    if config.show_help:
        return

    # 历史管理命令
    if any([
        config.history_list,
        config.history_stats,
        config.history_search,
        config.history_progress,
        config.history_export_session,
        config.history_report,
        config.history_delete_session,
        config.replay_session,
    ]):
        run_history_mode(config)
        return

    # 无场景配置时使用交互模式
    if config.scenario is None:
        run_interactive_mode()
    else:
        # 快速启动模式
        run_quick_start(config.scenario)


if __name__ == "__main__":
    main()
