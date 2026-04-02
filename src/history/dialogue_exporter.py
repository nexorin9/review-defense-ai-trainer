"""
对话导出模块

提供对话历史的导出功能，支持JSON和TXT格式。
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

from .history_store import DialogueHistoryStore
from .dialogue_playback import DialoguePlayback


class DialogueExporter:
    """
    对话导出管理器

    支持导出为JSON和TXT格式。
    """

    def __init__(self, store: Optional[DialogueHistoryStore] = None):
        """
        初始化导出管理器

        Args:
            store: 历史存储管理器（可选，默认创建新实例）
        """
        self.store = store or DialogueHistoryStore()
        self.playback = DialoguePlayback(self.store)

    def export_session_to_json(
        self,
        session_id: str,
        output_path: Optional[str] = None,
        pretty: bool = True,
    ) -> Optional[str]:
        """
        导出会话为JSON格式

        Args:
            session_id: 会话ID
            output_path: 输出文件路径（可选，默认返回JSON字符串）
            pretty: 是否格式化输出

        Returns:
            JSON字符串或文件路径
        """
        session_data = self.store.export_session_to_dict(session_id)
        if session_data is None:
            return None

        indent = 2 if pretty else None
        json_str = json.dumps(session_data, ensure_ascii=False, indent=indent)

        if output_path:
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            output_file.write_text(json_str, encoding="utf-8")
            return str(output_file)

        return json_str

    def export_session_to_txt(
        self,
        session_id: str,
        output_path: Optional[str] = None,
    ) -> Optional[str]:
        """
        导出会话为TXT格式

        Args:
            session_id: 会话ID
            output_path: 输出文件路径（可选，默认返回文本字符串）

        Returns:
            文本字符串或文件路径
        """
        text = self.playback.export_replay_as_text(session_id)
        if text is None:
            return None

        if output_path:
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            output_file.write_text(text, encoding="utf-8")
            return str(output_file)

        return text

    def export_multiple_sessions_to_json(
        self,
        session_ids: List[str],
        output_path: str,
    ) -> str:
        """
        导出多个会话为一个JSON文件

        Args:
            session_ids: 会话ID列表
            output_path: 输出文件路径

        Returns:
            输出文件路径
        """
        sessions_data = []

        for session_id in session_ids:
            data = self.store.export_session_to_dict(session_id)
            if data:
                sessions_data.append(data)

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        json_str = json.dumps(sessions_data, ensure_ascii=False, indent=2)
        output_file.write_text(json_str, encoding="utf-8")

        return str(output_file)

    def export_by_filter_to_json(
        self,
        output_path: str,
        scenario_type: Optional[str] = None,
        review_role: Optional[str] = None,
        is_completed: Optional[bool] = None,
        limit: int = 100,
    ) -> str:
        """
        按筛选条件导出会话为JSON

        Args:
            output_path: 输出文件路径
            scenario_type: 按场景类型筛选
            review_role: 按角色筛选
            is_completed: 按完成状态筛选
            limit: 数量限制

        Returns:
            输出文件路径
        """
        sessions = self.store.get_all_sessions(
            limit=limit,
            scenario_type=scenario_type,
            review_role=review_role,
            is_completed=is_completed,
        )

        sessions_data = []
        for session in sessions:
            session_id = session.get("session_id")
            if session_id:
                data = self.store.export_session_to_dict(session_id)
                if data:
                    sessions_data.append(data)

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        json_str = json.dumps(sessions_data, ensure_ascii=False, indent=2)
        output_file.write_text(json_str, encoding="utf-8")

        return str(output_file)

    def export_summary_report(
        self,
        output_path: Optional[str] = None,
        days: int = 30,
    ) -> str:
        """
        导出摘要报告

        Args:
            output_path: 输出文件路径（可选，默认返回文本）
            days: 统计天数范围

        Returns:
            报告文本或文件路径
        """
        from .history_query import DialogueHistoryQuery

        query = DialogueHistoryQuery(self.store)
        stats = query.get_session_statistics()
        progress = query.get_personal_progress(days=days)

        lines = []
        lines.append("=" * 60)
        lines.append("评审答辩AI陪练系统 - 学习报告")
        lines.append("=" * 60)
        lines.append(f"\n报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"统计周期: 近{days}天\n")

        lines.append("-" * 60)
        lines.append("总体统计")
        lines.append("-" * 60)
        lines.append(f"总会话数: {stats['total_sessions']}")
        lines.append(f"已完成: {stats['completed_sessions']}")
        lines.append(f"未完成: {stats['incomplete_sessions']}")

        if stats['overall_average_score'] is not None:
            lines.append(f"总体平均分: {stats['overall_average_score']:.1f}/10")
        else:
            lines.append("总体平均分: 暂无数据")

        lines.append("\n评分分布:")
        dist = stats['score_distribution']
        lines.append(f"  优秀 (9-10分): {dist['excellent']} 次")
        lines.append(f"  良好 (7-8分): {dist['good']} 次")
        lines.append(f"  一般 (5-6分): {dist['average']} 次")
        lines.append(f"  较差 (<5分): {dist['poor']} 次")

        lines.append("\n" + "-" * 60)
        lines.append("按场景类型统计")
        lines.append("-" * 60)

        for scenario, info in stats['by_scenario_type'].items():
            lines.append(f"\n{scenario}:")
            lines.append(f"  练习次数: {info['count']}")
            if info['average_score'] is not None:
                lines.append(f"  平均评分: {info['average_score']:.1f}/10")
            else:
                lines.append("  平均评分: 暂无")

        lines.append("\n" + "-" * 60)
        lines.append("按角色统计")
        lines.append("-" * 60)

        for role, info in stats['by_review_role'].items():
            lines.append(f"\n{role}:")
            lines.append(f"  练习次数: {info['count']}")
            if info['average_score'] is not None:
                lines.append(f"  平均评分: {info['average_score']:.1f}/10")
            else:
                lines.append("  平均评分: 暂无")

        lines.append("\n" + "-" * 60)
        lines.append("进步轨迹")
        lines.append("-" * 60)
        lines.append(f"练习次数: {progress['total_sessions']}")
        lines.append(f"平均评分: {progress['average_score']:.1f}/10" if progress['average_score'] else "平均评分: 暂无")
        lines.append(f"趋势: {progress['trend']}")

        if progress['sessions']:
            lines.append("\n最近练习记录:")
            for session in progress['sessions'][-10:]:  # 最近10条
                lines.append(
                    f"  {session['date']} | "
                    f"{session['scenario_type']} | "
                    f"评分: {session['score']:.1f}"
                )

        lines.append("\n" + "=" * 60)

        text = "\n".join(lines)

        if output_path:
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            output_file.write_text(text, encoding="utf-8")
            return str(output_file)

        return text

    def import_session_from_json(self, json_path: str) -> Optional[str]:
        """
        从JSON文件导入会话

        Args:
            json_path: JSON文件路径

        Returns:
            导入的会话ID
        """
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return None

        # 兼容两种格式：单个会话和多个会话
        if isinstance(data, list):
            if not data:
                return None
            data = data[0]

        session_data = data.get("session")
        if not session_data:
            return None

        session_id = session_data.get("session_id")
        if not session_id:
            session_id = str(uuid.uuid4())[:8]
            session_data["session_id"] = session_id

        # 保存会话信息
        self.store.save_session(
            session_id=session_id,
            scenario_type=session_data.get("scenario_type", "等级评审"),
            review_role=session_data.get("review_role", "科主任"),
            difficulty=session_data.get("difficulty", "应用"),
            max_rounds=session_data.get("max_rounds", 5),
            enable_follow_up=session_data.get("enable_follow_up", True),
            enable_time_pressure=session_data.get("enable_time_pressure", False),
            total_rounds=session_data.get("total_rounds", 0),
            average_score=session_data.get("average_score"),
            metadata=session_data.get("metadata"),
        )

        # 保存消息
        messages = data.get("messages", [])
        for msg in messages:
            self.store.save_message(
                session_id=session_id,
                message_id=msg.get("message_id", str(uuid.uuid4())[:8]),
                role=msg.get("role", ""),
                content=msg.get("content", ""),
                timestamp=msg.get("timestamp"),
                round_number=msg.get("round_number", 0),
                question_id=msg.get("question_id"),
                difficulty=msg.get("difficulty"),
                metadata=msg.get("metadata"),
            )

        # 保存评估
        evaluations = data.get("evaluations", [])
        for eval_data in evaluations:
            self.store.save_evaluation(
                session_id=session_id,
                round_number=eval_data.get("round_number", 0),
                question=eval_data.get("question", ""),
                answer=eval_data.get("answer", ""),
                overall_score=eval_data.get("overall_score"),
                completeness_score=eval_data.get("completeness_score"),
                accuracy_score=eval_data.get("accuracy_score"),
                organization_score=eval_data.get("organization_score"),
                professionalism_score=eval_data.get("professionalism_score"),
                overall_comment=eval_data.get("overall_comment"),
                strengths=eval_data.get("strengths"),
                weaknesses=eval_data.get("weaknesses"),
                difficulty_change=eval_data.get("difficulty_change"),
                metadata=eval_data.get("metadata"),
            )

        return session_id

    def get_export_formats(self) -> List[str]:
        """
        获取支持的导出格式

        Returns:
            支持的格式列表
        """
        return ["json", "txt"]

    def auto_export_latest(
        self,
        output_dir: str,
        formats: Optional[List[str]] = None,
    ) -> Dict[str, str]:
        """
        自动导出最新会话

        Args:
            output_dir: 输出目录
            formats: 导出格式列表（默认为["json", "txt"]）

        Returns:
            格式到文件路径的映射
        """
        if formats is None:
            formats = ["json", "txt"]

        # 获取最新会话
        sessions = self.store.get_all_sessions(limit=1)
        if not sessions:
            return {}

        session_id = sessions[0].get("session_id")
        if not session_id:
            return {}

        results = {}
        output_path_dir = Path(output_dir)

        if "json" in formats:
            json_path = output_path_dir / f"session_{session_id}.json"
            result = self.export_session_to_json(session_id, str(json_path))
            if result:
                results["json"] = result

        if "txt" in formats:
            txt_path = output_path_dir / f"session_{session_id}.txt"
            result = self.export_session_to_txt(session_id, str(txt_path))
            if result:
                results["txt"] = result

        return results