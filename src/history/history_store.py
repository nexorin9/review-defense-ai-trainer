"""
对话历史存储模块

使用SQLite存储对话历史记录。
"""

import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional


class DialogueHistoryStore:
    """
    对话历史存储管理器

    使用SQLite存储对话会话和消息。
    """

    def __init__(self, db_path: Optional[str] = None):
        """
        初始化存储管理器

        Args:
            db_path: 数据库文件路径（默认为 data/dialogue_history.db）
        """
        if db_path is None:
            # 默认使用项目根目录下的 data/dialogue_history.db
            project_root = Path(__file__).parent.parent.parent
            db_path = project_root / "data" / "dialogue_history.db"

        self.db_path = str(db_path)
        self._ensure_db_dir()
        self._init_database()

    def _ensure_db_dir(self) -> None:
        """确保数据库目录存在"""
        db_dir = Path(self.db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_database(self) -> None:
        """初始化数据库表结构"""
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 创建会话表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dialogue_sessions (
                    session_id TEXT PRIMARY KEY,
                    scenario_type TEXT NOT NULL,
                    review_role TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    max_rounds INTEGER DEFAULT 5,
                    enable_follow_up INTEGER DEFAULT 1,
                    enable_time_pressure INTEGER DEFAULT 0,
                    total_rounds INTEGER DEFAULT 0,
                    average_score REAL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    ended_at TEXT,
                    is_completed INTEGER DEFAULT 0,
                    metadata TEXT
                )
            """)

            # 创建消息表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS dialogue_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    message_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    round_number INTEGER DEFAULT 0,
                    question_id TEXT,
                    difficulty TEXT,
                    metadata TEXT,
                    FOREIGN KEY (session_id) REFERENCES dialogue_sessions(session_id)
                )
            """)

            # 创建评估结果表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS round_evaluations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    round_number INTEGER NOT NULL,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    overall_score REAL,
                    completeness_score REAL,
                    accuracy_score REAL,
                    organization_score REAL,
                    professionalism_score REAL,
                    overall_comment TEXT,
                    strengths TEXT,
                    weaknesses TEXT,
                    difficulty_change TEXT,
                    evaluated_at TEXT NOT NULL,
                    metadata TEXT,
                    FOREIGN KEY (session_id) REFERENCES dialogue_sessions(session_id)
                )
            """)

            # 创建索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_session_id
                ON dialogue_messages(session_id)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_evaluations_session_id
                ON round_evaluations(session_id)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_sessions_created_at
                ON dialogue_sessions(created_at)
            """)

            conn.commit()

    def save_session(
        self,
        session_id: str,
        scenario_type: str,
        review_role: str,
        difficulty: str,
        max_rounds: int = 5,
        enable_follow_up: bool = True,
        enable_time_pressure: bool = False,
        total_rounds: int = 0,
        average_score: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        保存会话信息

        Args:
            session_id: 会话ID
            scenario_type: 场景类型
            review_role: 被评审角色
            difficulty: 难度级别
            max_rounds: 最大轮次
            enable_follow_up: 是否启用追问
            enable_time_pressure: 是否启用时间压力
            total_rounds: 实际完成轮次
            average_score: 平均评分
            metadata: 额外元数据
        """
        now = datetime.now().isoformat()

        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 尝试更新，如果不存在则插入
            cursor.execute("""
                INSERT OR REPLACE INTO dialogue_sessions
                (session_id, scenario_type, review_role, difficulty, max_rounds,
                 enable_follow_up, enable_time_pressure, total_rounds, average_score,
                 created_at, updated_at, is_completed, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
            """, (
                session_id,
                scenario_type,
                review_role,
                difficulty,
                max_rounds,
                1 if enable_follow_up else 0,
                1 if enable_time_pressure else 0,
                total_rounds,
                average_score,
                now,
                now,
                json.dumps(metadata, ensure_ascii=False) if metadata else None,
            ))

            conn.commit()

    def update_session(
        self,
        session_id: str,
        total_rounds: Optional[int] = None,
        average_score: Optional[float] = None,
        is_completed: Optional[bool] = None,
    ) -> None:
        """
        更新会话信息

        Args:
            session_id: 会话ID
            total_rounds: 总轮次
            average_score: 平均评分
            is_completed: 是否完成
        """
        now = datetime.now().isoformat()
        updates = ["updated_at = ?"]
        values = [now]

        if total_rounds is not None:
            updates.append("total_rounds = ?")
            values.append(total_rounds)

        if average_score is not None:
            updates.append("average_score = ?")
            values.append(average_score)

        if is_completed is not None:
            updates.append("is_completed = ?")
            values.append(1 if is_completed else 0)
            if is_completed:
                updates.append("ended_at = ?")
                values.append(now)

        values.append(session_id)

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                f"UPDATE dialogue_sessions SET {', '.join(updates)} WHERE session_id = ?",
                values
            )
            conn.commit()

    def save_message(
        self,
        session_id: str,
        message_id: str,
        role: str,
        content: str,
        timestamp: Optional[str] = None,
        round_number: int = 0,
        question_id: Optional[str] = None,
        difficulty: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        保存对话消息

        Args:
            session_id: 会话ID
            message_id: 消息ID
            role: 角色（reviewer/candidate/system）
            content: 消息内容
            timestamp: 时间戳
            round_number: 轮次
            question_id: 问题ID
            difficulty: 难度
            metadata: 额外元数据
        """
        if timestamp is None:
            timestamp = datetime.now().isoformat()

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO dialogue_messages
                (session_id, message_id, role, content, timestamp, round_number,
                 question_id, difficulty, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                message_id,
                role,
                content,
                timestamp,
                round_number,
                question_id,
                difficulty,
                json.dumps(metadata, ensure_ascii=False) if metadata else None,
            ))
            conn.commit()

    def save_evaluation(
        self,
        session_id: str,
        round_number: int,
        question: str,
        answer: str,
        overall_score: float,
        completeness_score: Optional[float] = None,
        accuracy_score: Optional[float] = None,
        organization_score: Optional[float] = None,
        professionalism_score: Optional[float] = None,
        overall_comment: Optional[str] = None,
        strengths: Optional[List[str]] = None,
        weaknesses: Optional[List[str]] = None,
        difficulty_change: Optional[Dict[str, str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        保存评估结果

        Args:
            session_id: 会话ID
            round_number: 轮次
            question: 问题
            answer: 回答
            overall_score: 综合评分
            completeness_score: 完整性评分
            accuracy_score: 准确性评分
            organization_score: 条理性评分
            professionalism_score: 专业性评分
            overall_comment: 总体评语
            strengths: 亮点
            weaknesses: 不足
            difficulty_change: 难度变化
            metadata: 额外元数据
        """
        evaluated_at = datetime.now().isoformat()

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO round_evaluations
                (session_id, round_number, question, answer, overall_score,
                 completeness_score, accuracy_score, organization_score, professionalism_score,
                 overall_comment, strengths, weaknesses, difficulty_change, evaluated_at, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                session_id,
                round_number,
                question,
                answer,
                overall_score,
                completeness_score,
                accuracy_score,
                organization_score,
                professionalism_score,
                overall_comment,
                json.dumps(strengths, ensure_ascii=False) if strengths else None,
                json.dumps(weaknesses, ensure_ascii=False) if weaknesses else None,
                json.dumps(difficulty_change, ensure_ascii=False) if difficulty_change else None,
                evaluated_at,
                json.dumps(metadata, ensure_ascii=False) if metadata else None,
            ))
            conn.commit()

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        获取会话信息

        Args:
            session_id: 会话ID

        Returns:
            会话信息字典，不存在则返回None
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM dialogue_sessions WHERE session_id = ?",
                (session_id,)
            )
            row = cursor.fetchone()

            if row is None:
                return None

            return dict(row)

    def get_messages(self, session_id: str) -> List[Dict[str, Any]]:
        """
        获取会话的所有消息

        Args:
            session_id: 会话ID

        Returns:
            消息列表
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM dialogue_messages WHERE session_id = ? ORDER BY timestamp",
                (session_id,)
            )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_evaluations(self, session_id: str) -> List[Dict[str, Any]]:
        """
        获取会话的所有评估结果

        Args:
            session_id: 会话ID

        Returns:
            评估结果列表
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM round_evaluations WHERE session_id = ? ORDER BY round_number",
                (session_id,)
            )
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_all_sessions(
        self,
        limit: int = 50,
        offset: int = 0,
        scenario_type: Optional[str] = None,
        review_role: Optional[str] = None,
        is_completed: Optional[bool] = None,
    ) -> List[Dict[str, Any]]:
        """
        获取所有会话（支持分页和筛选）

        Args:
            limit: 每页数量
            offset: 偏移量
            scenario_type: 按场景类型筛选
            review_role: 按角色筛选
            is_completed: 按完成状态筛选

        Returns:
            会话列表
        """
        conditions = []
        values = []

        if scenario_type:
            conditions.append("scenario_type = ?")
            values.append(scenario_type)

        if review_role:
            conditions.append("review_role = ?")
            values.append(review_role)

        if is_completed is not None:
            conditions.append("is_completed = ?")
            values.append(1 if is_completed else 0)

        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        query = f"""
            SELECT * FROM dialogue_sessions
            {where_clause}
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """
        values.extend([limit, offset])

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, values)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def count_sessions(
        self,
        scenario_type: Optional[str] = None,
        review_role: Optional[str] = None,
        is_completed: Optional[bool] = None,
    ) -> int:
        """
        统计会话数量

        Args:
            scenario_type: 按场景类型筛选
            review_role: 按角色筛选
            is_completed: 按完成状态筛选

        Returns:
            会话数量
        """
        conditions = []
        values = []

        if scenario_type:
            conditions.append("scenario_type = ?")
            values.append(scenario_type)

        if review_role:
            conditions.append("review_role = ?")
            values.append(review_role)

        if is_completed is not None:
            conditions.append("is_completed = ?")
            values.append(1 if is_completed else 0)

        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                f"SELECT COUNT(*) FROM dialogue_sessions {where_clause}",
                values
            )
            return cursor.fetchone()[0]

    def delete_session(self, session_id: str) -> bool:
        """
        删除会话及其所有关联数据

        Args:
            session_id: 会话ID

        Returns:
            是否删除成功
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 删除消息
            cursor.execute(
                "DELETE FROM dialogue_messages WHERE session_id = ?",
                (session_id,)
            )

            # 删除评估
            cursor.execute(
                "DELETE FROM round_evaluations WHERE session_id = ?",
                (session_id,)
            )

            # 删除会话
            cursor.execute(
                "DELETE FROM dialogue_sessions WHERE session_id = ?",
                (session_id,)
            )

            conn.commit()

            return cursor.rowcount > 0

    def export_session_to_dict(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        将会话导出为字典格式（包含会话、消息和评估）

        Args:
            session_id: 会话ID

        Returns:
            包含完整会话数据的字典，不存在则返回None
        """
        session = self.get_session(session_id)
        if session is None:
            return None

        messages = self.get_messages(session_id)
        evaluations = self.get_evaluations(session_id)

        # 转换消息中的JSON字段
        for msg in messages:
            if msg.get("metadata"):
                msg["metadata"] = json.loads(msg["metadata"])

        # 转换评估中的JSON字段
        for eval_data in evaluations:
            if eval_data.get("strengths"):
                eval_data["strengths"] = json.loads(eval_data["strengths"])
            if eval_data.get("weaknesses"):
                eval_data["weaknesses"] = json.loads(eval_data["weaknesses"])
            if eval_data.get("difficulty_change"):
                eval_data["difficulty_change"] = json.loads(eval_data["difficulty_change"])
            if eval_data.get("metadata"):
                eval_data["metadata"] = json.loads(eval_data["metadata"])

        # 转换会话中的JSON字段
        if session.get("metadata"):
            session["metadata"] = json.loads(session["metadata"])

        # 转换布尔值
        session["enable_follow_up"] = bool(session.get("enable_follow_up"))
        session["enable_time_pressure"] = bool(session.get("enable_time_pressure"))
        session["is_completed"] = bool(session.get("is_completed"))

        return {
            "session": session,
            "messages": messages,
            "evaluations": evaluations,
        }

    def close(self) -> None:
        """关闭数据库连接"""
        # SQLite连接会在垃圾回收时自动关闭，这里无需额外操作
        pass