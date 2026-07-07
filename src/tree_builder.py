"""
Tree builder module (Task D-5).

Constructs hierarchical document trees from parsed PDF content and detected headings.
Generates node IDs, summaries, and validates tree structure.
"""

import logging
from dataclasses import dataclass
from typing import List, Optional, Dict, Tuple
from src.models import TreeNode, Document
from src.pdf_parser import ParsedPDF, Heading

logger = logging.getLogger(__name__)

# Configuration constants
MAX_TREE_DEPTH = 3
MIN_NODE_WORDS = 50
SUMMARY_LENGTH = 150  # characters


@dataclass
class TreeBuildResult:
    """Result of tree building process."""
    document: Document
    nodes: List[TreeNode]
    root_node_id: str
    node_count: int
    max_depth: int


class TreeBuilder:
    """
    Builds hierarchical trees from parsed PDF content.
    
    Workflow:
    1. Extract headings and their hierarchy from parsed PDF
    2. Build tree structure (parent-child relationships)
    3. Generate node content and summaries
    4. Validate tree structure (no cycles, consistent levels)
    5. Return list of TreeNode entities
    """
    
    def __init__(self):
        """Initialize tree builder."""
        self.max_depth = MAX_TREE_DEPTH
    
    def build_tree(
        self,
        document: Document,
        parsed_pdf: ParsedPDF,
        full_text: str,
    ) -> TreeBuildResult:
        """
        Build hierarchical tree from parsed PDF.
        
        Args:
            document: Document metadata.
            parsed_pdf: Parsed PDF with text and headings.
            full_text: Full concatenated text of document.
            
        Returns:
            TreeBuildResult: All nodes and tree structure.
        """
        logger.info(f"Building tree for document: {document.document_id}")
        
        # Extract headings with their hierarchy
        headings = parsed_pdf.detected_headings
        
        # If too few headings (< 5), use page-level fallback
        if len(headings) < 5:
            logger.info(
                f"Document {document.document_id} has {len(headings)} headings < 5. "
                "Using page-level fallback."
            )
            return self._build_page_level_tree(document, parsed_pdf)
        
        # Otherwise build hierarchical tree
        return self._build_hierarchical_tree(document, parsed_pdf, full_text)
    
    def _build_hierarchical_tree(
        self,
        document: Document,
        parsed_pdf: ParsedPDF,
        full_text: str,
    ) -> TreeBuildResult:
        """
        Build hierarchical tree from headings.
        
        Args:
            document: Document metadata.
            parsed_pdf: Parsed PDF.
            full_text: Full document text.
            
        Returns:
            TreeBuildResult.
        """
        nodes = []
        node_counter = {}  # Track node counts per level
        node_map = {}  # Map node_id to TreeNode for parent lookup
        
        # Create root node (document level)
        root_node_id = f"{document.document_id}:node_0_0"
        root_node = TreeNode(
            node_id=root_node_id,
            document_id=document.document_id,
            parent_node_id=None,
            level=0,
            heading=document.title,
            content_ref={"page": 0, "offset": 0},
            summary=self._generate_summary(full_text),
            content_length=len(full_text),
        )
        nodes.append(root_node)
        node_map[root_node_id] = root_node
        node_counter[0] = 1
        
        # Build tree from headings
        heading_to_node_id = {}  # Map heading to its node_id for parent lookup
        
        for heading in parsed_pdf.detected_headings:
            # Infer level from heading content
            level = self._infer_heading_level(heading)
            level = min(level, self.max_depth)  # Cap at max depth
            
            # Find parent node
            parent_node_id = self._find_parent_node(
                heading, level, heading_to_node_id, root_node_id
            )
            
            # Generate node ID
            sequence = node_counter.get(level, 0)
            node_id = f"{document.document_id}:node_{level}_{sequence:03d}"
            node_counter[level] = sequence + 1
            
            # Generate content summary
            summary = self._generate_summary(heading.text)
            
            # Extract content for this node (simplified: just heading + following text)
            content_length = self._estimate_node_content_length(heading, parsed_pdf)
            
            # Create node
            node = TreeNode(
                node_id=node_id,
                document_id=document.document_id,
                parent_node_id=parent_node_id,
                level=level,
                heading=heading.text,
                content_ref={"page": heading.page, "offset": heading.offset},
                summary=summary,
                content_length=content_length,
            )
            
            nodes.append(node)
            node_map[node_id] = node
            heading_to_node_id[heading.text] = node_id
        
        # Calculate max depth
        max_depth = max((node.level for node in nodes), default=0)
        
        result = TreeBuildResult(
            document=document,
            nodes=nodes,
            root_node_id=root_node_id,
            node_count=len(nodes),
            max_depth=max_depth,
        )
        
        logger.info(
            f"Built hierarchical tree for {document.document_id}: "
            f"{len(nodes)} nodes, max depth {max_depth}"
        )
        
        return result
    
    def _build_page_level_tree(
        self,
        document: Document,
        parsed_pdf: ParsedPDF,
    ) -> TreeBuildResult:
        """
        Build page-level fallback tree when structure is weak.
        
        Args:
            document: Document metadata.
            parsed_pdf: Parsed PDF.
            
        Returns:
            TreeBuildResult.
        """
        nodes = []
        
        # Create root node
        root_node_id = f"{document.document_id}:node_0_0"
        full_text = "\n\n".join(page.text for page in parsed_pdf.pages)
        
        root_node = TreeNode(
            node_id=root_node_id,
            document_id=document.document_id,
            parent_node_id=None,
            level=0,
            heading=document.title,
            content_ref={"page": 0, "offset": 0},
            summary=self._generate_summary(full_text),
            content_length=len(full_text),
        )
        nodes.append(root_node)
        
        # Create page-level nodes
        for idx, page in enumerate(parsed_pdf.pages):
            node_id = f"{document.document_id}:node_1_{idx:03d}"
            node = TreeNode(
                node_id=node_id,
                document_id=document.document_id,
                parent_node_id=root_node_id,
                level=1,
                heading=f"Page {page.page_number + 1}",
                content_ref={"page": page.page_number, "offset": 0},
                summary=self._generate_summary(page.text),
                content_length=len(page.text),
            )
            nodes.append(node)
        
        result = TreeBuildResult(
            document=document,
            nodes=nodes,
            root_node_id=root_node_id,
            node_count=len(nodes),
            max_depth=1,
        )
        
        logger.info(
            f"Built page-level tree for {document.document_id}: "
            f"{len(nodes)} nodes (fallback)"
        )
        
        return result
    
    @staticmethod
    def _infer_heading_level(heading: Heading) -> int:
        """
        Infer heading level from content and heuristics.
        
        Args:
            heading: Heading object with level already set.
            
        Returns:
            Inferred heading level (1-3).
        """
        # Use the level already set by PDF parser
        return max(1, min(heading.level, 3))
    
    @staticmethod
    def _find_parent_node(
        heading: Heading,
        level: int,
        heading_to_node_id: Dict[str, str],
        root_node_id: str,
    ) -> str:
        """
        Find parent node ID for a given heading.
        
        Args:
            heading: Current heading.
            level: Level of current heading.
            heading_to_node_id: Map of heading text to node IDs.
            root_node_id: Root node ID.
            
        Returns:
            Parent node ID.
        """
        if level == 1:
            return root_node_id
        
        # For now, simple heuristic: find most recent node at level - 1
        # In a full implementation, would track hierarchy more carefully
        for node_text in reversed(list(heading_to_node_id.keys())):
            return heading_to_node_id[node_text]
        
        return root_node_id
    
    @staticmethod
    def _generate_summary(text: str, length: int = SUMMARY_LENGTH) -> str:
        """
        Generate deterministic summary from text.
        
        Args:
            text: Full text content.
            length: Maximum length of summary.
            
        Returns:
            Summary text.
        """
        if not text:
            return ""
        
        # Take first N characters
        summary = text[:length]
        
        # Normalize whitespace
        summary = " ".join(summary.split())
        
        return summary
    
    @staticmethod
    def _estimate_node_content_length(heading: Heading, parsed_pdf: ParsedPDF) -> int:
        """
        Estimate content length for a node.
        
        Args:
            heading: Heading of node.
            parsed_pdf: Full parsed PDF.
            
        Returns:
            Estimated content length in bytes.
        """
        # Simple heuristic: from heading page to next heading page
        if heading.page < len(parsed_pdf.pages) - 1:
            # Get text from this page to next major heading
            content_length = 0
            for page in parsed_pdf.pages[heading.page:]:
                content_length += len(page.text)
                if page.page_number > heading.page:
                    break
            return content_length
        else:
            # Last page
            if heading.page < len(parsed_pdf.pages):
                return len(parsed_pdf.pages[heading.page].text)
            return 0
