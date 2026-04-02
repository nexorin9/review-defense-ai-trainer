"""
对话历史摘要器

将长对话历史压缩为摘要，减少LLM调用时的token消耗。
"""

import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class DialogueSummary:
    """对话摘要"""
    summary: str  # 摘要文本
    key_points: List[str]  # 关键要点
    topics_covered: List[str]  # 涉及的话题
    overall_quality: str  # 整体质量描述
    rounds_count: int  # 原始轮次数


class DialogueSummarizer:
    """
    对话历史摘要器

    将对话历史压缩为简洁的摘要，用于减少LLM调用时的token消耗。
    """

    # 摘要提示词模板
    SUMMARIZE_PROMPT_TEMPLATE = """请对以下评审对话历史进行摘要：

【对话历史】
{history}

【摘要要求】
1. 用50-100字概括对话主要内容
2. 列出3-5个关键要点
3. 标注涉及的话题（如：科室管理、医疗质量、患者安全等）
4. 简要评价整体回答质量

【输出格式】
请以JSON格式输出：
{{
    "summary": "<摘要文本>",
    "key_points": ["<要点1>", "<要点2>", "<要点3>"],
    "topics_covered": ["<话题1>", "<话题2>"],
    "overall_quality": "<整体质量描述>"
}}"""

    # 简化摘要提示词（用于规则模式）
    SIMPLE_SUMMARIZE_PROMPT = """请对以下评审对话历史进行摘要：

【对话历史】
{history}

请提取：
1. 主要讨论了哪些主题
2. 回答质量如何（好/中/差）
3. 有哪些需要改进的地方

输出JSON格式：
{{
    "summary": "<50字摘要>",
    "key_points": ["<要点1>", "<要点2>"],
    "topics_covered": ["<话题1>"],
    "overall_quality": "<好/中/差>"
}}"""

    def __init__(self, llm_client: Optional[Any] = None):
        """
        初始化摘要器

        Args:
            llm_client: LLM客户端（可选，如果不提供则使用简化摘要）
        """
        self.llm_client = llm_client

    def summarize(
        self,
        messages: List[Dict[str, Any]],
        keep_recent: int = 4,
    ) -> DialogueSummary:
        """
        对对话历史进行摘要

        Args:
            messages: 对话历史消息列表
            keep_recent: 保留最近N轮不做摘要

        Returns:
            DialogueSummary: 摘要结果
        """
        if not messages:
            return DialogueSummary(
                summary="",
                key_points=[],
                topics_covered=[],
                overall_quality="无对话记录",
                rounds_count=0,
            )

        # 如果消息数量少于阈值，直接返回空摘要
        if len(messages) <= keep_recent * 2:
            return DialogueSummary(
                summary="对话轮次较少，无需摘要",
                key_points=[],
                topics_covered=[],
                overall_quality="待评估",
                rounds_count=len(messages) // 2,
            )

        # 分离需要摘要的历史和保留的最近消息
        history_to_summarize = messages[:-keep_recent * 2] if len(messages) > keep_recent * 2 else messages
        recent_messages = messages[-keep_recent * 2:]

        # 构建历史文本
        history_text = self._format_messages_for_summary(history_to_summarize)

        # 调用LLM生成摘要或使用规则生成
        if self.llm_client:
            return self._summarize_with_llm(history_text, len(messages) // 2)
        else:
            return self._summarize_with_rules(history_text, len(messages) // 2)

    def _format_messages_for_summary(
        self,
        messages: List[Dict[str, Any]],
    ) -> str:
        """将消息格式化为摘要输入"""
        lines = []
        current_round = 0

        for msg in messages:
            role = msg.get("role", "")
            content = msg.get("content", "")[:200]  # 截断过长内容

            if role == "reviewer":
                current_round += 1
                lines.append(f"\n【第{current_round}轮 评审提问】")
                lines.append(content)
            elif role == "candidate":
                lines.append(f"【回答】{content}")

        return "\n".join(lines)

    def _summarize_with_llm(
        self,
        history_text: str,
        rounds_count: int,
    ) -> DialogueSummary:
        """使用LLM生成摘要"""
        try:
            prompt = self.SUMMARIZE_PROMPT_TEMPLATE.format(history=history_text)
            response = self.llm_client.invoke(prompt)

            # 解析JSON响应
            json_match = self._extract_json(response)
            if json_match:
                data = json.loads(json_match)
                return DialogueSummary(
                    summary=data.get("summary", ""),
                    key_points=data.get("key_points", []),
                    topics_covered=data.get("topics_covered", []),
                    overall_quality=data.get("overall_quality", "待评估"),
                    rounds_count=rounds_count,
                )

            # JSON解析失败，使用规则摘要
            return self._summarize_with_rules(history_text, rounds_count)

        except Exception:
            return self._summarize_with_rules(history_text, rounds_count)

    def _summarize_with_rules(
        self,
        history_text: str,
        rounds_count: int,
    ) -> DialogueSummary:
        """使用规则生成简化摘要"""
        # 提取关键词
        medical_keywords = [
            "制度", "流程", "管理", "规范", "标准", "质量", "安全",
            "记录", "培训", "考核", "监测", "评估", "改进",
            "危急值", "院感", "输血", "药品", "护理", "医嘱",
            "科室", "人员", "设备", "应急", "预案",
        ]

        topics = []
        for keyword in medical_keywords:
            if keyword in history_text:
                topics.append(keyword)

        # 估算回答质量（基于长度）
        answer_lengths = [
            len(msg.get("content", ""))
            for msg in []
            if msg.get("role") == "candidate"
        ]
        avg_length = sum(answer_lengths) / len(answer_lengths) if answer_lengths else 0

        if avg_length > 100:
            quality = "良好"
        elif avg_length > 50:
            quality = "中等"
        else:
            quality = "需改进"

        summary = f"对话{rounds_count}轮，涉及{'、'.join(topics[:5]) if topics else '一般性问题'}。整体回答质量{quality}。"

        return DialogueSummary(
            summary=summary,
            key_points=[f"涉及话题：{'、'.join(topics[:3]) if topics else '一般性'}"],
            topics_covered=topics[:5],
            overall_quality=quality,
            rounds_count=rounds_count,
        )

    def _extract_json(self, text: str) -> Optional[str]:
        """从文本中提取JSON"""
        import re
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            return json_match.group()
        return None

    def get_context_for_llm(
        self,
        messages: List[Dict[str, Any]],
        summary: Optional[DialogueSummary] = None,
        max_recent: int = 4,
    ) -> List[Dict[str, str]]:
        """
        获取用于LLM的优化上下文

        如果有摘要，则返回摘要+最近消息；否则返回最近消息。

        Args:
            messages: 完整对话历史
            summary: 已有的摘要
            max_recent: 保留最近N轮消息

        Returns:
            List[Dict[str, str]]: 优化后的上下文消息
        """
        # 如果有摘要，在前面添加摘要作为系统消息
        context = []

        if summary and summary.summary:
            summary_msg = f"【对话摘要】{summary.summary}"
            if summary.key_points:
                summary_msg += f"\n关键要点：{'；'.join(summary.key_points)}"
            if summary.topics_covered:
                summary_msg += f"\n涉及话题：{'、'.join(summary.topics_covered)}"
            context.append({"role": "system", "content": summary_msg})

        # 添加最近的消息
        recent = messages[-max_recent * 2:] if messages else []
        for msg in recent:
            context.append({
                "role": msg.get("role", ""),
                "content": msg.get("content", ""),
            })

        return context

    def should_summarize(
        self,
        message_count: int,
        summary_threshold: int = 10,
    ) -> bool:
        """
        判断是否应该进行摘要

        Args:
            message_count: 当前消息数量
            summary_threshold: 触发摘要的阈值

        Returns:
            bool: 是否应该摘要
        """
        return message_count >= summary_threshold * 2  # 每轮2条消息（问答）