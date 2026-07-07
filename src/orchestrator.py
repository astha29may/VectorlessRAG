"""
Orchestrator module (Task R-3).

Implements the online pipeline: question → analyze → search → assemble → response.
Single entry point for the entire retrieval stack.
"""

import time
import json
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from src.question_analyzer import QuestionAnalyzer, AnalyzedQuestion
from src.tree_search import TreeSearchEngine, TreeSearchQuery, TreeSearchResult
from src.evidence_assembler import EvidenceAssembler, EvidenceBundle


@dataclass
class PipelineRequest:
    """
    Request to the online pipeline.
    """
    question: str
    filter_documents: Optional[List[str]] = None
    max_depth: int = 3
    max_candidates: int = 20
    
    def __post_init__(self):
        """Validate request."""
        if not self.question or len(self.question) < 5:
            raise ValueError("Question must be non-empty and >= 5 characters")


@dataclass
class PipelineResponse:
    """
    Response from the online pipeline.
    
    This is what goes to the Answer Generator (A-1) and the user.
    """
    question_id: str
    question: str
    evidence_node_ids: List[str] = field(default_factory=list)
    evidence_bundle: Optional[EvidenceBundle] = None
    analyzed_question: Optional[AnalyzedQuestion] = None
    search_result: Optional[TreeSearchResult] = None
    total_latency_ms: float = 0.0
    trace: List[Dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self):
        """Serialize to dict for JSON output."""
        return {
            "question_id": self.question_id,
            "question": self.question,
            "evidence_node_ids": self.evidence_node_ids,
            "evidence_bundle": self.evidence_bundle.to_dict() if self.evidence_bundle else None,
            "analyzed_question": self.analyzed_question.to_dict() if self.analyzed_question else None,
            "search_result": self.search_result.to_dict() if self.search_result else None,
            "total_latency_ms": self.total_latency_ms,
        }


class Orchestrator:
    """
    Orchestrates the end-to-end online pipeline.
    
    Workflow:
    1. Validate and normalize request
    2. Run Question Analyzer → extract keywords, answer type, tag filters
    3. Run Tree Search → BFS traversal with scoring
    4. Run Evidence Assembler → compose evidence bundle
    5. Return structured response for Answer Generator
    
    All stages are logged with correlation ID (question_id) for tracing.
    """
    
    def __init__(
        self,
        analyzer: QuestionAnalyzer,
        search_engine: TreeSearchEngine,
        assembler: EvidenceAssembler,
    ):
        """
        Initialize Orchestrator with component modules.
        
        Args:
            analyzer: QuestionAnalyzer instance
            search_engine: TreeSearchEngine instance
            assembler: EvidenceAssembler instance
        """
        self.analyzer = analyzer
        self.search_engine = search_engine
        self.assembler = assembler
    
    def execute(self, request: PipelineRequest) -> PipelineResponse:
        """
        Execute the online pipeline.
        
        Args:
            request: PipelineRequest with question and optional filters
            
        Returns:
            PipelineResponse with evidence and metadata
        """
        start_time = time.time()
        trace = []
        
        # Step 1: Question Analysis
        stage_start = time.time()
        analyzed = self.analyzer.analyze(request.question)
        stage_latency = (time.time() - stage_start) * 1000
        
        trace.append({
            "stage": "question_analysis",
            "latency_ms": stage_latency,
            "question_id": analyzed.question_id,
            "answer_type": analyzed.answer_type,
            "keywords_count": len(analyzed.keywords["primary"]),
        })
        
        # Step 2: Tree Search
        stage_start = time.time()
        search_query = TreeSearchQuery(
            query_id=analyzed.question_id,
            question=request.question,
            keywords=analyzed.keywords["primary"],
            tag_filters=analyzed.tag_filters,
            document_ids=request.filter_documents or [],
            max_depth=request.max_depth,
            max_candidates=request.max_candidates,
        )
        search_result = self.search_engine.search(search_query)
        stage_latency = (time.time() - stage_start) * 1000
        
        trace.append({
            "stage": "tree_search",
            "latency_ms": stage_latency,
            "candidates_evaluated": search_result.total_candidates_evaluated,
            "candidates_returned": len(search_result.candidate_nodes),
        })
        
        # Step 3: Evidence Assembly
        stage_start = time.time()
        node_ids = [n.node_id for n in search_result.candidate_nodes]
        evidence_bundle = self.assembler.assemble(node_ids)
        stage_latency = (time.time() - stage_start) * 1000
        
        trace.append({
            "stage": "evidence_assembly",
            "latency_ms": stage_latency,
            "evidence_nodes": len(evidence_bundle.nodes),
            "evidence_total_chars": evidence_bundle.total_chars,
            "evidence_truncated": evidence_bundle.truncated,
        })
        
        # Build response
        total_latency = (time.time() - start_time) * 1000
        
        response = PipelineResponse(
            question_id=analyzed.question_id,
            question=request.question,
            evidence_node_ids=node_ids,
            evidence_bundle=evidence_bundle,
            analyzed_question=analyzed,
            search_result=search_result,
            total_latency_ms=total_latency,
            trace=trace,
        )
        
        return response
