"""
Tree Search Engine (Task T-1).

Implements BFS-based traversal with weighted candidate scoring.
Consumes TreeSchema from Data lane and produces TreeSearchResult.
"""

import time
from dataclasses import dataclass, field
from typing import List, Optional, Set, Dict, Any
from collections import defaultdict


@dataclass
class TreeSearchQuery:
    """
    Input query for tree search.
    
    Consumed by TreeSearchEngine; produced by QuestionAnalyzer.
    """
    query_id: str
    question: str
    keywords: List[str]
    tag_filters: Optional[List[str]] = None
    document_ids: Optional[List[str]] = None
    max_depth: int = 3
    max_candidates: int = 20
    scoring_weights: Optional[Dict[str, float]] = None
    timestamp: str = ""
    
    def __post_init__(self):
        """Validate query."""
        if not self.query_id or not self.query_id.strip():
            raise ValueError("query_id cannot be empty")
        if not self.keywords or len(self.keywords) == 0:
            raise ValueError("keywords must be non-empty")
        if self.max_depth < 1 or self.max_depth > 3:
            raise ValueError("max_depth must be in [1, 3]")
        if self.max_candidates < 1 or self.max_candidates > 50:
            raise ValueError("max_candidates must be in [1, 50]")
        
        # Set defaults
        if self.tag_filters is None:
            self.tag_filters = []
        if self.document_ids is None:
            self.document_ids = []
        if self.scoring_weights is None:
            self.scoring_weights = {
                "heading_match": 0.4,
                "tag_match": 0.3,
                "lm_judgment": 0.3,
            }


@dataclass
class CandidateNode:
    """
    Candidate node returned from search (result record).
    """
    node_id: str
    document_id: str
    heading: str
    level: int
    parent_node_id: Optional[str]
    summary: str
    rank: int
    relevance_score: float
    score_breakdown: Dict[str, float] = field(default_factory=dict)


@dataclass
class TreeSearchResult:
    """
    Output of tree search.
    
    Consumed by Evidence Assembler (R-2) and Answer Generator (A-1).
    """
    query_id: str
    candidate_nodes: List[CandidateNode]
    total_candidates_evaluated: int = 0
    search_latency_ms: float = 0.0
    
    def to_dict(self):
        """Serialize to dict."""
        return {
            "query_id": self.query_id,
            "candidate_nodes": [
                {
                    "node_id": n.node_id,
                    "document_id": n.document_id,
                    "heading": n.heading,
                    "level": n.level,
                    "parent_node_id": n.parent_node_id,
                    "summary": n.summary,
                    "rank": n.rank,
                    "relevance_score": n.relevance_score,
                    "score_breakdown": n.score_breakdown,
                }
                for n in self.candidate_nodes
            ],
            "total_candidates_evaluated": self.total_candidates_evaluated,
            "search_latency_ms": self.search_latency_ms,
        }


class TreeSearchEngine:
    """
    Implements BFS-based tree search with weighted candidate scoring.
    
    Workflow:
    1. BFS traversal from document roots up to max_depth
    2. Candidate collection (all nodes within depth limit)
    3. Filtering by tag_filters and document_ids (optional)
    4. Scoring by heading match + tag match + LM judgment
    5. Reranking by relevance score (descending)
    6. Return top max_candidates
    """
    
    def __init__(self, tree_store, lm_judge=None):
        """
        Initialize TreeSearchEngine.
        
        Args:
            tree_store: Object that implements get_root_nodes, get_node, get_children.
            lm_judge: Optional callable that judges relevance using LLM.
                     Signature: lm_judge(node, question) -> float [0.0, 1.0]
        """
        self.tree_store = tree_store
        self.lm_judge = lm_judge
    
    def search(self, query: TreeSearchQuery) -> TreeSearchResult:
        """
        Execute a tree search query.
        
        Args:
            query: TreeSearchQuery with keywords, filters, depth limit.
            
        Returns:
            TreeSearchResult with ranked candidate nodes.
        """
        start_time = time.time()
        
        # Determine which documents to search
        if query.document_ids:
            doc_ids = query.document_ids
        else:
            # Search all documents (would need tree_store to provide this)
            # For now, assume tree_store can enumerate all documents
            doc_ids = self._get_all_document_ids()
        
        # Collect all candidates via BFS from each document's roots
        candidates = []
        for doc_id in doc_ids:
            root_nodes = self.tree_store.get_root_nodes(doc_id)
            for root in root_nodes:
                nodes_in_doc = list(self._bfs_traverse(root, max_depth=query.max_depth))
                candidates.extend(nodes_in_doc)
        
        total_evaluated = len(candidates)
        
        # Filter by tag_filters (optional)
        if query.tag_filters:
            candidates = [
                n for n in candidates
                if any(tag in query.tag_filters for tag in getattr(n, 'tags', []))
            ]
        
        # Score and rank candidates
        scored_candidates = []
        scorer = self._get_scorer(query.scoring_weights)
        
        for i, node in enumerate(candidates):
            score_breakdown = self._compute_score_breakdown(
                node, query.keywords, query.question, scorer
            )
            relevance_score = sum(score_breakdown.values())
            
            candidate = CandidateNode(
                node_id=node.node_id,
                document_id=node.document_id,
                heading=node.heading,
                level=node.level,
                parent_node_id=node.parent_node_id,
                summary=node.summary,
                rank=0,  # Will be set after sorting
                relevance_score=relevance_score,
                score_breakdown=score_breakdown,
            )
            scored_candidates.append(candidate)
        
        # Sort by relevance score (descending), then by node_id (stable tie-breaking)
        scored_candidates.sort(
            key=lambda c: (-c.relevance_score, c.node_id)
        )
        
        # Assign ranks
        for i, candidate in enumerate(scored_candidates):
            candidate.rank = i + 1
        
        # Limit to max_candidates
        top_candidates = scored_candidates[:query.max_candidates]
        
        latency_ms = (time.time() - start_time) * 1000
        
        return TreeSearchResult(
            query_id=query.query_id,
            candidate_nodes=top_candidates,
            total_candidates_evaluated=total_evaluated,
            search_latency_ms=latency_ms,
        )
    
    def _bfs_traverse(self, root_node, max_depth=3):
        """
        Breadth-first traversal from a root node.
        
        Yields nodes in BFS order up to max_depth.
        
        Args:
            root_node: Starting node
            max_depth: Maximum depth to traverse
            
        Yields:
            TreeNode objects in BFS order
        """
        queue = [(root_node, 0)]  # (node, depth)
        visited = set()
        
        while queue:
            node, depth = queue.pop(0)
            
            # Skip if already visited or depth exceeded
            if node.node_id in visited or depth > max_depth:
                continue
            
            visited.add(node.node_id)
            yield node
            
            # Add children to queue
            if depth < max_depth:
                children = self.tree_store.get_children(node.node_id)
                for child in children:
                    if child.node_id not in visited:
                        queue.append((child, depth + 1))
    
    def _get_all_document_ids(self):
        """
        Get all document IDs in the tree store.
        
        (Assumes tree_store has a trees dict or similar.)
        """
        if hasattr(self.tree_store, 'trees'):
            return list(self.tree_store.trees.keys())
        return []
    
    def _get_scorer(self, weights):
        """Get a candidate scorer with the specified weights."""
        from src.candidate_scorer import CandidateScorer
        return CandidateScorer(
            heading_weight=weights.get("heading_match", 0.4),
            tag_weight=weights.get("tag_match", 0.3),
            lm_weight=weights.get("lm_judgment", 0.3),
        )
    
    def _compute_score_breakdown(self, node, keywords, question, scorer):
        """
        Compute the score breakdown for a node.
        
        Returns dict with heading_match_score, tag_match_score, lm_judgment_score.
        """
        # Heading match: check if keywords appear in heading
        keyword_matches = set()
        for keyword in keywords:
            if keyword.lower() in node.heading.lower():
                keyword_matches.add(keyword)
        
        # Tag match: check if node has any of the matching tags
        tag_matches = set(getattr(node, 'tags', []))
        
        # LM judgment: ask LLM if node is relevant (with timeout + fallback)
        lm_judgment = 0.5  # Default fallback
        if self.lm_judge:
            try:
                lm_judgment = self.lm_judge(node, question)
            except Exception:
                lm_judgment = 0.5
        
        # Score
        return scorer.score_breakdown(
            heading_matches=keyword_matches,
            tag_matches=tag_matches,
            lm_judgment=lm_judgment,
        )
