"""
Document entity — represents a single PDF document in the corpus.
"""

from dataclasses import dataclass, asdict
from typing import Optional
import json


@dataclass
class Document:
    """Represents a single document in the corpus."""
    document_id: str
    title: str
    source_path: str
    category: str
    doc_type: str
    language: str
    tags: list[str]
    file_size_bytes: int
    created_at: str  # ISO8601
    updated_at: str  # ISO8601

    def to_json(self) -> str:
        """Serialize to JSON."""
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, json_str: str) -> "Document":
        """Deserialize from JSON."""
        data = json.loads(json_str)
        return cls(**data)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Document":
        """Create from dictionary."""
        return cls(**data)
