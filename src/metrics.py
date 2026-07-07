"""
Metrics computation module (Task E-1).

Provides functions to compute evaluation metrics:
- Grounding: did expected document appear in retrieved nodes?
- Coverage: were evidence nodes returned for all questions?
- Latency: p50, p95, p99 metrics.
"""

import logging
from typing import List, Dict, Optional
from dataclasses import dataclass
import statistics

logger = logging.getLogger(__name__)


@dataclass
class MetricsResult:
    """Aggregated metrics result."""
    grounding_score: float  # 0.0-1.0, proportion of questions with correct document
    coverage_score: float  # 0.0-1.0, proportion of answers with evidence
    latency_p50_ms: float  # Median latency
    latency_p95_ms: float  # 95th percentile latency
    latency_p99_ms: float  # 99th percentile latency
    mean_latency_ms: float
    question_count: int


class MetricsComputer:
    """Computes evaluation metrics from evaluation results."""
    
    @staticmethod
    def compute_grounding(
        expected_document_ids: List[str],
        retrieved_node_ids: List[str],
        node_to_document: Dict[str, str],  # Maps node_id to document_id
    ) -> float:
        """
        Compute grounding score: 1 if expected doc in retrieved docs, else 0.
        
        Args:
            expected_document_ids: Document IDs expected to be retrieved.
            retrieved_node_ids: Node IDs that were actually retrieved.
            node_to_document: Mapping from node_id to document_id.
            
        Returns:
            Grounding score (0 or 1).
        """
        if not expected_document_ids or not retrieved_node_ids:
            return 0.0
        
        # Get document IDs from retrieved node IDs
        retrieved_doc_ids = set()
        for node_id in retrieved_node_ids:
            doc_id = node_to_document.get(node_id)
            if doc_id:
                retrieved_doc_ids.add(doc_id)
        
        # Check if any expected doc is in retrieved docs
        expected_set = set(expected_document_ids)
        if retrieved_doc_ids & expected_set:
            return 1.0
        return 0.0
    
    @staticmethod
    def compute_coverage(evidence_node_count: int) -> float:
        """
        Compute coverage score: 1 if evidence provided, else 0.
        
        Args:
            evidence_node_count: Number of evidence nodes provided.
            
        Returns:
            Coverage score (0 or 1).
        """
        return 1.0 if evidence_node_count > 0 else 0.0
    
    @staticmethod
    def compute_latency_percentiles(
        latencies_ms: List[float],
    ) -> tuple[float, float, float, float]:
        """
        Compute latency percentiles.
        
        Args:
            latencies_ms: List of latency measurements in milliseconds.
            
        Returns:
            Tuple of (p50, p95, p99, mean).
        """
        if not latencies_ms:
            return 0.0, 0.0, 0.0, 0.0
        
        sorted_latencies = sorted(latencies_ms)
        mean = statistics.mean(latencies_ms)
        
        # Percentile calculation
        p50 = statistics.median(sorted_latencies)
        p95_idx = max(0, int(0.95 * len(sorted_latencies)) - 1)
        p99_idx = max(0, int(0.99 * len(sorted_latencies)) - 1)
        
        p95 = sorted_latencies[p95_idx]
        p99 = sorted_latencies[p99_idx]
        
        return p50, p95, p99, mean
    
    @staticmethod
    def aggregate_metrics(
        grounding_scores: List[float],
        coverage_scores: List[float],
        latencies_ms: List[float],
    ) -> MetricsResult:
        """
        Aggregate individual metric scores.
        
        Args:
            grounding_scores: List of grounding scores (0 or 1).
            coverage_scores: List of coverage scores (0 or 1).
            latencies_ms: List of latency measurements.
            
        Returns:
            Aggregated MetricsResult.
        """
        if not grounding_scores:
            return MetricsResult(
                grounding_score=0.0,
                coverage_score=0.0,
                latency_p50_ms=0.0,
                latency_p95_ms=0.0,
                latency_p99_ms=0.0,
                mean_latency_ms=0.0,
                question_count=0,
            )
        
        # Aggregate scores
        grounding_score = sum(grounding_scores) / len(grounding_scores)
        coverage_score = sum(coverage_scores) / len(coverage_scores)
        
        # Compute latency percentiles
        p50, p95, p99, mean = MetricsComputer.compute_latency_percentiles(latencies_ms)
        
        return MetricsResult(
            grounding_score=grounding_score,
            coverage_score=coverage_score,
            latency_p50_ms=p50,
            latency_p95_ms=p95,
            latency_p99_ms=p99,
            mean_latency_ms=mean,
            question_count=len(grounding_scores),
        )
    
    @staticmethod
    def format_report(metrics: MetricsResult) -> str:
        """
        Format metrics as human-readable report.
        
        Args:
            metrics: MetricsResult object.
            
        Returns:
            Formatted string report.
        """
        report = f"""
=== Evaluation Metrics Report ===

Questions Evaluated: {metrics.question_count}

Retrieval Quality:
  Grounding Score:  {metrics.grounding_score:.2%}
  Coverage Score:   {metrics.coverage_score:.2%}

Latency (milliseconds):
  p50 (median):     {metrics.latency_p50_ms:.1f} ms
  p95 (95th pct):   {metrics.latency_p95_ms:.1f} ms
  p99 (99th pct):   {metrics.latency_p99_ms:.1f} ms
  Mean:             {metrics.mean_latency_ms:.1f} ms

Acceptance:
  Grounding >= 0.70:      {metrics.grounding_score >= 0.70}
  Coverage = 1.00:        {metrics.coverage_score == 1.00}
  p95 Latency <= 12s:     {metrics.latency_p95_ms <= 12000}
"""
        return report
