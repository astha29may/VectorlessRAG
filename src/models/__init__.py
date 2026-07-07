"""
Data models for Vectorless RAG POC.

Core entities:
- Document: represents a single PDF document
- TreeNode: represents a node in the document tree hierarchy
- EvidenceBundle: represents evidence selected for answer generation
- Answer: represents the final answer with confidence and evidence
"""

from .document import Document
from .tree_node import TreeNode
from .evaluation import EvaluationQuestion, EvaluationScore
from .answer import Answer, AnswerMetadata, EvidenceNode

__all__ = [
    "Document",
    "TreeNode",
    "EvaluationQuestion",
    "EvaluationScore",
    "Answer",
    "AnswerMetadata",
    "EvidenceNode",
]
