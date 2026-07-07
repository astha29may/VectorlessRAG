# Evaluation

> Guide for measuring and validating the Vectorless RAG POC using established quality metrics.

## What Is Being Measured

The POC is evaluated on three core quality dimensions:

1. **Grounding (Retrieval Quality)** — How well the selected evidence answers the question
   - Metric: Grounding Score (0.0–1.0)
   - Definition: Evaluator judges if answer is fully supported by retrieved evidence
   - Target: >= 0.70

2. **Coverage (Completeness)** — Whether all relevant information is included
   - Metric: Coverage Score (0.0–1.0)
   - Definition: No critical information omitted from the answer
   - Target: = 1.00

3. **Latency (Performance)** — End-to-end response time
   - Metric: p95 latency (milliseconds)
   - Definition: 95th percentile of request latencies
   - Target: < 12,000 ms (12 seconds)

### Secondary Metrics

- **Confidence Score** — Model's internal confidence in answer (used for self-filtering)
- **Constraint Violations** — How many safety rules were triggered
- **Fallback Rate** — % of requests returning low-confidence fallback answers

## How It Is Measured

### Baseline Evaluation (20 Questions)

The POC includes a pre-curated evaluation dataset:
```
data/evaluation_questions.json
```

**Format:**
```json
[
  {
    "question_id": "eval-001",
    "question": "How do I install the product?",
    "expected_answer_summary": "Installation requires unboxing, checking system requirements, and running the installer.",
    "grounding_category": "installation"
  },
  ...
]
```

### Evaluation Workflow

1. **Run the evaluation script**
   ```bash
   python scripts/run_evaluation.py
   ```
   
2. **Script executes each question against the POC**
   - Calls `orchestrator.execute()` with each question
   - Measures response time
   - Collects answer, confidence, and trace

3. **Manual or automated grading** (currently manual)
   - Inspector reads the generated answer
   - Compares against expected answer summary
   - Scores grounding (0.0–1.0) and coverage (0/1)

4. **Aggregate results**
   - Average grounding across all 20 questions
   - Coverage distribution (% of questions with coverage=1.0)
   - Latency percentiles (p50, p95, p99)

### Evaluation Output

After `python scripts/run_evaluation.py`, you get:

```
Vectorless RAG Evaluation Results
==================================
Total Questions: 20
Grounding: 0.78 (avg), min=0.60, max=0.95
Coverage: 0.85 (15/20 questions)
Latency (ms):
  p50: 250
  p95: 890
  p99: 1200

Confidence Distribution:
  High (>= 0.75): 16 questions
  Medium (0.50-0.75): 3 questions
  Low (< 0.50): 1 question

Fallback Rate: 5% (1/20)
```

## Sample Inputs / Prompts / Scenarios

### Sample Evaluation Questions

From `data/evaluation_questions.json`:

| Question | Category | Expected Answer Summary |
| --- | --- | --- |
| "How do I install the product?" | Installation | Unbox, verify components, install software from CD/USB |
| "What are the system requirements?" | Requirements | 64-bit Windows/Linux, 8GB RAM minimum |
| "How do I troubleshoot connection errors?" | Troubleshooting | Check network, restart device, verify firewall rules |
| "What is the warranty coverage?" | Warranty | 1-year limited hardware warranty, 90-day support |
| "How do I update the firmware?" | Maintenance | Download from vendor website, run updater tool |

### Scenario Types

1. **Factual Lookup** — "What is the default port number?"
   - Tests: Ability to find specific factual information
   - Expected: Exact answer (e.g., "Port 8080")

2. **Procedural** — "How do I configure RAID?"
   - Tests: Ability to extract step-by-step instructions
   - Expected: Complete, ordered steps

3. **Comparative** — "What are the differences between product versions?"
   - Tests: Ability to synthesize multiple sections
   - Expected: Clear comparison with key differences

4. **Troubleshooting** — "Why is my device not booting?"
   - Tests: Ability to identify root cause from symptoms
   - Expected: Diagnostic steps and likely causes

## Acceptance Criteria

### POC Acceptance Rubric

| Metric | Target | Acceptance |
| --- | --- | --- |
| **Grounding** | >= 0.70 | ✅ PASS if avg >= 0.70 |
| **Coverage** | >= 0.85 (17/20) | ✅ PASS if >= 85% |
| **Latency p95** | < 12,000 ms | ✅ PASS if p95 < 12s |
| **Confidence** | >= 0.70 on avg | ✅ PASS if avg >= 0.70 |
| **Tests Pass** | 100% | ✅ PASS if no failures |
| **Documentation** | Complete | ✅ PASS if all sections filled |

### Pass / Fail Verdict

- **PASS (7.0+/10)**: All metrics meet target AND all tests pass AND docs complete
- **IMPROVEMENTS NEEDED (5.0–6.9/10)**: Some metrics miss target OR test failures OR incomplete docs
- **FAIL (< 5.0/10)**: Multiple metrics fail OR critical bugs OR missing documentation

## Latency / Reliability Expectations

### Latency Targets

- **p50 (Median)**: < 500 ms — Fast, typical case
- **p95**: < 12,000 ms — Acceptable worst case
- **p99**: < 30,000 ms — Very rare slow case

### Latency Breakdown (Expected)

Typical 500ms response composed of:
- Question Analysis: ~50 ms
- Tree Search: ~150 ms
- Evidence Assembly: ~50 ms
- LLM Call (mocked): ~150 ms
- Overhead: ~100 ms

When deploying to Azure with real LLM:
- LLM Call (Azure OpenAI): ~1,000–5,000 ms
- Expected p95: 5,000–10,000 ms

### Reliability

- **Availability**: 99.0% (< 1 failure per 100 requests)
- **Error Recovery**: All errors return fallback answer (0.0 confidence) — never crash
- **Graceful Degradation**: If LLM times out, return fallback; system stays available

## Failure Interpretation

### Grounding < 0.70

**Meaning**: Answers are not well-grounded in retrieved evidence.

**Possible causes**:
- Tree search is retrieving wrong sections
- Document structure is poor (bad headings)
- Question is ambiguous or off-topic
- LLM is hallucinating despite prompt constraints

**Actions**:
- Review a few low-grounding answers manually
- Check if tree contains relevant sections (tree building issue)
- Try improving question specificity
- Add more detailed section summaries in document

### Coverage < 0.85

**Meaning**: Many answers are incomplete or missing key information.

**Possible causes**:
- Evidence truncation (max_chars limit too low)
- Tree search not returning enough nodes
- LLM output truncated (max_tokens too low)
- Document lacks comprehensive coverage

**Actions**:
- Increase `evidence_max_chars` to 3000 and re-test
- Increase `max_candidates` to 30 and re-test
- Increase LLM `max_tokens` to 1000
- Review document to ensure all topics are covered

### Latency p95 > 12 seconds

**Meaning**: Some requests are slow, impacting user experience.

**Possible causes**:
- LLM service latency (if using real API)
- Tree is too deep (high max_depth)
- Evidence assembly is slow (large bundles)
- System under load

**Actions**:
- Check LLM call latency: log `llm_latency_ms` from metadata
- Reduce `tree_max_depth` to 2 (fewer nodes to search)
- Reduce `max_candidates` to 10
- Profile with `cProfile` to find bottleneck

### Confidence < 0.70

**Meaning**: Model is unsure of answers, leading to many fallback responses.

**Possible causes**:
- Evidence has too many nodes (model uncertain which is best)
- Question is outside document scope
- Tree search is returning low-relevance nodes
- Constraint violations reducing confidence

**Actions**:
- Review confidence_rationale in low-confidence answers
- Check if questions are document-relevant
- Tighten search scoring weights (increase `lm_weight`)
- Reduce `max_candidates` to force higher-confidence selections

### Test Failures

**Meaning**: Unit or integration tests are failing.

**Actions**:
1. Run with verbose output: `pytest tests/unit/ -vv`
2. Check logs for ERROR or CRITICAL entries
3. Review recent code changes using `git log`
4. Check for environment-specific issues (missing config, file paths)

## Continuous Evaluation (Post-POC)

### Baseline Comparison

After improvements, compare against baseline:
```bash
# Run evaluation and save results
python scripts/run_evaluation.py > results_v1.txt

# After fixes
python scripts/run_evaluation.py > results_v2.txt

# Compare (on macOS/Linux)
diff results_v1.txt results_v2.txt
```

### Monitoring in Production (Future)

When deployed to Azure:
1. Collect grounding scores from human feedback
2. Track latency metrics via Application Insights
3. Set up automated alerts if metrics degrade
4. Monthly evaluation runs with fresh question set
5. Retrain LLM scoring component if needed

## Debugging Evaluation Failures

### Q: Evaluation script crashes
**A**: Check if `data/evaluation_questions.json` exists and is valid JSON
```bash
python -c "import json; json.load(open('data/evaluation_questions.json'))"
```

### Q: All answers are low confidence
**A**: Check if document has proper sections. Run:
```bash
python -c "
from src.tree_builder import TreeBuilder
tree = TreeBuilder().build_from_pdf('sample.pdf')
print(f'Tree depth: {tree.max_depth}, Nodes: {len(tree.flatten())}')
"
```

### Q: Latency is very high (> 30s)
**A**: This indicates an issue beyond the mocked system. Check:
- Is the mock LLM set up correctly in evaluation?
- Is there a real LLM API call happening?
- Run a single question with timing:
```bash
time python -c "
from src.orchestrator import Orchestrator
o = Orchestrator()
r = o.execute('Sample question', ['sample.pdf'])
"
```

