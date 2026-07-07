"""
Evaluation harness module (Task E-1).

Runs the full pipeline on evaluation questions and scores results.
Reads evaluation_questions.json, runs orchestrator, collects answers,
and computes grounding, coverage, and latency metrics.
"""

import json
import logging
import time
from pathlib import Path
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass, asdict

from src.models import EvaluationQuestion, EvaluationScore
from src.metrics import MetricsComputer, MetricsResult

logger = logging.getLogger(__name__)


@dataclass
class EvaluationResult:
    """Result for a single evaluated question."""
    question_id: str
    question: str
    expected_document_ids: List[str]
    retrieved_node_ids: List[str]
    retrieved_document_ids: List[str]
    answer_text: Optional[str]
    evidence_node_count: int
    latency_ms: float
    grounding_score: float
    coverage_score: float


class Evaluator:
    """
    Evaluation harness that runs full pipeline on questions.
    
    Workflow:
    1. Load evaluation questions from JSON
    2. For each question:
       a. Run orchestrator (get answer + nodes)
       b. Score retrieval (grounding check)
       c. Score coverage (evidence present?)
       d. Measure latency
    3. Aggregate metrics and output report
    """
    
    def __init__(
        self,
        orchestrator_func: Callable,  # Function that takes question, returns answer + node_ids
        node_to_document_func: Callable,  # Function that maps node_id to document_id
    ):
        """
        Initialize evaluator.
        
        Args:
            orchestrator_func: Callable that executes the full pipeline.
                Must return dict with keys: answer_text, evidence_node_ids, latency_ms
            node_to_document_func: Callable that maps node_id to document_id.
        """
        self.orchestrator = orchestrator_func
        self.node_to_document = node_to_document_func
    
    def load_evaluation_questions(self, questions_file: str) -> List[EvaluationQuestion]:
        """
        Load evaluation questions from JSON file.
        
        Args:
            questions_file: Path to evaluation_questions.json.
            
        Returns:
            List of EvaluationQuestion objects.
        """
        file_path = Path(questions_file)
        if not file_path.exists():
            logger.error(f"Evaluation questions file not found: {questions_file}")
            raise FileNotFoundError(questions_file)
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # Handle both list and dict formats
            questions_data = data.get("questions", data) if isinstance(data, dict) else data
            
            questions = []
            for q_data in questions_data:
                question = EvaluationQuestion(
                    question_id=q_data.get("question_id", ""),
                    question=q_data.get("question", ""),
                    expected_document_ids=q_data.get("expected_document_ids", []),
                    expected_sections=q_data.get("expected_sections"),
                )
                questions.append(question)
            
            logger.info(f"Loaded {len(questions)} evaluation questions")
            return questions
        
        except json.JSONDecodeError as e:
            logger.error(f"Error parsing evaluation questions JSON: {e}")
            raise
        except Exception as e:
            logger.error(f"Error loading evaluation questions: {e}")
            raise
    
    def evaluate_questions(
        self,
        questions: List[EvaluationQuestion],
    ) -> tuple[List[EvaluationResult], MetricsResult]:
        """
        Evaluate a list of questions.
        
        Args:
            questions: List of EvaluationQuestion objects.
            
        Returns:
            Tuple of (evaluation_results, aggregated_metrics).
        """
        results = []
        grounding_scores = []
        coverage_scores = []
        latencies = []
        
        logger.info(f"Starting evaluation of {len(questions)} questions")
        
        for i, question in enumerate(questions, 1):
            logger.info(f"[{i}/{len(questions)}] Evaluating: {question.question[:100]}...")
            
            try:
                # Run orchestrator
                start_time = time.time()
                pipeline_result = self.orchestrator(question.question)
                elapsed_ms = (time.time() - start_time) * 1000
                
                # Extract results
                answer_text = pipeline_result.get("answer_text", "")
                retrieved_node_ids = pipeline_result.get("evidence_node_ids", [])
                
                # Map node IDs to document IDs
                retrieved_doc_ids = []
                for node_id in retrieved_node_ids:
                    doc_id = self.node_to_document(node_id)
                    if doc_id:
                        retrieved_doc_ids.append(doc_id)
                
                # Score retrieval
                grounding = MetricsComputer.compute_grounding(
                    question.expected_document_ids,
                    retrieved_node_ids,
                    lambda nid: self.node_to_document(nid),
                )
                
                # Score coverage
                coverage = MetricsComputer.compute_coverage(len(retrieved_node_ids))
                
                # Create result
                result = EvaluationResult(
                    question_id=question.question_id,
                    question=question.question,
                    expected_document_ids=question.expected_document_ids,
                    retrieved_node_ids=retrieved_node_ids,
                    retrieved_document_ids=list(set(retrieved_doc_ids)),
                    answer_text=answer_text,
                    evidence_node_count=len(retrieved_node_ids),
                    latency_ms=elapsed_ms,
                    grounding_score=grounding,
                    coverage_score=coverage,
                )
                
                results.append(result)
                grounding_scores.append(grounding)
                coverage_scores.append(coverage)
                latencies.append(elapsed_ms)
                
                logger.debug(f"Q{question.question_id}: grounding={grounding}, coverage={coverage}, latency={elapsed_ms:.1f}ms")
            
            except Exception as e:
                logger.error(f"Error evaluating question {question.question_id}: {e}")
                # Add a zero-scored result for this question
                result = EvaluationResult(
                    question_id=question.question_id,
                    question=question.question,
                    expected_document_ids=question.expected_document_ids,
                    retrieved_node_ids=[],
                    retrieved_document_ids=[],
                    answer_text="",
                    evidence_node_count=0,
                    latency_ms=0.0,
                    grounding_score=0.0,
                    coverage_score=0.0,
                )
                results.append(result)
                grounding_scores.append(0.0)
                coverage_scores.append(0.0)
                latencies.append(0.0)
        
        # Aggregate metrics
        metrics = MetricsComputer.aggregate_metrics(
            grounding_scores,
            coverage_scores,
            latencies,
        )
        
        logger.info(f"Evaluation complete. Grounding: {metrics.grounding_score:.2%}, Coverage: {metrics.coverage_score:.2%}")
        
        return results, metrics
    
    def save_results(
        self,
        results: List[EvaluationResult],
        metrics: MetricsResult,
        output_file: str,
    ) -> Path:
        """
        Save evaluation results to JSON file.
        
        Args:
            results: List of EvaluationResult objects.
            metrics: Aggregated MetricsResult.
            output_file: Path to output JSON file.
            
        Returns:
            Path to saved file.
        """
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            report = {
                "metrics": asdict(metrics),
                "questions_evaluated": metrics.question_count,
                "results": [asdict(r) for r in results],
            }
            
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2)
            
            logger.info(f"Saved evaluation results to {output_path}")
            return output_path
        
        except Exception as e:
            logger.error(f"Error saving evaluation results: {e}")
            raise
