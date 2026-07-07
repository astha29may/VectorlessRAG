"""
Metrics Collector (Task O-1).

Emits and aggregates structured metrics for observability.
Tracks latency, candidate counts, coverage, and evidence sizes.
"""

import logging
import time
from typing import Dict, List, Optional, Any
from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class MetricPoint:
    """A single metric measurement."""
    name: str
    value: float
    timestamp: float
    tags: Dict[str, str] = field(default_factory=dict)


@dataclass
class AggregatedMetrics:
    """Aggregated metrics across multiple measurements."""
    name: str
    count: int = 0
    sum: float = 0.0
    min: float = float('inf')
    max: float = float('-inf')
    p50: float = 0.0
    p95: float = 0.0
    p99: float = 0.0
    
    @property
    def mean(self) -> float:
        """Calculate mean."""
        return self.sum / self.count if self.count > 0 else 0.0


class MetricsCollector:
    """
    Collects and aggregates metrics from the pipeline.
    
    Metrics tracked:
    - retrieval_latency_ms: Time to retrieve candidates
    - question_analysis_latency_ms: Time to analyze question
    - evidence_node_count: Number of evidence nodes returned
    - evidence_total_chars: Total characters in evidence
    - retrieved_doc_ids: Document IDs of retrieved nodes
    - confidence_score: Answer confidence
    """
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize metrics collector.
        
        Args:
            logger: Optional logger for metric events
        """
        self.logger = logger or logging.getLogger(__name__)
        self.points: List[MetricPoint] = []
        self.aggregates: Dict[str, Dict[str, AggregatedMetrics]] = defaultdict(dict)
    
    def emit_metric(
        self,
        metric_name: str,
        value: float,
        tags: Optional[Dict[str, str]] = None,
    ):
        """
        Emit a single metric point.
        
        Args:
            metric_name: Name of the metric (e.g., 'retrieval_latency_ms')
            value: Numeric value
            tags: Optional tags for segmentation
        """
        tags = tags or {}
        timestamp = time.time()
        
        point = MetricPoint(
            name=metric_name,
            value=value,
            timestamp=timestamp,
            tags=tags,
        )
        self.points.append(point)
        
        # Log metric
        self.logger.info(
            f"METRIC: {metric_name}={value}",
            extra={
                "metric_name": metric_name,
                "metric_value": value,
                **tags,
            },
        )
    
    def emit_latency(
        self,
        stage_name: str,
        latency_ms: float,
        question_id: Optional[str] = None,
    ):
        """
        Emit a latency metric.
        
        Args:
            stage_name: Name of the stage (e.g., 'tree_search', 'question_analysis')
            latency_ms: Latency in milliseconds
            question_id: Optional question ID for correlation
        """
        tags = {"stage": stage_name}
        if question_id:
            tags["question_id"] = question_id
        
        self.emit_metric(f"{stage_name}_latency_ms", latency_ms, tags)
    
    def emit_candidate_count(
        self,
        count: int,
        query_id: Optional[str] = None,
    ):
        """
        Emit candidate node count.
        
        Args:
            count: Number of candidate nodes
            query_id: Optional query ID for correlation
        """
        tags = {}
        if query_id:
            tags["query_id"] = query_id
        
        self.emit_metric("evidence_node_count", float(count), tags)
    
    def emit_evidence_size(
        self,
        total_chars: int,
        query_id: Optional[str] = None,
    ):
        """
        Emit evidence bundle size.
        
        Args:
            total_chars: Total characters in evidence
            query_id: Optional query ID
        """
        tags = {}
        if query_id:
            tags["query_id"] = query_id
        
        self.emit_metric("evidence_total_chars", float(total_chars), tags)
    
    def emit_confidence(
        self,
        score: float,
        question_id: Optional[str] = None,
    ):
        """
        Emit confidence score.
        
        Args:
            score: Confidence in [0.0, 1.0]
            question_id: Optional question ID
        """
        tags = {}
        if question_id:
            tags["question_id"] = question_id
        
        self.emit_metric("confidence_score", score, tags)
    
    def aggregate_by_name(self, metric_name: str) -> Dict[str, float]:
        """
        Aggregate a metric by name across all measurements.
        
        Args:
            metric_name: Name of metric to aggregate
            
        Returns:
            Dict with aggregated statistics
        """
        values = [p.value for p in self.points if p.name == metric_name]
        
        if not values:
            return {}
        
        values_sorted = sorted(values)
        
        return {
            "count": len(values),
            "sum": sum(values),
            "min": min(values),
            "max": max(values),
            "mean": sum(values) / len(values),
            "p50": values_sorted[len(values) // 2],
            "p95": values_sorted[int(len(values) * 0.95)],
            "p99": values_sorted[int(len(values) * 0.99)] if len(values) > 100 else values_sorted[-1],
        }
    
    def get_all_aggregates(self) -> Dict[str, Dict[str, float]]:
        """
        Get aggregated metrics for all tracked metrics.
        
        Returns:
            Dict mapping metric names to their aggregations
        """
        metric_names = set(p.name for p in self.points)
        return {name: self.aggregate_by_name(name) for name in metric_names}
    
    def clear(self):
        """Clear all collected metrics."""
        self.points = []
        self.aggregates.clear()
    
    def summary(self) -> str:
        """
        Generate a human-readable summary of metrics.
        
        Returns:
            Formatted string with key metrics
        """
        aggs = self.get_all_aggregates()
        
        lines = ["=== Pipeline Metrics Summary ==="]
        for metric_name in sorted(aggs.keys()):
            stats = aggs[metric_name]
            if stats:
                lines.append(
                    f"{metric_name}: "
                    f"mean={stats.get('mean', 0):.1f}, "
                    f"p95={stats.get('p95', 0):.1f}, "
                    f"count={stats.get('count', 0)}"
                )
        
        return "\n".join(lines)
