"""
Question Analyzer module (Task R-1).

Extracts keywords, infers answer type, and derives tag filters from raw questions.
All operations are deterministic (no randomization).
"""

import time
import re
from dataclasses import dataclass, field
from typing import List, Optional, Set
from collections import Counter


@dataclass
class AnalyzedQuestion:
    """
    Represents a parsed and classified user question.
    
    This is the output contract for the Question Analyzer and is consumed by
    Tree Search (T-1) and Orchestrator (R-3).
    """
    question_id: str
    raw_question: str
    normalized_question: str
    keywords: dict  # {"primary": [...], "secondary": [...], "excluded": [...]}
    answer_type: str  # enum: 'definition', 'procedure', 'comparison', 'list', 'explanation', 'unknown'
    expected_doc_ids: List[str] = field(default_factory=list)
    tag_filters: List[str] = field(default_factory=list)
    confidence: float = 0.8
    analysis_latency_ms: float = 0.0

    def to_dict(self):
        """Serialize to dict for JSON output."""
        return {
            "question_id": self.question_id,
            "raw_question": self.raw_question,
            "normalized_question": self.normalized_question,
            "keywords": self.keywords,
            "answer_type": self.answer_type,
            "expected_doc_ids": self.expected_doc_ids,
            "tag_filters": self.tag_filters,
            "confidence": self.confidence,
            "analysis_latency_ms": self.analysis_latency_ms,
        }


class QuestionAnalyzer:
    """
    Analyzes raw user questions to extract structured metadata for retrieval.
    
    Deterministic pipeline:
    1. Normalize whitespace and case
    2. Extract keywords via TF-like frequency analysis
    3. Infer answer type from question patterns
    4. Derive tag filters from keyword-tag matches
    """
    
    # Answer type detection patterns (deterministic, order-matters)
    ANSWER_TYPE_PATTERNS = {
        "definition": r"\b(what is|define|what does)\b",
        "procedure": r"\b(how do|how to|how can|steps to|procedure|install|configure|set up)\b",
        "comparison": r"\b(compare|difference|versus|vs\.|vs|which|better|advantages)\b",
        "list": r"\b(list|all|enumerate|what are|examples|types of)\b",
        "explanation": r"\b(why|explain|reason|cause|effect)\b",
    }
    
    # Stop words to exclude from keyword extraction
    STOP_WORDS = {
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
        "is", "are", "am", "be", "been", "being", "do", "does", "did", "will",
        "would", "could", "should", "may", "might", "must", "can", "have", "has",
        "had", "he", "she", "it", "we", "they", "i", "you", "my", "your", "their",
        "this", "that", "these", "those", "what", "which", "who", "where", "when",
        "why", "how", "all", "each", "every", "both", "few", "more", "most", "some",
        "such", "so", "than", "too", "very", "not", "no", "nor", "only", "also",
        "as", "if", "by", "with", "from", "of", "about", "into", "through",
        "during", "before", "after", "above", "below", "up", "down", "out", "off",
        "over", "under", "again", "further", "then", "once", "here", "there",
        "there", "was", "been", "being", "having", "does", "doing",
    }
    
    def __init__(self, known_tags: Optional[List[str]] = None):
        """
        Initialize the Question Analyzer.
        
        Args:
            known_tags: List of valid tags that can be derived from questions.
                       If None, all derived tags are accepted.
        """
        self.known_tags = set(known_tags) if known_tags else set()
        self._question_counter = 0  # For generating question IDs
    
    def analyze(self, raw_question: str) -> AnalyzedQuestion:
        """
        Analyze a raw question and return structured metadata.
        
        Args:
            raw_question: The original question text.
            
        Returns:
            AnalyzedQuestion with keywords, answer_type, tag_filters, and confidence.
            
        Raises:
            ValueError: If question is invalid (empty or too short).
        """
        start_time = time.time()
        
        # Validate input
        if not raw_question or not raw_question.strip():
            raise ValueError("Question cannot be empty.")
        if len(raw_question) < 5:
            raise ValueError("Question must be at least 5 characters.")
        
        # Normalize whitespace
        normalized = self._normalize_text(raw_question)
        
        # Extract keywords (deterministic)
        keywords = self._extract_keywords(normalized)
        
        # Infer answer type (deterministic)
        answer_type = self._infer_answer_type(normalized)
        
        # Derive tag filters (deterministic)
        tag_filters = self._derive_tag_filters(keywords, normalized)
        
        # Confidence is high for well-formed questions with clear keywords
        confidence = min(0.95, 0.7 + 0.25 * (len(keywords["primary"]) / 5.0))
        
        # Measure latency
        latency_ms = (time.time() - start_time) * 1000
        
        # Generate question ID
        self._question_counter += 1
        question_id = f"q-{self._question_counter:06d}"
        
        return AnalyzedQuestion(
            question_id=question_id,
            raw_question=raw_question,
            normalized_question=normalized,
            keywords=keywords,
            answer_type=answer_type,
            tag_filters=tag_filters,
            confidence=confidence,
            analysis_latency_ms=latency_ms,
        )
    
    def _normalize_text(self, text: str) -> str:
        """
        Normalize question text: lowercase, strip, collapse whitespace.
        
        Args:
            text: Raw text
            
        Returns:
            Normalized text
        """
        # Lowercase
        text = text.lower()
        # Strip leading/trailing whitespace
        text = text.strip()
        # Collapse multiple whitespaces to single space
        text = re.sub(r'\s+', ' ', text)
        return text
    
    def _extract_keywords(self, normalized_question: str) -> dict:
        """
        Extract primary and secondary keywords from question.
        
        Uses simple frequency-based extraction: count word occurrences,
        exclude stop words, return top N by frequency.
        
        Args:
            normalized_question: Normalized question text
            
        Returns:
            Dict with "primary", "secondary", "excluded" keyword lists
        """
        # Tokenize: split on non-word characters
        tokens = re.findall(r'\b\w+\b', normalized_question)
        
        # Filter out stop words
        filtered = [t for t in tokens if t not in self.STOP_WORDS]
        
        # Count frequency
        freq = Counter(filtered)
        
        # Get top keywords by frequency (primary = top 5, secondary = next 5)
        most_common = freq.most_common(10)
        primary = [word for word, _ in most_common[:5]]
        secondary = [word for word, _ in most_common[5:10]]
        
        # Excluded words: common negations or exclusions in question
        excluded = [t for t in tokens if t in {"not", "dont", "don't", "never", "without"}]
        
        return {
            "primary": primary,
            "secondary": secondary,
            "excluded": excluded,
        }
    
    def _infer_answer_type(self, normalized_question: str) -> str:
        """
        Infer the answer type (definition, procedure, comparison, list, explanation, unknown).
        
        Uses regex patterns to match question intent.
        Order matters: check in priority order and return first match.
        
        Args:
            normalized_question: Normalized question text
            
        Returns:
            Answer type string (enum value)
        """
        # Check patterns in priority order
        for answer_type, pattern in self.ANSWER_TYPE_PATTERNS.items():
            if re.search(pattern, normalized_question, re.IGNORECASE):
                return answer_type
        
        # Default to explanation if no pattern matches
        return "explanation"
    
    def _derive_tag_filters(self, keywords: dict, normalized_question: str = "") -> List[str]:
        """
        Derive tag filters by matching keywords against known tags.
        
        Also infer tags from question context (e.g., "not connecting" -> "troubleshooting").
        
        Args:
            keywords: Dict with "primary", "secondary", "excluded" lists
            normalized_question: Normalized question for context-based inference
            
        Returns:
            List of matched tag filters
        """
        if not self.known_tags:
            return []
        
        # Combine primary and secondary keywords
        all_keywords = keywords.get("primary", []) + keywords.get("secondary", [])
        
        matched_tags = []
        for keyword in all_keywords:
            for tag in self.known_tags:
                # Match if tag contains keyword or keyword is in tag (case-insensitive)
                if keyword in tag.lower() or tag.lower() in keyword:
                    if tag not in matched_tags:
                        matched_tags.append(tag)
        
        # Infer "troubleshooting" tag from failure-related patterns
        if not normalized_question:
            normalized_question = ""
        if "troubleshooting" in self.known_tags and "troubleshooting" not in matched_tags:
            # Check for failure indicators: why, not, error, problem, issue, broken, fix, etc.
            if any(pattern in normalized_question for pattern in 
                   ["not ", "why", "error", "problem", "issue", "broken", "fix", "fail", 
                    "doesn't", "isn't", "can't", "won't", "unable", "troubleshoot"]):
                matched_tags.append("troubleshooting")
        
        return matched_tags
