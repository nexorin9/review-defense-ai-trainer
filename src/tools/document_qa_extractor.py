"""
文档问答抽取器

从评审标准文档中自动抽取问答对，支持LLM辅助抽取。
"""

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any


@dataclass
class ExtractedQA:
    """抽取的问答对"""
    question: str
    answer: str
    category: str
    difficulty: str
    source: str
    keywords: List[str] = field(default_factory=list)
    confidence: float = 0.0  # 0-1 抽取置信度


class DocumentQAExtractor:
    """
    文档问答抽取器

    从评审标准文档（txt/md/json格式）中抽取结构化问答对。
    支持LLM辅助抽取和规则抽取两种模式。
    """

    # LLM抽取提示词模板
    EXTRACTION_PROMPT_TEMPLATE = """你是一位医院评审专家。请从以下评审标准文档中抽取问答对。

【文档内容】
{content}

【抽取要求】
1. 每组问答对应一个具体的评审检查点
2. 问题应该简洁明确，便于候选人理解和回答
3. 回答应该符合等级医院评审或飞检的标准回答要求
4. 每个问答对需要标注：
   - category: 问题类别（如"科室管理"、"医疗质量"、"患者安全"等）
   - difficulty: 难度级别（基础/应用/分析）
   - keywords: 关键词列表（3-5个）

【输出格式】
请以JSON数组格式输出，示例：
[
    {{
        "question": "问题内容",
        "answer": "标准回答内容",
        "category": "类别",
        "difficulty": "难度",
        "keywords": ["关键词1", "关键词2"]
    }}
]

请直接输出JSON，不要有其他内容。"""

    # 规则抽取正则模式
    QA_PATTERNS = [
        # 模式1: "问：xxx 答：xxx"
        re.compile(r'问[：:]\s*(.+?)\s*[答回答]\s*[:：]\s*(.+?)(?=\n\s*问|$)', re.DOTALL),
        # 模式2: "Q: xxx A: xxx"
        re.compile(r'Q\s*:\s*(.+?)\s*A\s*:\s*(.+?)(?=\n\s*Q|$)', re.DOTALL | re.IGNORECASE),
        # 模式3: "1. xxx（问题）...【回答】xxx"
        re.compile(r'\d+[.、]\s*([^【】\n]+?)\s*【?回答】?\s*[:：]?\s*(.+?)(?=\n\s*\d+|$)', re.DOTALL),
        # 模式4: "xxx？...答：xxx"
        re.compile(r'([^？?\n]+[？?])\s*答[：:]\s*(.+?)(?=\n[^答\s]|$)', re.DOTALL),
    ]

    # 类别关键词映射
    CATEGORY_KEYWORDS = {
        "科室管理": ["科室", "管理", "制度", "培训", "人员", "绩效"],
        "医疗质量": ["质量", "病历", "规范", "合理用药", "路径"],
        "患者安全": ["安全", "跌倒", "压疮", "危急值", "输血", "院感"],
        "护理管理": ["护理", "分级", "巡视", "交接", "护患"],
        "药事管理": ["药品", "药物", "处方", "调剂", "合理用药"],
        "设备设施": ["设备", "器械", "急救", "维护", "计量"],
        "教学科研": ["教学", "科研", "培训", "继教", "实习生"],
    }

    # 难度关键词映射
    DIFFICULTY_KEYWORDS = {
        "基础": ["是什么", "有哪些", "如何定义", "基本原则"],
        "应用": ["如何执行", "如何落实", "具体措施", "流程是什么"],
        "分析": ["如何分析", "如何改进", "原因是什么", "如何优化"],
    }

    def __init__(
        self,
        llm_client: Optional[Any] = None,
        default_category: str = "科室管理",
        default_difficulty: str = "应用",
    ):
        """
        初始化抽取器

        Args:
            llm_client: LLM客户端（可选，如果不提供则使用规则抽取）
            default_category: 默认问题类别
            default_difficulty: 默认难度级别
        """
        self.llm_client = llm_client
        self.default_category = default_category
        self.default_difficulty = default_difficulty

    def extract_from_file(
        self,
        file_path: str,
        use_llm: bool = True,
    ) -> List[ExtractedQA]:
        """
        从文件抽取问答对

        Args:
            file_path: 文件路径
            use_llm: 是否优先使用LLM抽取

        Returns:
            抽取的问答对列表
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")

        content = path.read_text(encoding="utf-8")

        # 根据文件扩展名选择方法
        if path.suffix.lower() in [".json"]:
            return self._extract_from_json(content, use_llm)
        else:
            return self._extract_from_text(content, use_llm)

    def extract_from_text(
        self,
        content: str,
        use_llm: bool = True,
    ) -> List[ExtractedQA]:
        """
        从文本内容抽取问答对

        Args:
            content: 文本内容
            use_llm: 是否优先使用LLM抽取

        Returns:
            抽取的问答对列表
        """
        if use_llm and self.llm_client:
            return self._extract_with_llm(content)
        else:
            return self._extract_with_rules(content)

    def _extract_with_llm(self, content: str) -> List[ExtractedQA]:
        """使用LLM抽取问答对"""
        # 如果内容过长，分段处理
        max_chars = 4000
        if len(content) > max_chars:
            segments = self._split_content(content, max_chars)
            all_results = []
            for segment in segments:
                results = self._extract_segment_with_llm(segment)
                all_results.extend(results)
            return all_results
        else:
            return self._extract_segment_with_llm(content)

    def _split_content(self, content: str, max_chars: int) -> List[str]:
        """将内容分割为多个段落"""
        paragraphs = content.split("\n\n")
        segments = []
        current_segment = ""

        for para in paragraphs:
            if len(current_segment) + len(para) <= max_chars:
                current_segment += para + "\n\n"
            else:
                if current_segment:
                    segments.append(current_segment.strip())
                current_segment = para + "\n\n"

        if current_segment:
            segments.append(current_segment.strip())

        return segments

    def _extract_segment_with_llm(self, content: str) -> List[ExtractedQA]:
        """使用LLM从段落抽取问答对"""
        prompt = self.EXTRACTION_PROMPT_TEMPLATE.format(content=content)

        try:
            response = self.llm_client.invoke(prompt)
            return self._parse_llm_response(response, source=content[:100])
        except Exception as e:
            # LLM抽取失败，降级到规则抽取
            return self._extract_with_rules(content, error_msg=str(e))

    def _parse_llm_response(self, response: str, source: str = "") -> List[ExtractedQA]:
        """解析LLM响应"""
        try:
            # 提取JSON
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = json.loads(response)

            results = []
            for item in data:
                if "question" in item and "answer" in item:
                    results.append(ExtractedQA(
                        question=item["question"],
                        answer=item["answer"],
                        category=item.get("category", self.default_category),
                        difficulty=item.get("difficulty", self.default_difficulty),
                        keywords=item.get("keywords", []),
                        source=source,
                        confidence=0.9,  # LLM抽取置信度较高
                    ))

            return results

        except json.JSONDecodeError:
            # JSON解析失败
            return []

    def _extract_with_rules(
        self,
        content: str,
        error_msg: Optional[str] = None,
    ) -> List[ExtractedQA]:
        """使用规则抽取问答对"""
        results = []

        for pattern in self.QA_PATTERNS:
            matches = pattern.findall(content)
            for question, answer in matches:
                question = question.strip()
                answer = answer.strip()

                if len(question) < 5 or len(answer) < 5:
                    continue

                # 自动判断类别
                category = self._infer_category(content)
                difficulty = self._infer_difficulty(question)

                # 提取关键词
                keywords = self._extract_keywords(question + " " + answer)

                results.append(ExtractedQA(
                    question=question,
                    answer=answer,
                    category=category,
                    difficulty=difficulty,
                    keywords=keywords,
                    source=content[:100],
                    confidence=0.6,  # 规则抽取置信度中等
                ))

        # 去重
        seen = set()
        unique_results = []
        for qa in results:
            key = qa.question[:50]
            if key not in seen:
                seen.add(key)
                unique_results.append(qa)

        return unique_results

    def _infer_category(self, content: str) -> str:
        """推断内容类别"""
        content_lower = content.lower()

        max_score = 0
        inferred_category = self.default_category

        for category, keywords in self.CATEGORY_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in content_lower)
            if score > max_score:
                max_score = score
                inferred_category = category

        return inferred_category

    def _infer_difficulty(self, question: str) -> str:
        """推断问题难度"""
        question_lower = question.lower()

        for difficulty, keywords in self.DIFFICULTY_KEYWORDS.items():
            if any(kw in question_lower for kw in keywords):
                return difficulty

        return self.default_difficulty

    def _extract_keywords(self, text: str, max_keywords: int = 5) -> List[str]:
        """提取关键词"""
        # 医疗领域常用关键词
        medical_keywords = [
            "制度", "流程", "管理", "规范", "标准", "质量", "安全",
            "记录", "培训", "考核", "监测", "评估", "改进",
            "危急值", "院感", "输血", "药品", "护理", "医嘱",
            "病历", "会诊", "查房", "处方", "医嘱", "手术",
            "急诊", "ICU", "病房", "门诊", "患者", "家属",
            "科室", "医务科", "护理部", "药剂科", "检验科",
            "DRG", "DIP", "临床路径", "主诊断", "入组",
            "身份识别", "跌倒", "压疮", "用药安全", "手术核查",
        ]

        found = [kw for kw in medical_keywords if kw in text]
        return found[:max_keywords]

    def _extract_from_json(
        self,
        content: str,
        use_llm: bool = True,
    ) -> List[ExtractedQA]:
        """从JSON格式文档抽取"""
        try:
            data = json.loads(content)
        except json.JSONDecodeError:
            return []

        results = []

        # 如果是知识库格式，直接提取
        if isinstance(data, dict) and "categories" in data:
            for category_name, category_data in data.get("categories", {}).items():
                questions = category_data.get("questions", [])
                for qa in questions:
                    results.append(ExtractedQA(
                        question=qa.get("question", ""),
                        answer=qa.get("answer", ""),
                        category=category_name,
                        difficulty=qa.get("difficulty", self.default_difficulty),
                        keywords=qa.get("keywords", []),
                        source="json_import",
                        confidence=1.0,
                    ))

        # 如果是问答对数组
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    results.append(ExtractedQA(
                        question=item.get("question", ""),
                        answer=item.get("answer", ""),
                        category=item.get("category", self.default_category),
                        difficulty=item.get("difficulty", self.default_difficulty),
                        keywords=item.get("keywords", []),
                        source="json_import",
                        confidence=1.0,
                    ))

        return results

    def save_to_file(
        self,
        qa_list: List[ExtractedQA],
        output_path: str,
        format: str = "json",
    ) -> None:
        """
        保存抽取结果到文件

        Args:
            qa_list: 问答对列表
            output_path: 输出文件路径
            format: 输出格式（json或txt）
        """
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        if format == "json":
            data = [
                {
                    "question": qa.question,
                    "answer": qa.answer,
                    "category": qa.category,
                    "difficulty": qa.difficulty,
                    "keywords": qa.keywords,
                    "confidence": qa.confidence,
                }
                for qa in qa_list
            ]
            path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        else:
            # TXT格式
            lines = []
            for i, qa in enumerate(qa_list, 1):
                lines.append(f"【{i}】{qa.category} - {qa.difficulty}")
                lines.append(f"问：{qa.question}")
                lines.append(f"答：{qa.answer}")
                lines.append(f"关键词：{', '.join(qa.keywords)}")
                lines.append("")

            path.write_text("\n".join(lines), encoding="utf-8")

    def get_extraction_stats(self, qa_list: List[ExtractedQA]) -> Dict[str, Any]:
        """获取抽取统计信息"""
        stats = {
            "total": len(qa_list),
            "by_category": {},
            "by_difficulty": {},
            "avg_confidence": 0.0,
            "timestamp": datetime.now().isoformat(),
        }

        if not qa_list:
            return stats

        total_confidence = 0.0
        for qa in qa_list:
            # 按类别统计
            stats["by_category"][qa.category] = (
                stats["by_category"].get(qa.category, 0) + 1
            )
            # 按难度统计
            stats["by_difficulty"][qa.difficulty] = (
                stats["by_difficulty"].get(qa.difficulty, 0) + 1
            )
            total_confidence += qa.confidence

        stats["avg_confidence"] = total_confidence / len(qa_list)

        return stats