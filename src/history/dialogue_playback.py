"""
对话回放模块

提供历史对话的回放功能，用于复盘学习。
"""

import json
from typing import Dict, Any, List, Optional, Callable

from .history_store import DialogueHistoryStore


class DialoguePlayback:
    """
    对话回放管理器

    提供对话回放功能，支持逐步回放和自动回放。
    """

    def __init__(self, store: Optional[DialogueHistoryStore] = None):
        """
        初始化回放管理器

        Args:
            store: 历史存储管理器（可选，默认创建新实例）
        """
        self.store = store or DialogueHistoryStore()

    def load_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        加载会话数据

        Args:
            session_id: 会话ID

        Returns:
            完整的会话数据，不存在则返回None
        """
        return self.store.export_session_to_dict(session_id)

    def get_dialogue_turns(self, session_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        获取对话轮次列表

        Args:
            session_data: 完整会话数据

        Returns:
            对话轮次列表，每个轮次包含问题和回答
        """
        messages = session_data.get("messages", [])
        evaluations = session_data.get("evaluations", [])

        # 按轮次组织对话
        turns = []
        current_turn = None

        for msg in messages:
            role = msg.get("role")
            round_num = msg.get("round_number", 0)

            if role == "reviewer":
                # 新的评审专家提问
                if current_turn:
                    turns.append(current_turn)

                current_turn = {
                    "round": round_num,
                    "question": msg.get("content", ""),
                    "question_id": msg.get("question_id"),
                    "question_difficulty": msg.get("difficulty"),
                    "question_timestamp": msg.get("timestamp"),
                    "answer": None,
                    "answer_timestamp": None,
                    "evaluation": None,
                }
            elif role == "candidate" and current_turn:
                # 候选人回答
                current_turn["answer"] = msg.get("content", "")
                current_turn["answer_timestamp"] = msg.get("timestamp")

        # 添加最后一轮
        if current_turn:
            turns.append(current_turn)

        # 关联评估数据
        for turn in turns:
            round_num = turn["round"]
            for eval_data in evaluations:
                if eval_data.get("round_number") == round_num:
                    turn["evaluation"] = {
                        "overall_score": eval_data.get("overall_score"),
                        "completeness_score": eval_data.get("completeness_score"),
                        "accuracy_score": eval_data.get("accuracy_score"),
                        "organization_score": eval_data.get("organization_score"),
                        "professionalism_score": eval_data.get("professionalism_score"),
                        "overall_comment": eval_data.get("overall_comment"),
                        "strengths": eval_data.get("strengths"),
                        "weaknesses": eval_data.get("weaknesses"),
                        "difficulty_change": eval_data.get("difficulty_change"),
                    }
                    break

        return turns

    def replay_step_by_step(
        self,
        session_id: str,
        callback: Callable[[Dict[str, Any], int, int], None],
        delay_seconds: float = 0,
    ) -> bool:
        """
        逐步回放对话

        Args:
            session_id: 会话ID
            callback: 每步回调函数，参数为(turn_data, current_step, total_steps)
            delay_seconds: 每步延迟（秒），0表示立即显示

        Returns:
            是否成功回放
        """
        session_data = self.load_session(session_id)
        if session_data is None:
            return False

        turns = self.get_dialogue_turns(session_data)
        total_steps = len(turns)

        if total_steps == 0:
            return False

        for i, turn in enumerate(turns):
            callback(turn, i + 1, total_steps)

        return True

    def replay_automatically(
        self,
        session_id: str,
        on_question: Callable[[str, Dict[str, Any]], None],
        on_answer: Callable[[str, Dict[str, Any]], None],
        on_evaluation: Callable[[Dict[str, Any]], None],
        on_complete: Callable[[Dict[str, Any]], None],
        question_delay: float = 1.0,
        answer_delay: float = 2.0,
        eval_delay: float = 1.5,
    ) -> bool:
        """
        自动回放对话（用于CLI或Web界面）

        Args:
            session_id: 会话ID
            on_question: 问题回调
            on_answer: 回答回调
            on_evaluation: 评估回调
            on_complete: 完成回调
            question_delay: 问题显示后延迟（秒）
            answer_delay: 回答显示后延迟（秒）
            eval_delay: 评估显示后延迟（秒）

        Returns:
            是否成功回放
        """
        session_data = self.load_session(session_id)
        if session_data is None:
            return False

        session_info = session_data.get("session", {})
        turns = self.get_dialogue_turns(session_data)

        if total_steps == 0:
            return False

        total_steps = len(turns)

        for i, turn in enumerate(turns):
            # 显示问题
            on_question(f"[第{turn['round']}轮] {turn['question']}", turn)

            # 显示回答
            if turn.get("answer"):
                on_answer(turn["answer"], turn)

            # 显示评估
            if turn.get("evaluation"):
                on_evaluation(turn["evaluation"])

        # 调用完成回调
        summary = self.generate_replay_summary(session_data, turns)
        on_complete(summary)

        return True

    def generate_replay_summary(
        self,
        session_data: Dict[str, Any],
        turns: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        生成回放摘要

        Args:
            session_data: 完整会话数据
            turns: 对话轮次列表

        Returns:
            回放摘要
        """
        session = session_data.get("session", {})

        # 计算统计
        total_rounds = len(turns)
        answered_rounds = sum(1 for t in turns if t.get("answer"))
        evaluated_rounds = sum(1 for t in turns if t.get("evaluation"))

        # 计算平均分
        scores = [
            t["evaluation"]["overall_score"]
            for t in turns
            if t.get("evaluation") and t["evaluation"].get("overall_score") is not None
        ]
        avg_score = sum(scores) / len(scores) if scores else None

        # 收集亮点和不足
        all_strengths = []
        all_weaknesses = []
        for turn in turns:
            if turn.get("evaluation"):
                strengths = turn["evaluation"].get("strengths", [])
                weaknesses = turn["evaluation"].get("weaknesses", [])
                all_strengths.extend(strengths)
                all_weaknesses.extend(weaknesses)

        # 难度变化
        difficulty_changes = [
            turn["evaluation"]["difficulty_change"]
            for turn in turns
            if turn.get("evaluation") and turn["evaluation"].get("difficulty_change")
        ]

        return {
            "session_id": session.get("session_id"),
            "scenario_type": session.get("scenario_type"),
            "review_role": session.get("review_role"),
            "difficulty": session.get("difficulty"),
            "total_rounds": total_rounds,
            "answered_rounds": answered_rounds,
            "evaluated_rounds": evaluated_rounds,
            "average_score": avg_score,
            "total_strengths": len(all_strengths),
            "total_weaknesses": len(all_weaknesses),
            "common_strengths": list(set(all_strengths))[:5],
            "common_weaknesses": list(set(all_weaknesses))[:5],
            "difficulty_changes": difficulty_changes,
            "created_at": session.get("created_at"),
            "ended_at": session.get("ended_at"),
        }

    def print_replay_to_console(self, session_id: str) -> bool:
        """
        在控制台打印回放内容

        Args:
            session_id: 会话ID

        Returns:
            是否成功
        """
        session_data = self.load_session(session_id)
        if session_data is None:
            print(f"会话 {session_id} 不存在")
            return False

        session = session_data.get("session", {})
        turns = self.get_dialogue_turns(session_data)

        print("\n" + "=" * 60)
        print(f"对话回放 - 会话ID: {session_id}")
        print("=" * 60)
        print(f"场景类型: {session.get('scenario_type')}")
        print(f"被评审角色: {session.get('review_role')}")
        print(f"难度级别: {session.get('difficulty')}")
        print(f"开始时间: {session.get('created_at')}")
        print("-" * 60)

        for turn in turns:
            print(f"\n【第{turn['round']}轮】")
            print(f"难度: {turn.get('question_difficulty', 'N/A')}")
            print(f"\n评审专家提问:")
            print(f"  {turn['question']}")

            if turn.get("answer"):
                print(f"\n候选人回答:")
                print(f"  {turn['answer']}")

            if turn.get("evaluation"):
                eval_data = turn["evaluation"]
                print(f"\n评估结果:")
                print(f"  综合评分: {eval_data.get('overall_score', 'N/A')}/10")

                for dim, score_key in [
                    ("完整性", "completeness_score"),
                    ("准确性", "accuracy_score"),
                    ("条理性", "organization_score"),
                    ("专业性", "professionalism_score"),
                ]:
                    score = eval_data.get(score_key)
                    if score is not None:
                        print(f"  {dim}: {score}/10")

                if eval_data.get("overall_comment"):
                    print(f"\n  评语: {eval_data['overall_comment']}")

                if eval_data.get("strengths"):
                    print(f"  亮点: {', '.join(eval_data['strengths'])}")

                if eval_data.get("weaknesses"):
                    print(f"  不足: {', '.join(eval_data['weaknesses'])}")

            print()

        # 打印摘要
        summary = self.generate_replay_summary(session_data, turns)
        print("-" * 60)
        print("回放摘要:")
        print(f"  总轮次: {summary['total_rounds']}")
        print(f"  已评估轮次: {summary['evaluated_rounds']}")
        if summary["average_score"] is not None:
            print(f"  平均评分: {summary['average_score']:.1f}/10")

        print("=" * 60 + "\n")

        return True

    def export_replay_as_text(self, session_id: str) -> Optional[str]:
        """
        导出会话回放为纯文本

        Args:
            session_id: 会话ID

        Returns:
            回放文本，不存在则返回None
        """
        import io
        from datetime import datetime

        session_data = self.load_session(session_id)
        if session_data is None:
            return None

        session = session_data.get("session", {})
        turns = self.get_dialogue_turns(session_data)

        output = io.StringIO()

        output.write("=" * 60 + "\n")
        output.write(f"评审答辩AI陪练系统 - 对话回放\n")
        output.write(f"会话ID: {session_id}\n")
        output.write("=" * 60 + "\n\n")

        output.write(f"场景配置:\n")
        output.write(f"  场景类型: {session.get('scenario_type')}\n")
        output.write(f"  被评审角色: {session.get('review_role')}\n")
        output.write(f"  难度级别: {session.get('difficulty')}\n")
        output.write(f"  开始时间: {session.get('created_at')}\n")
        output.write(f"  结束时间: {session.get('ended_at', '进行中')}\n\n")

        output.write("-" * 60 + "\n")
        output.write("对话内容:\n")
        output.write("-" * 60 + "\n\n")

        for turn in turns:
            output.write(f"【第{turn['round']}轮】\n")
            output.write(f"问题难度: {turn.get('question_difficulty', 'N/A')}\n\n")
            output.write(f"评审专家:\n{turn['question']}\n\n")

            if turn.get("answer"):
                output.write(f"候选人:\n{turn['answer']}\n\n")

            if turn.get("evaluation"):
                eval_data = turn["evaluation"]
                output.write(f"评估结果:\n")
                output.write(f"  综合评分: {eval_data.get('overall_score', 'N/A')}/10\n")

                for dim, score_key in [
                    ("完整性", "completeness_score"),
                    ("准确性", "accuracy_score"),
                    ("条理性", "organization_score"),
                    ("专业性", "professionalism_score"),
                ]:
                    score = eval_data.get(score_key)
                    if score is not None:
                        output.write(f"  {dim}: {score}/10\n")

                if eval_data.get("overall_comment"):
                    output.write(f"\n  评语: {eval_data['overall_comment']}\n")

                if eval_data.get("strengths"):
                    output.write(f"  亮点: {', '.join(eval_data['strengths'])}\n")

                if eval_data.get("weaknesses"):
                    output.write(f"  不足: {', '.join(eval_data['weaknesses'])}\n")

            output.write("\n" + "-" * 40 + "\n\n")

        # 摘要
        summary = self.generate_replay_summary(session_data, turns)
        output.write("-" * 60 + "\n")
        output.write("回放摘要:\n")
        output.write("-" * 60 + "\n\n")
        output.write(f"总轮次: {summary['total_rounds']}\n")
        output.write(f"已评估轮次: {summary['evaluated_rounds']}\n")

        if summary["average_score"] is not None:
            output.write(f"平均评分: {summary['average_score']:.1f}/10\n")

        if summary["common_strengths"]:
            output.write(f"\n主要亮点:\n")
            for s in summary["common_strengths"]:
                output.write(f"  - {s}\n")

        if summary["common_weaknesses"]:
            output.write(f"\n主要不足:\n")
            for w in summary["common_weaknesses"]:
                output.write(f"  - {w}\n")

        output.write("\n" + "=" * 60 + "\n")
        output.write(f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        return output.getvalue()