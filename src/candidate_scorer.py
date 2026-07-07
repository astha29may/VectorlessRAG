"""
Candidate Scorer (Task T-1).

Scores tree nodes based on heading match, tag match, and LM judgment.
Uses configurable weights to combine signals.
"""

from typing import Set, Dict


class CandidateScorer:
    """
    Scores candidate nodes using a weighted combination of signals.
    
    Scoring formula:
    relevance_score = heading_weight * heading_match_score
                    + tag_weight * tag_match_score
                    + lm_weight * lm_judgment_score
    
    All weights must sum to 1.0 (within floating-point tolerance).
    """
    
    def __init__(self, heading_weight=0.4, tag_weight=0.3, lm_weight=0.3):
        """
        Initialize scorer with weights.
        
        Args:
            heading_weight: Weight for heading match signal (0.0-1.0)
            tag_weight: Weight for tag match signal (0.0-1.0)
            lm_weight: Weight for LM judgment signal (0.0-1.0)
        """
        # Validate weights sum to ~1.0
        total_weight = heading_weight + tag_weight + lm_weight
        if not (0.99 <= total_weight <= 1.01):
            raise ValueError(f"Weights must sum to 1.0; got {total_weight}")
        
        self.heading_weight = heading_weight
        self.tag_weight = tag_weight
        self.lm_weight = lm_weight
    
    def score_candidate(
        self,
        node,
        keyword_matches: Set[str],
        tag_matches: Set[str],
        lm_judgment: float,
    ) -> float:
        """
        Score a candidate node.
        
        Args:
            node: TreeNode with heading and tags attributes
            keyword_matches: Set of keywords found in node heading
            tag_matches: Set of node tags that match query filters
            lm_judgment: LLM judgment score (0.0-1.0)
            
        Returns:
            Relevance score (0.0-1.0)
        """
        # Heading match score: heuristic based on match count and heading length
        heading_score = self._score_heading_match(node.heading, keyword_matches)
        
        # Tag match score: 1.0 if any tags match, 0.0 otherwise
        tag_score = 1.0 if tag_matches else 0.0
        
        # Combined score
        return (
            self.heading_weight * heading_score
            + self.tag_weight * tag_score
            + self.lm_weight * lm_judgment
        )
    
    def score_breakdown(
        self,
        heading_matches: Set[str],
        tag_matches: Set[str],
        lm_judgment: float,
    ) -> Dict[str, float]:
        """
        Compute score breakdown (individual component scores).
        
        Args:
            heading_matches: Set of matching keywords
            tag_matches: Set of matching tags
            lm_judgment: LLM judgment score
            
        Returns:
            Dict with heading_match_score, tag_match_score, lm_judgment_score
            (already weighted)
        """
        # Heading match: normalize by number of keywords
        heading_score = min(1.0, len(heading_matches) / 2.0) if heading_matches else 0.0
        
        # Tag match: binary (has match or not)
        tag_score = 1.0 if tag_matches else 0.0
        
        # LM judgment: used as-is
        lm_score = lm_judgment
        
        return {
            "heading_match_score": self.heading_weight * heading_score,
            "tag_match_score": self.tag_weight * tag_score,
            "lm_judgment_score": self.lm_weight * lm_score,
        }
    
    def _score_heading_match(self, heading: str, keyword_matches: Set[str]) -> float:
        """
        Score heading relevance based on matched keywords.
        
        Heuristic: normalize match count by capping at 2-3 significant matches.
        
        Args:
            heading: Node heading text
            keyword_matches: Set of keywords found in heading
            
        Returns:
            Score in [0.0, 1.0]
        """
        if not keyword_matches:
            return 0.0
        
        # Each match contributes up to 1/2 of the score
        # So 2+ matches = 1.0 score
        return min(1.0, len(keyword_matches) / 2.0)
