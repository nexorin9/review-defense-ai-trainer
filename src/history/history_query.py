"""
对话历史查询模块

提供按时间、场景、角色等维度查询对话历史的功能。
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple

from .history_store import DialogueHistoryStore


class DialogueHistoryQuery:
    """
    对话历史查询器

    支持多种查询维度和组合查询。
    """

    def __init__(self, store: Optional[DialogueHistoryStore] = None):
        """
        初始化查询器

        Args:
            store: 历史存储管理器（可选，默认创建新实例）
        """
        self.store = store or DialogueHistoryStore()

    def query_by_time_range(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        按时间范围查询

        Args:
            start_time: 开始时间
            end_time: 结束时间
            limit: 返回数量限制

        Returns:
            会话列表
        """
        sessions = self.store.get_all_sessions(limit=limit)

        if start_time:
            start_iso = start_time.isoformat()
            sessions = [s for s in sessions if s.get("created_at", "") >= start_iso]

        if end_time:
            end_iso = end_time.isoformat()
            sessions = [s for s in sessions if s.get("created_at", "") <= end_iso]

        return sessions

    def query_by_scenario_type(
        self,
        scenario_type: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        按场景类型查询

        Args:
            scenario_type: 场景类型（如"等级评审"、"飞检"）
            limit: 返回数量限制

        Returns:
            会话列表
        """
        return self.store.get_all_sessions(
            limit=limit,
            scenario_type=scenario_type,
        )

    def query_by_role(
        self,
        review_role: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        按被评审角色查询

        Args:
            review_role: 被评审角色（如"科主任"、"护士长"）
            limit: 返回数量限制

        Returns:
            会话列表
        """
        return self.store.get_all_sessions(
            limit=limit,
            review_role=review_role,
        )

    def query_by_score_range(
        self,
        min_score: Optional[float] = None,
        max_score: Optional[float] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        按评分范围查询

        Args:
            min_score: 最低评分
            max_score: 最高评分
            limit: 返回数量限制

        Returns:
            会话列表
        """
        all_sessions = self.store.get_all_sessions(limit=1000)

        filtered = []
        for session in all_sessions:
            avg_score = session.get("average_score")
            if avg_score is None:
                continue

            if min_score is not None and avg_score < min_score:
                continue

            if max_score is not None and avg_score > max_score:
                continue

            filtered.append(session)

            if len(filtered) >= limit:
                break

        return filtered

    def query_recent(
        self,
        days: int = 7,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        查询最近N天的会话

        Args:
            days: 天数
            limit: 返回数量限制

        Returns:
            会话列表
        """
        start_time = datetime.now() - timedelta(days=days)
        return self.query_by_time_range(start_time=start_time, limit=limit)

    def query_completed(
        self,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        查询已完成的会话

        Args:
            limit: 返回数量限制

        Returns:
            会话列表
        """
        return self.store.get_all_sessions(
            limit=limit,
            is_completed=True,
        )

    def query_incomplete(
        self,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        查询未完成的会话

        Args:
            limit: 返回数量限制

        Returns:
            会话列表
        """
        return self.store.get_all_sessions(
            limit=limit,
            is_completed=False,
        )

    def get_session_statistics(self) -> Dict[str, Any]:
        """
        获取会话统计信息

        Returns:
            统计信息字典
        """
        all_sessions = self.store.get_all_sessions(limit=10000)

        # 按场景类型统计
        by_scenario = {}
        for session in all_sessions:
            scenario = session.get("scenario_type", "未知")
            if scenario not in by_scenario:
                by_scenario[scenario] = {"count": 0, "total_score": 0, "scored_count": 0}
            by_scenario[scenario]["count"] += 1

            avg_score = session.get("average_score")
            if avg_score is not None:
                by_scenario[scenario]["total_score"] += avg_score
                by_scenario[scenario]["scored_count"] += 1

        # 计算各场景平均分
        for scenario in by_scenario:
            info = by_scenario[scenario]
            if info["scored_count"] > 0:
                info["average_score"] = info["total_score"] / info["scored_count"]
            else:
                info["average_score"] = None

        # 按角色统计
        by_role = {}
        for session in all_sessions:
            role = session.get("review_role", "未知")
            if role not in by_role:
                by_role[role] = {"count": 0, "total_score": 0, "scored_count": 0}
            by_role[role]["count"] += 1

            avg_score = session.get("average_score")
            if avg_score is not None:
                by_role[role]["total_score"] += avg_score
                by_role[role]["scored_count"] += 1

        # 计算各角色平均分
        for role in by_role:
            info = by_role[role]
            if info["scored_count"] > 0:
                info["average_score"] = info["total_score"] / info["scored_count"]
            else:
                info["average_score"] = None

        # 总体统计
        total_count = len(all_sessions)
        completed_count = sum(1 for s in all_sessions if s.get("is_completed"))
        incomplete_count = total_count - completed_count

        # 计算总体平均分
        scored_sessions = [s for s in all_sessions if s.get("average_score") is not None]
        overall_avg_score = None
        if scored_sessions:
            overall_avg_score = sum(s["average_score"] for s in scored_sessions) / len(scored_sessions)

        # 评分分布
        score_distribution = {
            "excellent": 0,  # 9-10
            "good": 0,       # 7-8
            "average": 0,    # 5-6
            "poor": 0,       # <5
        }

        for session in scored_sessions:
            score = session["average_score"]
            if score >= 9:
                score_distribution["excellent"] += 1
            elif score >= 7:
                score_distribution["good"] += 1
            elif score >= 5:
                score_distribution["average"] += 1
            else:
                score_distribution["poor"] += 1

        return {
            "total_sessions": total_count,
            "completed_sessions": completed_count,
            "incomplete_sessions": incomplete_count,
            "overall_average_score": overall_avg_score,
            "by_scenario_type": by_scenario,
            "by_review_role": by_role,
            "score_distribution": score_distribution,
        }

    def search_by_keyword(
        self,
        keyword: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        在对话内容中搜索关键词

        Args:
            keyword: 搜索关键词
            limit: 返回数量限制

        Returns:
            匹配的会话列表（包含匹配的消息）
        """
        all_sessions = self.store.get_all_sessions(limit=1000)
        results = []

        for session in all_sessions:
            session_id = session.get("session_id")
            if not session_id:
                continue

            messages = self.store.get_messages(session_id)

            # 搜索匹配的消息
            matching_messages = []
            for msg in messages:
                if keyword.lower() in msg.get("content", "").lower():
                    matching_messages.append({
                        "message_id": msg.get("message_id"),
                        "role": msg.get("role"),
                        "content": msg.get("content"),
                        "timestamp": msg.get("timestamp"),
                    })

            if matching_messages:
                result = dict(session)
                result["matching_messages"] = matching_messages
                results.append(result)

                if len(results) >= limit:
                    break

        return results

    def get_personal_progress(
        self,
        review_role: Optional[str] = None,
        days: int = 30,
    ) -> Dict[str, Any]:
        """
        获取个人进步轨迹

        Args:
            review_role: 按角色筛选
            days: 时间范围（天）

        Returns:
            进步轨迹数据
        """
        start_time = datetime.now() - timedelta(days=days)
        sessions = self.query_by_time_range(start_time=start_time, limit=1000)

        if review_role:
            sessions = [s for s in sessions if s.get("review_role") == review_role]

        # 按时间排序
        sessions = sorted(sessions, key=lambda s: s.get("created_at", ""))

        # 计算进步指标
        progress_data = []
        cumulative_score = 0
        count = 0

        for session in sessions:
            avg_score = session.get("average_score")
            if avg_score is None:
                continue

            count += 1
            cumulative_score += avg_score

            progress_data.append({
                "session_id": session.get("session_id"),
                "date": session.get("created_at", "")[:10],
                "score": avg_score,
                "cumulative_avg": cumulative_score / count,
                "scenario_type": session.get("scenario_type"),
                "difficulty": session.get("difficulty"),
            })

        # 计算趋势
        trend = "stable"
        if len(progress_data) >= 3:
            first_half_avg = sum(p["score"] for p in progress_data[:len(progress_data)//2]) / (len(progress_data)//2)
            second_half_avg = sum(p["score"] for p in progress_data[len(progress_data)//2:]) / (len(progress_data) - len(progress_data)//2)

            if second_half_avg - first_half_avg > 0.5:
                trend = "improving"
            elif first_half_avg - second_half_avg > 0.5:
                trend = "declining"

        return {
            "total_sessions": count,
            "period_days": days,
            "average_score": cumulative_score / count if count > 0 else None,
            "trend": trend,
            "sessions": progress_data,
        }