"""
Answer entity — represents the final answer with evidence and confidence.
Aligns with AnswerContract.md.
"""

from dataclasses import dataclass, asdict, field
from typing import Optional
import json
from datetime import datetime, timezone


@dataclass
class EvidenceNode:
    """Represents a single evidence node within an answer bundle."""
    node_id: str
    document_id: str
    heading: str
    content_snippet: str  # <= 500 chars
    breadcrumb: str  # e.g., "Manual > Chapter 1 > Section 1.2"


@dataclass
class EvidenceBundle:
    """Represents the evidence bundle supporting an answer."""
    nodes: list[EvidenceNode]
    total_chars: int
    truncated: bool = False


@dataclass
class AnswerMetadata:
    """Represents LLM and generation metadata."""
    llm_model: str  # e.g., "gpt-4", "local-llama"
    llm_latency_ms: float
    answer_generation_latency_ms: float
    constraint_violations: int = 0
    was_constrained: bool = False


@dataclass
class Answer:
    """Final answer entity as defined in AnswerContract."""
    answer_id: str
    question: str
    answer_text: str
    evidence_node_ids: list[str]
    evidence_bundle: EvidenceBundle
    confidence_score: float  # 0.0-1.0
    confidence_level: str  # "high", "medium", "low"
    generation_metadata: AnswerMetadata
    question_id: Optional[str] = None
    confidence_rationale: Optional[str] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"))

    def to_json(self) -> str:
        """Serialize to JSON."""
        data = asdict(self)
        return json.dumps(data)

    @classmethod
    def from_json(cls, json_str: str) -> "Answer":
        """Deserialize from JSON."""
        data = json.loads(json_str)
        # Convert nested dicts to typed objects
        if "evidence_bundle" in data:
            bundle_data = data["evidence_bundle"]
            nodes = [EvidenceNode(**node) for node in bundle_data["nodes"]]
            data["evidence_bundle"] = EvidenceBundle(
                nodes=nodes,
                total_chars=bundle_data["total_chars"],
                truncated=bundle_data.get("truncated", False),
            )
        if "generation_metadata" in data:
            meta_data = data["generation_metadata"]
            data["generation_metadata"] = AnswerMetadata(**meta_data)
        return cls(**data)

    def to_dict(self) -> dict:
        """Convert to dictionary (for JSON serialization)."""
        return asdict(self)

    @property
    def is_high_confidence(self) -> bool:
        """Check if confidence is high (>= 0.75)."""
        return self.confidence_score >= 0.75

    @property
    def is_medium_confidence(self) -> bool:
        """Check if confidence is medium [0.50, 0.75)."""
        return 0.50 <= self.confidence_score < 0.75

    @property
    def is_low_confidence(self) -> bool:
        """Check if confidence is low (< 0.50)."""
        return self.confidence_score < 0.50
