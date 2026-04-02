"""
CLI欢迎界面模块

提供系统欢迎界面、使用说明和欢迎信息。
"""

import sys
from typing import Optional


class CLIWelcome:
    """CLI欢迎界面"""

    BANNER = r"""
╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║            评审答辩AI陪练系统  v1.0                              ║
║            Review Defense AI Trainer                              ║
║                                                                  ║
║            模拟评审环境，AI扮演评审专家                            ║
║            让医务人员在演练中熟悉问答节奏                          ║
║            减少正式评审时的紧张感                                  ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
"""

    INTRO = """
【功能说明】

本系统提供以下评审场景的模拟演练：

  1. 等级评审（知情人访谈）
     - 模拟医院等级评审中的专家访谈环节
     - 覆盖科室管理、医疗质量、患者安全等内容

  2. 飞行检查（现场检查）
     - 模拟监管部门飞行检查的问答环节
     - 覆盖核心制度执行、危急值管理、输血安全等

  3. 日常抽查
     - 模拟日常监管抽查的问答环节

【支持角色】

  - 科主任        - 护士长
  - 医务科主任    - 检验科主任
  - 药剂科主任    - 院感科主任

【难度级别】

  - 基础（了解）：考察基本概念和制度知晓
  - 应用（理解）：考察实际应用和分析能力
  - 分析（综合）：考察深度理解和综合应用

【使用方式】

  # 交互式配置（推荐）
  python src/cli/main.py

  # 命令行参数快速启动
  python src/cli/main.py --scenario 等级评审 --role 科主任 --difficulty 应用

  # 查看所有选项
  python src/cli/main.py --show-options
"""

    PROMPT_MSG = "\n按 Enter 键继续..."
    QUIT_MSG = "\n输入 'q' 或 'quit' 退出系统"

    @classmethod
    def show_banner(cls) -> None:
        """显示欢迎横幅"""
        print(cls.BANNER)

    @classmethod
    def show_intro(cls) -> None:
        """显示功能介绍"""
        print(cls.INTRO)

    @classmethod
    def show_welcome(cls) -> None:
        """显示完整的欢迎界面"""
        cls.show_banner()
        cls.show_intro()

    @classmethod
    def wait_for_continue(cls) -> bool:
        """
        等待用户按Enter继续

        Returns:
            True表示继续，False表示退出
        """
        try:
            user_input = input(cls.PROMPT_MSG).strip().lower()
            if user_input in ["q", "quit", "exit"]:
                cls.show_exit_message()
                return False
            return True
        except (KeyboardInterrupt, EOFError):
            cls.show_exit_message()
            return False

    @classmethod
    def show_exit_message(cls) -> None:
        """显示退出消息"""
        print("\n感谢使用评审答辩AI陪练系统！再见！\n")

    @classmethod
    def show_session_start(cls, scenario_type: str, role: str, difficulty: str, max_rounds: int) -> None:
        """
        显示会话开始信息

        Args:
            scenario_type: 场景类型
            role: 被评审角色
            difficulty: 难度级别
            max_rounds: 最大问答轮次
        """
        print("\n" + "=" * 60)
        print("评审陪练会话开始")
        print("=" * 60)
        print(f"  评审类型：{scenario_type}")
        print(f"  被评审角色：{role}")
        print(f"  难度级别：{difficulty}")
        print(f"  问答轮次：{max_rounds}轮")
        print("=" * 60)
        print()

    @classmethod
    def show_round_start(cls, round_num: int, total_rounds: int) -> None:
        """
        显示轮次开始信息

        Args:
            round_num: 当前轮次
            total_rounds: 总轮次
        """
        print(f"\n{'─' * 50}")
        print(f"  第 {round_num} / {total_rounds} 轮")
        print(f"{'─' * 50}\n")

    @classmethod
    def show_interview_start(cls, intro_message: str) -> None:
        """
        显示访谈开始消息

        Args:
            intro_message: 评审专家的开场白
        """
        print("【评审专家】")
        print(f"  {intro_message}")
        print()

    @classmethod
    def show_question(cls, question: str, difficulty: Optional[str] = None) -> None:
        """
        显示评审问题

        Args:
            question: 问题内容
            difficulty: 难度提示
        """
        hint = ""
        if difficulty:
            hints = {
                "基础": "（基础知识考察）",
                "应用": "（应用能力考察）",
                "分析": "（综合分析考察）",
            }
            hint = hints.get(difficulty, "")

        print("【评审问题】")
        print(f"  {question}{hint}")
        print()

    @classmethod
    def show_answer_prompt(cls) -> str:
        """
        显示回答提示

        Returns:
            用户输入的回答内容
        """
        print("【请回答】")
        try:
            answer = input("  > ").strip()
            return answer
        except (KeyboardInterrupt, EOFError):
            return ""

    @classmethod
    def show_feedback(cls, evaluation) -> None:
        """
        显示即时反馈

        Args:
            evaluation: 评估结果
        """
        print("\n【即时反馈】")
        print(f"  本轮得分：{evaluation.overall_score}/10 ({evaluation.overall_level.value})")
        print(f"  {evaluation.overall_comment}")

        if evaluation.strengths:
            print("  亮点：", "、".join(evaluation.strengths[:2]))

        if evaluation.weaknesses:
            print("  不足：", "、".join(evaluation.weaknesses[:2]))
        print()

    @classmethod
    def show_followup_question(cls, followup: str) -> None:
        """
        显示追问问题

        Args:
            followup: 追问内容
        """
        print("【追问】")
        print(f"  {followup}")
        print()

    @classmethod
    def show_session_end(cls) -> None:
        """显示会话结束"""
        print("\n" + "=" * 60)
        print("本轮演练结束！")
        print("=" * 60)

    @classmethod
    def show_waiting_message(cls, message: str = "正在加载...") -> None:
        """
        显示等待消息

        Args:
            message: 等待提示
        """
        print(f"\n{message}", end="", flush=True)

    @classmethod
    def clear_waiting(cls) -> None:
        """清除等待消息"""
        print("\r                \r", end="")