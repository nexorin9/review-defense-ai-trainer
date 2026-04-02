"""
CLI对话循环模块

实现提问→接收回答→评估→追问/结束的对话循环。
"""

import sys
import time
import threading
from typing import Optional, List, Dict, Any
from ..config.review_scenario import ReviewScenario
from ..engine.conversation_manager import ConversationManager
from ..engine.dialogue_generator import DialogueGenerator
from ..engine.difficulty_adapter import DifficultyAdapter, DifficultyLevel as AdapterDifficultyLevel, AnswerQualityScore
from ..engine.question_classifier import QuestionClassifier
from ..engine.followup_depth_controller import FollowUpDepthController
from ..evaluation.answer_evaluator import AnswerEvaluator, EvaluationResult
from ..time_pressure import (
    TimerController,
    TimerConfig,
    TimePressureNotifier,
    TimePressureLevel,
    TimePressureEvaluation,
)
from .cli_welcome import CLIWelcome


class CLIDialogueLoop:
    """CLI对话循环管理器"""

    def __init__(self, scenario: ReviewScenario, llm_client: Optional[Any] = None):
        """
        初始化对话循环

        Args:
            scenario: 场景配置
            llm_client: LLM客户端（可选）
        """
        self.scenario = scenario
        self.conversation_manager = ConversationManager()
        self.dialogue_generator = DialogueGenerator(scenario)
        self.evaluator = AnswerEvaluator(llm_client=llm_client)
        self.llm_client = llm_client

        # 初始化难度适配器、问题分类器、追问深度控制器
        adapter_difficulty = AdapterDifficultyLevel.from_string(scenario.difficulty.name_cn)
        self.difficulty_adapter = DifficultyAdapter(initial_difficulty=adapter_difficulty)
        self.question_classifier = QuestionClassifier()
        self.followup_depth_controller = FollowUpDepthController()
        self.difficulty_change_log: List[Dict[str, str]] = []

        # 存储评估结果
        self.round_evaluations: List[Dict[str, Any]] = []

        # 当前问题
        self.current_question: Optional[Dict[str, Any]] = None
        self.current_round = 0

        # 时间压力模块（当启用时）
        self.timer_controller: Optional[TimerController] = None
        self.time_pressure_notifier: Optional[TimePressureNotifier] = None
        self.time_pressure_evaluation: Optional[TimePressureEvaluation] = None
        self._time_pressure_enabled: bool = False

        # 如果启用时间压力，初始化相关组件
        if scenario.enable_time_pressure:
            self._init_time_pressure()

    def _init_time_pressure(self) -> None:
        """初始化时间压力模块"""
        self._time_pressure_enabled = True

        # 创建计时器配置
        timer_config = TimerConfig(
            per_question_time_limit=self.scenario.time_limit_per_question,
            total_time_limit=self.scenario.time_limit_per_question * self.scenario.max_rounds,
            warning_threshold=0.25,
            critical_threshold=0.10,
        )

        # 初始化计时器
        self.timer_controller = TimerController(timer_config)

        # 初始化提示器
        self.time_pressure_notifier = TimePressureNotifier(
            use_color=True,
            show_progress_bar=True,
            enable_blink=False,
        )

        # 初始化评估器
        self.time_pressure_evaluation = TimePressureEvaluation()

        # 注册计时器回调
        self.timer_controller.register_callback("warning", self._on_time_warning)
        self.timer_controller.register_callback("critical", self._on_time_critical)
        self.timer_controller.register_callback("expired", self._on_time_expired)

    def _on_time_warning(self, stats) -> None:
        """时间警告回调"""
        if self.time_pressure_notifier:
            level = TimePressureLevel.URGENT
            self.time_pressure_notifier.notify(stats)

    def _on_time_critical(self, stats) -> None:
        """时间危急回调"""
        if self.time_pressure_notifier:
            level = TimePressureLevel.CRITICAL
            self.time_pressure_notifier.notify(stats)

    def _on_time_expired(self, stats) -> None:
        """时间到期回调"""
        print("\n【时间到！】")

    def _get_timed_answer(self) -> str:
        """
        获取带计时的用户回答

        Returns:
            用户输入的回答内容
        """
        # 重置计时器并开始计时
        self.timer_controller.reset_question()
        self.timer_controller.start()
        self.time_pressure_notifier.reset()

        # 显示时间压力模式提示
        print(f"\n【时间压力模式】本题限时: {self.scenario.time_limit_per_question}秒")
        print("输入回答后按回车提交，或直接按回车跳到下一题\n")

        # 使用计时器获取回答
        import select
        answer = ""
        start_time = time.time()

        while True:
            # 检查是否超时
            stats = self.timer_controller.check_time()
            if stats.is_per_question_expired:
                # 时间到，自动结束输入
                break

            # 检查是否有输入（使用非阻塞方式）
            if sys.platform == 'win32':
                # Windows 使用 msvcrt
                import msvcrt
                if msvcrt.kbhit():
                    char = msvcrt.getwche()
                    if char == '\r':
                        print()  # 换行
                        break
                    elif char == '\b':  # 退格
                        if answer:
                            answer = answer[:-1]
                    else:
                        answer += char
            else:
                # Unix 使用 select
                import termios
                import tty
                import fcntl
                import os

                # 设置为非阻塞模式
                fd = sys.stdin.fileno()
                old_flags = fcntl.fcntl(fd, fcntl.F_GETFL)
                fcntl.fcntl(fd, fcntl.F_SETFL, old_flags | os.O_NONBLOCK)

                try:
                    if select.select([sys.stdin], [], [], 0.1)[0]:
                        char = sys.stdin.read(1)
                        if char == '\n':
                            print()  # 换行
                            break
                        elif char == '\b':  # 退格
                            if answer:
                                answer = answer[:-1]
                                sys.stdout.write('\b \b')
                                sys.stdout.flush()
                        else:
                            answer += char
                            sys.stdout.write(char)
                            sys.stdout.flush()
                    else:
                        # 更新计时器显示
                        self.time_pressure_notifier.notify(
                            self.timer_controller.check_time()
                        )
                finally:
                    # 恢复阻塞模式
                    fcntl.fcntl(fd, fcntl.F_SETFL, old_flags)

        # 清除计时器显示
        self.time_pressure_notifier.clear_display()

        # 停止计时
        self.timer_controller.stop_question()

        # 返回回答
        return answer

    def _get_timed_answer_simple(self) -> str:
        """
        获取带计时的用户回答（简单轮询版本，兼容所有平台）

        Returns:
            用户输入的回答内容
        """
        # 重置计时器并开始计时
        self.timer_controller.reset_question()
        self.timer_controller.start()
        self.time_pressure_notifier.reset()

        # 显示时间压力模式提示
        print(f"\n【时间压力模式】本题限时: {self.scenario.time_limit_per_question}秒")
        print("输入回答后按回车提交，或直接按回车跳到下一题\n")

        answer = ""
        answer_start_time = time.time()

        while True:
            elapsed = time.time() - answer_start_time

            # 检查是否超时
            stats = self.timer_controller.check_time()
            if stats.is_per_question_expired:
                break

            # 检查输入超时（每0.5秒检查一次）
            remaining = self.scenario.time_limit_per_question - elapsed
            if remaining <= 0:
                break

            # 显示时间（带倒计时）
            mins, secs = divmod(int(remaining), 60)
            time_str = f"\r剩余时间: {mins:02d}:{secs:02d}  "
            sys.stdout.write(time_str)
            sys.stdout.flush()

            # 使用超时读取输入
            import select
            if sys.platform == 'win32':
                import msvcrt
                if msvcrt.kbhit():
                    char = msvcrt.getwche()
                    if char == '\r':
                        print()  # 换行
                        break
                    elif char == '\b':
                        if answer:
                            answer = answer[:-1]
                    else:
                        answer += char
            else:
                if select.select([sys.stdin], [], [], 0.1)[0]:
                    char = sys.stdin.read(1)
                    if char == '\n':
                        print()
                        break
                    elif char == '\b':
                        if answer:
                            answer = answer[:-1]
                            sys.stdout.write('\b \b')
                    else:
                        answer += char

        # 清除时间显示
        sys.stdout.write("\r" + " " * 50 + "\r")
        sys.stdout.flush()

        # 停止计时
        self.timer_controller.stop_question()

        # 如果超时，给出提示
        stats = self.timer_controller.check_time()
        if stats.is_per_question_expired:
            print("【时间到！您已超时】")

        return answer

    def _evaluate_time_pressure(self, question_id: str, answer: str) -> None:
        """
        评估时间压力对回答的影响

        Args:
            question_id: 问题ID
            answer: 用户回答
        """
        if not self._time_pressure_enabled or not self.timer_controller:
            return

        # 记录时序信息
        stats = self.timer_controller.check_time()
        notification_count = (
            self.time_pressure_notifier.get_notification_count()
            if self.time_pressure_notifier else 0
        )

        self.time_pressure_evaluation.record_answer_timing(
            question_id=question_id,
            answer=answer,
            stats=stats,
            notification_count=notification_count,
        )

        # 执行评估
        result = self.time_pressure_evaluation.evaluate()

        # 将评估结果添加到 round_evaluations
        if self.round_evaluations:
            self.round_evaluations[-1]["time_pressure_result"] = result

        # 如果有影响，显示提示
        if result.impact_level.level > 1:  # MODERATE or SEVERE
            print(f"\n【时间压力分析】{result.impact_reason}")
            if result.suggestions:
                print(f"  建议: {result.suggestions[0]}")

    def start(self) -> None:
        """启动对话循环"""
        # 如果启用时间压力模式，显示提示并启动总计时
        if self._time_pressure_enabled and self.timer_controller:
            total_limit = self.scenario.time_limit_per_question * self.scenario.max_rounds
            print(f"\n【时间压力模式已启用】总时间限制: {total_limit}秒")
            self.timer_controller.start_total_timer()

        # 显示会话开始信息
        CLIWelcome.show_session_start(
            scenario_type=self.scenario.scenario_type.value,
            role=self.scenario.review_role.value,
            difficulty=self.scenario.difficulty.name_cn,
            max_rounds=self.scenario.max_rounds,
        )

        # 生成并显示开场白
        intro_message = self.dialogue_generator.generate_intro_message()
        CLIWelcome.show_interview_start(intro_message)

        # 添加系统消息
        self.conversation_manager.add_system_message(
            f"评审类型：{self.scenario.scenario_type.value}，"
            f"角色：{self.scenario.review_role.value}，"
            f"难度：{self.scenario.difficulty.name_cn}"
        )

        # 开始问答循环
        self._run_dialogue_loop()

        # 显示会话结束
        CLIWelcome.show_session_end()

    def _run_dialogue_loop(self) -> None:
        """运行对话循环"""
        while self.current_round < self.scenario.max_rounds:
            self.current_round += 1
            CLIWelcome.show_round_start(self.current_round, self.scenario.max_rounds)

            # 获取下一个问题
            question_data = self.dialogue_generator.select_next_question()
            if not question_data:
                print("\n问题库已用完，演练结束。")
                break

            self.current_question = question_data
            question_text = self.dialogue_generator.format_question_for_display(question_data)

            # 显示问题
            CLIWelcome.show_question(
                question_text,
                question_data.get("difficulty")
            )

            # 添加评审专家问题到对话历史
            self.conversation_manager.add_reviewers_question(
                content=question_text,
                question_id=question_data.get("id"),
                difficulty=question_data.get("difficulty"),
            )

            # 获取用户回答（带时间压力模式）
            if self._time_pressure_enabled and self.timer_controller:
                answer = self._get_timed_answer_simple()
            else:
                answer = CLIWelcome.show_answer_prompt()

            # 检查退出
            if answer.lower() in ["q", "quit", "exit"]:
                print("\n用户主动结束演练。")
                break

            # 空回答处理
            if not answer:
                answer = "(未作答)"
                print("  [系统提示：您未提供回答]")

            # 添加用户回答到对话历史
            self.conversation_manager.add_candidates_answer(answer)

            # 评估时间压力影响（仅在启用时间压力模式时）
            if self._time_pressure_enabled:
                self._evaluate_time_pressure(
                    question_data.get("id", ""),
                    answer
                )

            # 评估回答
            CLIWelcome.show_waiting_message("正在评估回答")
            try:
                evaluation = self.evaluator.evaluate(
                    question=question_text,
                    answer=answer,
                    context={
                        "scenario_type": self.scenario.scenario_type.value,
                        "review_role": self.scenario.review_role.value,
                        "difficulty": self.scenario.difficulty.name_cn,
                        "round": self.current_round,
                    }
                )
            except Exception as e:
                CLIWelcome.clear_waiting()
                print(f"\n评估出错（使用默认评估）：{e}")
                # 使用基础评估
                evaluation = self.evaluator.evaluate(
                    question=question_text,
                    answer=answer,
                )

            CLIWelcome.clear_waiting()

            # 显示即时反馈
            CLIWelcome.show_feedback(evaluation)

            # 使用难度适配器记录回答质量并获取难度变化
            overall_score = evaluation.overall_score
            if overall_score >= 9:
                quality_score = AnswerQualityScore.EXCELLENT
            elif overall_score >= 7:
                quality_score = AnswerQualityScore.GOOD
            elif overall_score >= 5:
                quality_score = AnswerQualityScore.ACCEPTABLE
            else:
                quality_score = AnswerQualityScore.POOR

            transition = self.difficulty_adapter.record_answer_quality(
                quality_score, self.current_round
            )

            difficulty_change = None
            if transition:
                difficulty_change = {
                    "from": transition.from_difficulty.name_cn,
                    "to": transition.to_difficulty.name_cn,
                    "reason": transition.reason,
                }
                self.difficulty_change_log.append(difficulty_change)
                # 更新场景难度 - 使用适配器的难度级别更新场景
                from ..config.review_scenario import DifficultyLevel as ConfigDifficultyLevel
                self.scenario.difficulty = ConfigDifficultyLevel.from_string(transition.to_difficulty.name_cn)
                print(f"\n  [难度调整] {difficulty_change['reason']}")
                print(f"  当前难度：{difficulty_change['to']}")

            # 显示难度适配器统计
            stats = self.difficulty_adapter.get_statistics()
            if stats["consecutive_excellent"] >= 2:
                print(f"  [提示] 已连续{stats['consecutive_excellent']}次优秀回答")
            if stats["consecutive_poor"] >= 2:
                print(f"  [提示] 已连续{stats['consecutive_poor']}次较差回答")

            # 存储评估结果
            self.round_evaluations.append({
                "question": question_text,
                "answer": answer,
                "evaluation": evaluation,
                "question_data": question_data,
                "difficulty_change": difficulty_change,
                "current_difficulty": self.difficulty_adapter.current_difficulty.name_cn,
            })

            # 增加轮次计数
            self.conversation_manager.increment_round()

            # 追问处理
            if self.scenario.enable_follow_up:
                followup, followup_depth = self._handle_followup(question_data, answer, evaluation)
                if followup:
                    CLIWelcome.show_followup_question(followup)

                    # 添加追问到历史
                    self.conversation_manager.add_reviewers_question(
                        content=followup,
                        metadata={"is_followup": True, "depth": followup_depth}
                    )

                    # 获取追问回答
                    followup_answer = CLIWelcome.show_answer_prompt()

                    if followup_answer.lower() not in ["q", "quit", "exit"] and followup_answer.strip():
                        self.conversation_manager.add_candidates_answer(followup_answer)

    def _handle_followup(
        self,
        question_data: Dict[str, Any],
        answer: str,
        evaluation: EvaluationResult,
    ) -> tuple:
        """
        处理追问

        Args:
            question_data: 问题数据
            answer: 用户回答
            evaluation: 当前评估结果

        Returns:
            (追问内容, 追问深度)，None表示不追问
        """
        current_difficulty = self.difficulty_adapter.current_difficulty.name_cn

        # 使用追问深度控制器判断是否可以继续追问
        can_continue, reason = self.followup_depth_controller.can_continue_followup(
            evaluation.overall_score, current_difficulty
        )

        if not can_continue:
            return None, None

        # 获取下一轮追问深度
        next_depth = self.followup_depth_controller.get_next_followup_depth(
            evaluation.overall_score, current_difficulty
        )

        # 生成追问
        followup_text = self.dialogue_generator.generate_followup_based_on_answer(
            question_data, answer
        )

        # 根据追问深度添加个性化提示
        if next_depth.level > 1:
            depth_prompt = self.followup_depth_controller.generate_followup_question(
                next_depth,
                {
                    "original_question": question_data.get("question", ""),
                    "previous_answer": answer,
                    "keywords": question_data.get("keywords", []),
                }
            )
            followup_text = f"{followup_text} {depth_prompt}"

        # 记录追问
        self.followup_depth_controller.record_followup(
            self.current_round,
            next_depth,
            followup_text,
            answered=False,
            quality_score=evaluation.overall_score,
        )

        return followup_text, next_depth.name_cn

    def get_evaluation_summary(self) -> Dict[str, Any]:
        """
        获取评估摘要

        Returns:
            包含评估结果的字典
        """
        return {
            "scenario": {
                "type": self.scenario.scenario_type.value,
                "role": self.scenario.review_role.value,
                "difficulty": self.difficulty_adapter.current_difficulty.name_cn,
            },
            "total_rounds": self.current_round,
            "difficulty_adapter_stats": self.difficulty_adapter.get_statistics(),
            "difficulty_changes": self.difficulty_change_log,
            "followup_stats": self.followup_depth_controller.get_statistics(),
            "evaluations": [
                {
                    "round": i + 1,
                    "question": e["question"],
                    "answer": e["answer"],
                    "evaluation": e["evaluation"],
                    "difficulty_change": e.get("difficulty_change"),
                    "current_difficulty": e.get("current_difficulty"),
                }
                for i, e in enumerate(self.round_evaluations)
            ],
        }

    def get_round_evaluations(self) -> List[Dict[str, Any]]:
        """获取每轮评估结果"""
        return self.round_evaluations