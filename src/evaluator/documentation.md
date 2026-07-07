# Evaluator Module Documentation

**Module**: `src/evaluator.py` + `src/metrics.py`  
**Task**: E-1 (Evaluation Harness & Scoring)  
**Status**: Complete  
**Last Updated**: 2025-01-15

---

## 1. Summary

The Evaluator module is the assessment harness for the Vectorless RAG system. It runs the full pipeline (orchestrator + answer generator) on a set of evaluation questions, measures retrieval quality (grounding score), answer coverage, and latency, then aggregates metrics into a report. Used for baseline evaluation, regression testing, and continuous quality monitoring.

---

## 2. Design of the Module

The module implements three layers:

```
Layer 1: Question Loading
  ↓
[Load evaluation_questions.json] → List[EvaluationQuestion]
  ↓
Layer 2: Per-Question Evaluation
  ↓
FOR each question:
  [Run orchestrator] → answer + node_ids
  [Score retrieval] → grounding (0 or 1)
  [Score coverage] → coverage (0 or 1)
  [Measure latency] → latency_ms
  ↓
Layer 3: Metrics Aggregation
  ↓
[Aggregate all scores] → MetricsResult (grounding_score, coverage_score, p95_latency, ...)
```

**Key Design Decisions**:
- **Modular scoring**: Each metric (grounding, coverage, latency) computed independently
- **Error resilience**: Individual question failures don't crash evaluator; scored as 0
- **Latency measurement**: Wall-clock time from question to answer (includes LLM latency)
- **Pluggable orchestrator**: Evaluator accepts orchestrator function as parameter (for mocking or future pipeline)

---

## 3. Pre-requisites

**Python Packages**:
- `src.models` (EvaluationQuestion, EvaluationScore)
- `src.metrics` (MetricsComputer, MetricsResult)
- `src.persistence` (PersistenceLayer, for optional integration)
- Standard library: `json`, `logging`, `time`, `pathlib`, `dataclasses`

**Input Data**:
- `data/evaluation_questions.json` (20 questions with expected document IDs)
- **Orchestrator callable**: Function that takes question string, returns dict with `answer_text`, `evidence_node_ids`, `latency_ms`
- **Node-to-document mapping**: Function that maps node_id → document_id

**Configuration**:
- None required; all configurable via function parameters

---

## 4. End-to-End Flow

### Running Evaluation

```python
from src.evaluator import Evaluator

# Define orchestrator (runs full pipeline)
def mock_orchestrator(question: str) -> dict:
    # In real scenario: full pipeline
    # For now: mock
    return {
        "answer_text": "Based on the documentation: ...",
        "evidence_node_ids": ["doc-001:node_1_0", "doc-001:node_2_2"],
        "latency_ms": 750.0,
    }

# Define node-to-document mapper
def node_to_document(node_id: str) -> str:
    return node_id.split(":")[0]  # Extract doc-XXX from node_id

# Create evaluator
evaluator = Evaluator(
    orchestrator_func=mock_orchestrator,
    node_to_document_func=node_to_document,
)

# Load questions
questions = evaluator.load_evaluation_questions("data/evaluation_questions.json")

# Run evaluation
results, metrics = evaluator.evaluate_questions(questions)

# Inspect results
for result in results:
    print(f"{result.question_id}: grounding={result.grounding_score}, coverage={result.coverage_score}")

# Print metrics summary
print(f"Grounding: {metrics.grounding_score:.2%}")
print(f"Coverage: {metrics.coverage_score:.2%}")
print(f"p95 Latency: {metrics.latency_p95_ms:.1f} ms")

# Save report
evaluator.save_results(results, metrics, "output/evaluation_report.json")
```

### Evaluation Questions Format

```json
{
  "questions": [
    {
      "question_id": "eval-001",
      "question": "How do I install the Hitachi XYZ?",
      "expected_document_ids": ["doc-001"],
      "expected_sections": ["Installation", "Getting Started"]
    },
    ...
  ]
}
```

---

## 5. External Services & Configuration

**No external services** required. Evaluation is local.

**Configuration** (implicit):
- Grounding threshold: expected document must appear in retrieved nodes (binary: 0 or 1)
- Coverage threshold: at least 1 evidence node (binary: 0 or 1)
- Latency percentiles: p50, p95, p99 computed from all latencies

---

## 6. Local Setup

```bash
# Verify imports
python -c "from src.evaluator import Evaluator; from src.metrics import MetricsComputer; print('OK')"

# Prepare evaluation questions (if not already present)
mkdir -p data
# Copy or create data/evaluation_questions.json

# Run unit tests
pytest tests/unit/test_metrics.py -v
pytest tests/integration/test_evaluation_full.py -v

# Run baseline evaluation
python scripts/run_evaluation.py
# Output: output/evaluation_report.json
```

---

## 7. Cloud Setup

**Not applicable for POC**. Evaluation runs locally.

For future Azure deployment:
- Run evaluator in Azure Batch or Azure Logic Apps
- Input: evaluation_questions.json from Blob Storage, orchestrator endpoint (REST API)
- Output: evaluation_report.json → Blob Storage or Application Insights

---

## 8. Publish / Refresh Workflow

**Initial Publish** (after E-1 complete):
1. Create `data/evaluation_questions.json` (20 representative questions)
2. Run `scripts/run_evaluation.py` with mock orchestrator
3. Output: `output/evaluation_report.json`
4. **Publish TreeSchema** contract to Backend lane (unblocks Backend T-1)

**Refresh** (continuous):
1. On any code change (retrieval, answer generation), re-run evaluation
2. Regression test: compare new metrics to baseline
3. If grounding < 0.70 OR coverage < 1.00, investigate and fix

**Full Cycle** (after all lanes complete):
1. Replace mock orchestrator with real orchestrator (Backend R-3 + AI A-3)
2. Re-run evaluation on full 20-question set
3. Document findings in comparison memo (E-3)

---

## 9. Code Structure

| File | Purpose | Key Classes/Functions |
|------|---------|---|
| `src/evaluator.py` | Main harness | `Evaluator`, `EvaluationResult` |
| `src/metrics.py` | Metric computation | `MetricsComputer`, `MetricsResult` |
| `scripts/run_evaluation.py` | Executable script | `main()`, orchestrator setup |

**Key Methods**:
- `Evaluator.load_evaluation_questions()` — Load JSON question set
- `Evaluator.evaluate_questions()` — Run evaluation on all questions
- `Evaluator.save_results()` — Persist results to JSON
- `MetricsComputer.compute_grounding()` — Score retrieval correctness
- `MetricsComputer.compute_coverage()` — Score evidence availability
- `MetricsComputer.compute_latency_percentiles()` — Compute p50, p95, p99
- `MetricsComputer.aggregate_metrics()` — Combine all scores

---

## 10. Operating Modes

**Mock Mode** (development/testing):
- Input: Hardcoded mock questions, mock orchestrator returning dummy results
- Output: Evaluation metrics (mostly dummy, for testing harness logic)
- Use case: Test metrics computation, JSON serialization

**Real Mode** (production):
- Input: Real evaluation_questions.json, real orchestrator (Backend + AI)
- Output: Production evaluation metrics
- Use case: Baseline measurement, regression testing, A/B comparisons

**Continuous Mode** (CI/CD):
- Trigger: On every commit or periodic schedule
- Action: Run full evaluation, compare to baseline
- Alert: If metrics degrade, flag for investigation

---

## 11. Debugging Tips

**Issue: Evaluation crashes on first question**
- Check orchestrator function signature: must accept `question: str` and return dict with keys `answer_text`, `evidence_node_ids`, `latency_ms`
- Check node_to_document function: must handle node_id format (e.g., "doc-001:node_1_0")

**Issue: Grounding score 0 (no expected documents retrieved)**
- Verify expected_document_ids in evaluation_questions.json are valid
- Check node_to_document mapping; may be incorrect format
- Inspect actual retrieved nodes in results JSON

**Issue: Coverage score 0 (no evidence nodes)**
- Orchestrator returned empty evidence_node_ids list
- Check if orchestrator is calling tree search correctly

**Issue: Latency p95 very high (> 12s)**
- Likely LLM latency; check answer generator timeout
- May indicate network issues or LLM service overload

**Observability**:
```python
import logging
logging.getLogger("src.evaluator").setLevel(logging.DEBUG)
results, metrics = evaluator.evaluate_questions(questions)
# Logs: "[1/20] Evaluating: How do I install...", "Q eval-001: grounding=1, coverage=1, latency=750ms"
```

---

## 12. Incremental Refresh

**Continuous Evaluation**:
1. After new version deployed, run full evaluation again
2. Compare metrics to previous baseline
3. If regression detected, revert or investigate root cause

**Expanding Question Set**:
1. Add new questions to evaluation_questions.json
2. Re-run full evaluation
3. Report updated metrics

---

## 13. When to Touch Which File

| Task | File to Edit | Note |
|------|---|---|
| Add new questions | `data/evaluation_questions.json` | Format: question_id, question, expected_document_ids |
| Change grounding threshold | `src/metrics.py` in `compute_grounding()` | Currently binary (0 or 1) |
| Change latency percentiles | `src/metrics.py` in `compute_latency_percentiles()` | Edit p95_idx, p99_idx calculation |
| Add new metric (e.g., answer quality) | New method in `MetricsComputer` | Return float 0.0-1.0, aggregate in `aggregate_metrics()` |
| Integrate real orchestrator | `scripts/run_evaluation.py` | Replace mock_orchestrator with real one |
| Change evaluation output format | `evaluator.py` in `save_results()` | Or modify JSON schema in report dict |

---

## 14. FAQs

**Q: Why is grounding binary (0 or 1), not a score?**  
A: POC simplification. Future: can score partial grounding (e.g., 0.5 if section found but not exact match).

**Q: What if orchestrator times out?**  
A: Evaluator catches exception, logs error, scores as 0 (failure case). Question is still processed.

**Q: Can I evaluate on custom questions, not just baseline 20?**  
A: Yes; create new JSON file with same format, pass to `evaluator.load_evaluation_questions(path)`.

**Q: How do I compare results between two runs?**  
A: Load both JSON reports, compare grounding_score, coverage_score, latency_p95_ms fields manually or via script.

**Q: Should I include LLM latency in p95 calculation?**  
A: Yes; end-to-end latency should include question → answer wall-clock time. Helps identify bottlenecks.

**Q: What's the expected p95 latency?**  
A: Target: <= 12 seconds. Typically: ~1-2s for retrieval + ~2-3s for LLM = ~3-5s end-to-end.

**Q: Can I run evaluation in parallel?**  
A: Currently sequential; each question evaluated one-by-one. For parallel, spawn multiple evaluator instances with disjoint question sets.
