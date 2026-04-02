"""
知识库合并工具

合并多个知识库文件，支持去重和冲突处理。
"""

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Set, Tuple


@dataclass
class MergeResult:
    """合并结果"""
    merged_count: int
    duplicate_count: int
    conflict_count: int
    skipped_count: int
    output_path: str
    statistics: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """导出为字典"""
        return {
            "merged_count": self.merged_count,
            "duplicate_count": self.duplicate_count,
            "conflict_count": self.conflict_count,
            "skipped_count": self.skipped_count,
            "output_path": self.output_path,
            "statistics": self.statistics,
        }


class KnowledgeMerger:
    """
    知识库合并工具

    合并多个评审知识库文件，支持：
    - 按类别合并
    - 自动去重（基于问题相似度）
    - 冲突检测与处理
    - 导出为统一格式
    """

    # 合并策略
    MERGE_STRATEGIES = ["keep_first", "keep_last", "keep_longest", "keep_shortest"]

    # 相似度阈值
    SIMILARITY_THRESHOLD = 0.85

    def __init__(
        self,
        merge_strategy: str = "keep_first",
        similarity_threshold: float = 0.85,
    ):
        """
        初始化合并工具

        Args:
            merge_strategy: 冲突解决策略
            similarity_threshold: 相似度阈值（超过则视为重复）
        """
        self.merge_strategy = merge_strategy
        self.similarity_threshold = similarity_threshold

    def merge_files(
        self,
        input_paths: List[str],
        output_path: str,
        conflict_strategy: Optional[str] = None,
    ) -> MergeResult:
        """
        合并多个知识库文件

        Args:
            input_paths: 输入文件路径列表
            output_path: 输出文件路径
            conflict_strategy: 冲突解决策略（覆盖构造参数）

        Returns:
            MergeResult: 合并结果
        """
        strategy = conflict_strategy or self.merge_strategy
        if strategy not in self.MERGE_STRATEGIES:
            raise ValueError(f"无效的合并策略: {strategy}")

        # 收集所有问答对
        all_qa_list = []
        sources = {}

        for path_str in input_paths:
            path = Path(path_str)
            if not path.exists():
                continue

            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                qa_list = self._extract_qa_list(data)
                all_qa_list.extend(qa_list)
                sources[str(path)] = len(qa_list)
            except Exception as e:
                print(f"读取文件失败 {path_str}: {e}")

        # 去重
        unique_qa, duplicate_count = self._deduplicate(all_qa_list)

        # 检测冲突
        conflicts = self._detect_conflicts(unique_qa)

        # 解决冲突
        resolved_qa, conflict_count = self._resolve_conflicts(unique_qa, conflicts, strategy)

        # 导出
        self._export_to_file(resolved_qa, output_path)

        # 统计
        statistics = self._generate_statistics(resolved_qa, sources)

        return MergeResult(
            merged_count=len(resolved_qa),
            duplicate_count=duplicate_count,
            conflict_count=conflict_count,
            skipped_count=0,
            output_path=output_path,
            statistics=statistics,
        )

    def merge_directories(
        self,
        input_dirs: List[str],
        output_path: str,
        pattern: str = "*.json",
    ) -> MergeResult:
        """
        合并目录下所有知识库文件

        Args:
            input_dirs: 输入目录列表
            output_path: 输出文件路径
            pattern: 文件匹配模式

        Returns:
            MergeResult: 合并结果
        """
        input_paths = []

        for dir_str in input_dirs:
            dir_path = Path(dir_str)
            if dir_path.is_dir():
                for file_path in dir_path.glob(pattern):
                    input_paths.append(str(file_path))

        return self.merge_files(input_paths, output_path)

    def add_to_knowledge_base(
        self,
        knowledge_base_path: str,
        new_qa_list: List[Dict[str, Any]],
        output_path: Optional[str] = None,
    ) -> MergeResult:
        """
        向现有知识库添加新的问答对

        Args:
            knowledge_base_path: 现有知识库路径
            new_qa_list: 新问答对列表
            output_path: 输出路径（如果为None则覆盖原文件）

        Returns:
            MergeResult: 合并结果
        """
        # 读取现有知识库
        existing_qa = []
        try:
            data = json.loads(Path(knowledge_base_path).read_text(encoding="utf-8"))
            existing_qa = self._extract_qa_list(data)
        except Exception:
            pass

        # 合并
        combined_qa = existing_qa + new_qa_list

        # 去重
        unique_qa, duplicate_count = self._deduplicate(combined_qa)

        # 检测冲突
        conflicts = self._detect_conflicts(unique_qa)

        # 解决冲突
        resolved_qa, conflict_count = self._resolve_conflicts(
            unique_qa, conflicts, self.merge_strategy
        )

        # 导出
        out_path = output_path or knowledge_base_path
        self._export_to_file(resolved_qa, out_path)

        return MergeResult(
            merged_count=len(resolved_qa),
            duplicate_count=duplicate_count,
            conflict_count=conflict_count,
            skipped_count=0,
            output_path=out_path,
        )

    def _extract_qa_list(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从知识库数据中提取问答对列表"""
        qa_list = []

        # 兼容标准格式
        if isinstance(data, dict) and "categories" in data:
            for category_name, category_data in data.get("categories", {}).items():
                questions = category_data.get("questions", [])
                for qa in questions:
                    qa_with_category = qa.copy()
                    qa_with_category["category"] = category_name
                    qa_list.append(qa_with_category)

        # 兼容问答对数组格式
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict) and "question" in item:
                    qa_list.append(item)

        return qa_list

    def _deduplicate(
        self,
        qa_list: List[Dict[str, Any]],
    ) -> Tuple[List[Dict[str, Any]], int]:
        """去重，返回去重后的列表和去重数量"""
        unique_qa = []
        duplicate_count = 0

        for qa in qa_list:
            is_duplicate = False

            for existing_qa in unique_qa:
                similarity = self._calculate_similarity(qa, existing_qa)
                if similarity >= self.SIMILARITY_THRESHOLD:
                    is_duplicate = True
                    duplicate_count += 1
                    break

            if not is_duplicate:
                unique_qa.append(qa)

        return unique_qa, duplicate_count

    def _calculate_similarity(
        self,
        qa1: Dict[str, Any],
        qa2: Dict[str, Any],
    ) -> float:
        """计算两个问答对的相似度"""
        q1 = qa1.get("question", "")
        q2 = qa2.get("question", "")

        # 使用简单的词重叠率
        words1 = set(self._normalize_text(q1))
        words2 = set(self._normalize_text(q2))

        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        return len(intersection) / len(union)

    def _normalize_text(self, text: str) -> List[str]:
        """规范化文本"""
        # 去除标点，转小写，分词
        text = re.sub(r'[^\w\s]', '', text.lower())
        return text.split()

    def _detect_conflicts(
        self,
        qa_list: List[Dict[str, Any]],
    ) -> List[Tuple[int, int, str]]:
        """
        检测冲突（相同问题不同回答）

        Returns:
            冲突列表 [(index1, index2, conflict_type), ...]
        """
        conflicts = []

        for i in range(len(qa_list)):
            for j in range(i + 1, len(qa_list)):
                q1 = qa_list[i].get("question", "")
                q2 = qa_list[j].get("question", "")

                similarity = self._calculate_similarity(
                    qa_list[i], qa_list[j]
                )

                if similarity >= self.SIMILARITY_THRESHOLD:
                    a1 = qa_list[i].get("answer", "")
                    a2 = qa_list[j].get("answer", "")

                    # 如果回答也不同，视为冲突
                    if a1 != a2:
                        conflicts.append((i, j, "different_answers"))

        return conflicts

    def _resolve_conflicts(
        self,
        qa_list: List[Dict[str, Any]],
        conflicts: List[Tuple[int, int, str]],
        strategy: str,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """解决冲突"""
        # 标记需要删除的索引
        to_remove = set()

        for i, j, conflict_type in conflicts:
            if i in to_remove or j in to_remove:
                continue

            qa1 = qa_list[i]
            qa2 = qa_list[j]

            # 根据策略选择保留哪个
            if strategy == "keep_first":
                to_remove.add(j)
            elif strategy == "keep_last":
                to_remove.add(i)
            elif strategy == "keep_longest":
                if len(qa1.get("answer", "")) >= len(qa2.get("answer", "")):
                    to_remove.add(j)
                else:
                    to_remove.add(i)
            elif strategy == "keep_shortest":
                if len(qa1.get("answer", "")) <= len(qa2.get("answer", "")):
                    to_remove.add(j)
                else:
                    to_remove.add(i)

        # 构建结果
        resolved = [
            qa for idx, qa in enumerate(qa_list)
            if idx not in to_remove
        ]

        return resolved, len(conflicts)

    def _export_to_file(
        self,
        qa_list: List[Dict[str, Any]],
        output_path: str,
    ) -> None:
        """导出到文件"""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        # 转换为标准格式
        categories = {}

        for qa in qa_list:
            category = qa.get("category", "其他")
            if category not in categories:
                categories[category] = {
                    "description": category,
                    "questions": [],
                }

            # 生成ID
            qa_id = qa.get("id", f"qa_{len(categories[category]['questions']) + 1:04d}")

            categories[category]["questions"].append({
                "id": qa_id,
                "question": qa.get("question", ""),
                "answer": qa.get("answer", ""),
                "difficulty": qa.get("difficulty", "应用"),
                "keywords": qa.get("keywords", []),
            })

        output_data = {
            "description": "评审知识库",
            "categories": categories,
            "generated_at": datetime.now().isoformat(),
            "total_questions": len(qa_list),
        }

        path.write_text(
            json.dumps(output_data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _generate_statistics(
        self,
        qa_list: List[Dict[str, Any]],
        sources: Dict[str, int],
    ) -> Dict[str, Any]:
        """生成统计信息"""
        by_category = {}
        by_difficulty = {"基础": 0, "应用": 0, "分析": 0}

        for qa in qa_list:
            category = qa.get("category", "其他")
            by_category[category] = by_category.get(category, 0) + 1

            difficulty = qa.get("difficulty", "应用")
            if difficulty in by_difficulty:
                by_difficulty[difficulty] += 1

        return {
            "total": len(qa_list),
            "by_category": by_category,
            "by_difficulty": by_difficulty,
            "sources": sources,
            "generated_at": datetime.now().isoformat(),
        }

    def compare_knowledge_bases(
        self,
        base_path: str,
        new_path: str,
    ) -> Dict[str, Any]:
        """
        比较两个知识库的差异

        Returns:
            差异报告
        """
        # 读取两个知识库
        base_qa = self._extract_qa_list(
            json.loads(Path(base_path).read_text(encoding="utf-8"))
        )
        new_qa = self._extract_qa_list(
            json.loads(Path(new_path).read_text(encoding="utf-8"))
        )

        # 去重后的集合
        base_unique, _ = self._deduplicate(base_qa)
        new_unique, _ = self._deduplicate(new_qa)

        # 找出新增和删除的
        base_questions = {qa.get("question", "") for qa in base_unique}
        new_questions = {qa.get("question", "") for qa in new_unique}

        added = new_questions - base_questions
        removed = base_questions - new_questions

        return {
            "base_total": len(base_unique),
            "new_total": len(new_unique),
            "added_count": len(added),
            "removed_count": len(removed),
            "added_questions": list(added)[:10],  # 限制数量
            "removed_questions": list(removed)[:10],
        }