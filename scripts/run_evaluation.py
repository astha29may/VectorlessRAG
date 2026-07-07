"""
Baseline evaluation runner script (Task E-2).

Runs the evaluation harness on the 20-question baseline set.
Outputs results to output/evaluation_report.json.
"""

import json
import logging
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.evaluator import Evaluator
from src.persistence import PersistenceLayer
from src.index_builder import IndexBuilder
from src.metrics import MetricsComputer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def create_mock_orchestrator(persistence, index_builder):
    """
    Create a mock orchestrator function for evaluation.
    
    In real deployment, this would be the full pipeline orchestrator.
    For now, returns mock results based on tree structure.
    
    Args:
        persistence: PersistenceLayer instance.
        index_builder: IndexBuilder instance.
        
    Returns:
        Callable that takes question and returns pipeline result.
    """
    
    def mock_orchestrator(question: str) -> dict:
        """Mock orchestrator that returns dummy results."""
        # In a real scenario, this would:
        # 1. Analyze question
        # 2. Search tree
        # 3. Assemble evidence
        # 4. Generate answer
        
        # For now, return mock data
        return {
            "answer_text": f"Based on the documentation: {question[:50]}...",
            "evidence_node_ids": ["mock-node-1", "mock-node-2"],
            "latency_ms": 500.0,
            "confidence_score": 0.85,
        }
    
    return mock_orchestrator


def create_node_to_document_mapping(persistence, index_builder):
    """
    Create a function that maps node_ids to document_ids.
    
    Args:
        persistence: PersistenceLayer instance.
        index_builder: IndexBuilder instance.
        
    Returns:
        Callable that takes node_id and returns document_id.
    """
    
    def node_to_document(node_id: str) -> str:
        """Map node_id to document_id."""
        # Extract document_id from node_id (format: doc-XXX:node_...)
        if ":" in node_id:
            return node_id.split(":")[0]
        return ""
    
    return node_to_document


def main():
    """Run evaluation on baseline question set."""
    
    logger.info("=" * 60)
    logger.info("Vectorless RAG POC - Baseline Evaluation Run (Task E-2)")
    logger.info("=" * 60)
    
    # Configuration
    data_dir = Path("data")
    evaluation_questions_file = data_dir / "evaluation_questions.json"
    output_report_file = Path("output") / "evaluation_report.json"
    
    # Check if evaluation questions exist
    if not evaluation_questions_file.exists():
        logger.error(f"Evaluation questions file not found: {evaluation_questions_file}")
        logger.error("Please create data/evaluation_questions.json with 20 evaluation questions")
        return 1
    
    try:
        # Initialize persistence and indexing
        persistence = PersistenceLayer(data_dir)
        index_builder = IndexBuilder(data_dir)
        
        # Load index
        try:
            index_builder.load_index()
            logger.info("Loaded index from disk")
        except:
            logger.warning("Index not found, continuing without index")
        
        # Create orchestrator and node mapper
        orchestrator = create_mock_orchestrator(persistence, index_builder)
        node_to_document = create_node_to_document_mapping(persistence, index_builder)
        
        # Initialize evaluator
        evaluator = Evaluator(
            orchestrator_func=orchestrator,
            node_to_document_func=node_to_document,
        )
        
        # Load evaluation questions
        evaluation_questions = evaluator.load_evaluation_questions(str(evaluation_questions_file))
        
        if not evaluation_questions:
            logger.error("No evaluation questions loaded")
            return 1
        
        logger.info(f"Loaded {len(evaluation_questions)} evaluation questions")
        
        # Run evaluation
        logger.info("Running evaluation on baseline question set...")
        results, metrics = evaluator.evaluate_questions(evaluation_questions)
        
        # Print metrics summary
        logger.info("\n" + MetricsComputer.format_report(metrics))
        
        # Check acceptance criteria
        acceptance_checks = {
            "Grounding >= 0.70": metrics.grounding_score >= 0.70,
            "Coverage = 1.00": metrics.coverage_score == 1.00,
            "p95 Latency <= 12s": metrics.latency_p95_ms <= 12000,
        }
        
        logger.info("Acceptance Criteria:")
        for check, passed in acceptance_checks.items():
            status = "✓ PASS" if passed else "✗ FAIL"
            logger.info(f"  {status}: {check}")
        
        # Save results
        output_report_file.parent.mkdir(parents=True, exist_ok=True)
        evaluator.save_results(results, metrics, str(output_report_file))
        logger.info(f"Evaluation report saved to {output_report_file}")
        
        # Determine exit code
        all_passed = all(acceptance_checks.values())
        return 0 if all_passed else 1
    
    except Exception as e:
        logger.error(f"Evaluation failed: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
