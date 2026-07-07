"""
Evidence Assembler module (Task R-2).

Composes evidence bundles from selected tree nodes with context breadcrumbs.
Implements graceful truncation when evidence exceeds configured limit.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


@dataclass
class EvidenceBundle:
    """
    A bundle of evidence nodes with metadata.
    
    Consumed by Answer Generator (A-1) and Orchestrator (R-3).
    """
    nodes: List[Dict[str, Any]] = field(default_factory=list)
    total_chars: int = 0
    truncated: bool = False
    
    def to_dict(self):
        """Serialize to dict for JSON output."""
        return {
            "nodes": self.nodes,
            "total_chars": self.total_chars,
            "truncated": self.truncated,
        }


class EvidenceAssembler:
    """
    Assembles evidence bundles from selected tree nodes.
    
    Workflow:
    1. For each selected node_id, fetch the node from store
    2. Extract content snippet (first N words or full content)
    3. Generate breadcrumb path (root > ... > current)
    4. Accumulate in bundle
    5. Truncate gracefully if exceeding max_chars
    6. Mark bundle as truncated if content was cut off
    """
    
    def __init__(self, node_store, max_chars: int = 2000):
        """
        Initialize Evidence Assembler.
        
        Args:
            node_store: Object that provides get_node(node_id) and get_breadcrumb(node_id).
            max_chars: Maximum total characters allowed in evidence bundle.
        """
        self.node_store = node_store
        self.max_chars = max_chars
    
    def assemble(self, node_ids: List[str]) -> EvidenceBundle:
        """
        Assemble an evidence bundle from selected node IDs.
        
        Args:
            node_ids: List of node IDs to include in evidence (in order).
            
        Returns:
            EvidenceBundle with assembled nodes, truncation flag, and char count.
        """
        bundle = EvidenceBundle()
        current_chars = 0
        truncated = False
        
        for node_id in node_ids:
            # Fetch node from store
            node = self.node_store.get_node(node_id)
            if not node:
                # Skip nonexistent nodes
                continue
            
            # Extract snippet (limit to ~500 chars per spec)
            snippet = self._extract_snippet(node.content, max_length=500)
            
            # Generate breadcrumb
            breadcrumb = self.node_store.get_breadcrumb(node_id)
            
            # Build node info
            node_info = {
                "node_id": node_id,
                "document_id": node.document_id,
                "heading": node.heading,
                "content_snippet": snippet,
                "breadcrumb": breadcrumb,
            }
            
            # Check if adding this node would exceed max_chars
            node_size = len(snippet)
            if current_chars + node_size > self.max_chars and len(bundle.nodes) > 0:
                # Truncate: don't add more nodes, mark as truncated
                truncated = True
                break
            
            # Add node to bundle
            bundle.nodes.append(node_info)
            current_chars += node_size
        
        # Finalize bundle
        bundle.total_chars = current_chars
        bundle.truncated = truncated
        
        return bundle
    
    def _extract_snippet(self, content: str, max_length: int = 500) -> str:
        """
        Extract a snippet from content.
        
        Args:
            content: Full node content
            max_length: Maximum snippet length
            
        Returns:
            Snippet with [...] marker if truncated
        """
        if len(content) <= max_length:
            return content
        
        # Truncate at word boundary if possible
        truncated_content = content[:max_length]
        
        # Find last space within limit
        last_space = truncated_content.rfind(' ')
        if last_space > max_length * 0.8:  # Only use if reasonably close
            truncated_content = truncated_content[:last_space]
        
        return truncated_content + "[...]"
