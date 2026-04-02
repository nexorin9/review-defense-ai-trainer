"""
评审知识库扩展工具

提供文档问答抽取、问答质量校验和知识库合并功能。
"""

from .document_qa_extractor import DocumentQAExtractor
from .qa_validator import QAValidator, QAValidationResult
from .knowledge_merger import KnowledgeMerger, MergeResult

__all__ = [
    "DocumentQAExtractor",
    "QAValidator",
    "QAValidationResult",
    "KnowledgeMerger",
    "MergeResult",
]