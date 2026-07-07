"""
Evaluation entities — for evaluation harness.
"""

from dataclasses import dataclass, asdict
from typing import Optional
import json


@dataclass
class EvaluationQuestion:
    """Represents a question in the evaluation dataset."""
    question_id: str
    question: str
    expected_document_id: str
    expected_section_heading: Optional[str]
    answer_type: str  # e.g., "definition", "procedure", "list"
    category: str


@dataclass
class EvaluationScore:
    """Represents scoring for a single evaluation question."""
    question_id: str
    grounding: float  # 0.0 or 1.0: was expected doc in retrieved nodes?
    coverage: float  # 0.0 or 1.0: were evidence nodes returned?
    latency_ms: float
    answer_present: bool  # did we get an answer_text?
