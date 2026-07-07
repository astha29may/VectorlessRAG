"""
TreeNode entity — represents a node in the hierarchical document tree.
"""

from dataclasses import dataclass, asdict
from typing import Optional
import json


@dataclass
class TreeNode:
    """Represents a single node in the document tree hierarchy."""
    node_id: str
    document_id: str
    parent_node_id: Optional[str]
    level: int
    heading: str
    content_ref: dict  # {"page": int, "offset": Optional[int]}
    summary: str  # first N words of content, deterministically generated
    content_length: int  # byte count of full content


    def to_json(self) -> str:
        """Serialize to JSON."""
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, json_str: str) -> "TreeNode":
        """Deserialize from JSON."""
        data = json.loads(json_str)
        return cls(**data)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "TreeNode":
        """Create from dictionary."""
        return cls(**data)
