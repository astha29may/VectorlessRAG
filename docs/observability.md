# Observability

> Guide for monitoring, logging, and debugging the Vectorless RAG POC.

## Logging Destinations

### Local Execution

Logs are written to two destinations:

1. **Console Output** (INFO level)
   - Printed to stdout for real-time monitoring
   - Useful for local development

2. **File Logs**
   ```
   logs/vectorless_rag.log
   ```
   - Structured logs with timestamps, module names, and levels
   - Configured in `config/thresholds.yaml` under `logging`:
     ```yaml
     logging:
       level: INFO
       format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
       file: "logs/vectorless_rag.log"
     ```

### Log Levels

- **DEBUG** — Detailed internal state (disabled by default; enable with `VECTORLESS_RAG_LOGGING_LEVEL=DEBUG`)
- **INFO** — Normal operation milestones (tree building, retrieval, answer generation)
- **WARNING** — Constraint violations or degraded behavior
- **ERROR** — Failures that result in fallback answers
- **CRITICAL** — System-level failures

### Example Log Output

```
2026-07-07 10:04:34 - src.answer_generator - INFO - Answer generated: id=abc123, confidence=0.82, violations=0, latency=150.2ms
2026-07-07 10:04:35 - src.tree_search - INFO - Tree search: question_id=eval-001, candidates_returned=5, search_latency_ms=85
2026-07-07 10:04:36 - src.evidence_assembler - WARNING - Evidence exceeds max chars: 2500 > 2000
```

### Future (Azure Application Insights)

When deployed to Azure:
- Logs are automatically sent to **Application Insights**
- Structured logging using the Application Insights SDK
- Query logs via Kusto Query Language (KQL)
- Logs are retained for 30+ days by default (configurable)

## Metrics & Traces

### Key Metrics Collected

All metrics are logged and can be queried from logs:

1. **Question Analysis**
   - Keywords extracted per question
   - Analysis latency (ms)
   - Confidence score (0.0-1.0)

2. **Tree Search**
   - Candidates considered
   - Candidates returned (ranked)
   - Search latency (ms)
   - Scoring breakdowns (heading, tag, LM)

3. **Evidence Assembly**
   - Nodes assembled
   - Total characters extracted
   - Truncation events
   - Assembly latency (ms)

4. **Answer Generation**
   - LLM latency (ms)
   - Answer length (characters)
   - Constraint violations
   - Confidence score
   - Generation latency (ms)

### Distributed Tracing with Correlation IDs

Each orchestrator execution gets a unique **correlation_id** that flows through all stages:

```python
from src.orchestrator import Orchestrator

orchestrator = Orchestrator()
response = orchestrator.execute(question="How do I install?", document_paths=["doc.pdf"])

print(f"Correlation ID: {response.correlation_id}")
print(f"Trace: {response.trace}")
```

**Example trace:**
```json
{
  "correlation_id": "req-12345abcde",
  "pipeline_stage": "answer_generation",
  "module": "answer_generator",
  "event": "Answer generated",
  "timestamp": "2026-07-07T10:04:34.401Z",
  "metadata": {
    "answer_id": "abc123",
    "confidence": 0.82,
    "constraint_violations": 0,
    "latency_ms": 150.2
  }
}
```

Use this ID to trace a single request end-to-end:
```bash
grep "req-12345abcde" logs/vectorless_rag.log
```

### Future (Azure Distributed Tracing)

- Integration with **Azure Application Insights** distributed tracing
- Automatic correlation ID propagation across services
- Dependency tracking (storage, LLM service calls)
- End-to-end transaction view

## Dashboards

### Local Execution

No built-in dashboards. Instead, use text log inspection:

```bash
# View latest 50 lines of logs
tail -50 logs/vectorless_rag.log

# Search for errors
grep "ERROR" logs/vectorless_rag.log

# Filter by module
grep "answer_generator" logs/vectorless_rag.log

# Find slow operations (>1000ms)
grep -E "latency.*[0-9]{4,}" logs/vectorless_rag.log
```

### Evaluation Summary Dashboard

After running the evaluation, view aggregate metrics:

```bash
python scripts/run_evaluation.py
# Outputs:
# - Grounding score (avg, min, max)
# - Coverage (avg, min, max)
# - Latency (p50, p95, p99)
# - Confidence distribution
```

### Future (Azure Dashboard)

- **Application Insights Dashboard**
  - Request rate and latency (p50, p95, p99)
  - Error rate and exception types
  - Dependency failures (storage, LLM)
  - Custom metrics visualization
  - Health status

Example KQL query for Azure:
```kusto
customMetrics
| where name == "answer_latency_ms"
| summarize avg_latency = avg(value), p95 = percentile(value, 95) by bin(timestamp, 5m)
```

## Alerting

### Local Execution

No automated alerts. Manually monitor logs:

```bash
# Watch logs in real-time (macOS/Linux)
tail -f logs/vectorless_rag.log

# Or watch for specific patterns
while true; do
  grep "ERROR" logs/vectorless_rag.log | tail -1
  sleep 10
done
```

### Future (Azure)

Configure alerts in Application Insights:

1. **High Error Rate**
   - Alert if error_rate > 5% over 5 minutes
   - Recipient: On-call team

2. **High Latency**
   - Alert if p95_latency > 12 seconds over 10 minutes
   - Recipient: Performance team

3. **Low Confidence**
   - Alert if avg_confidence_score < 0.70 over 1 hour
   - Recipient: Data team (may indicate poor document structure)

4. **Storage Access Failure**
   - Alert on persistent Blob Storage access errors
   - Recipient: Infra team

## Correlation / Request Tracing

### How to Trace a Single Request

1. **Get the correlation_id from orchestrator response**
   ```python
   response = orchestrator.execute(...)
   correlation_id = response.correlation_id
   print(f"Correlation ID: {correlation_id}")
   ```

2. **Search logs for all events with this ID**
   ```bash
   grep "req-12345abcde" logs/vectorless_rag.log
   ```

3. **Understand the flow**
   - Each line shows one step (question analysis → search → assembly → generation)
   - Timestamps show the order and duration
   - Metadata shows inputs and outputs at each stage

### Example Full Trace

```
10:04:34.101 - [req-001] question_analyzer: Analyzing "How do I install?"
10:04:34.150 - [req-001] question_analyzer: Keywords: [install, setup, product]; confidence=0.92
10:04:34.151 - [req-001] tree_search: Searching tree for keywords
10:04:34.200 - [req-001] tree_search: Found 5 candidates; best match score=0.87
10:04:34.201 - [req-001] evidence_assembler: Assembling evidence from nodes
10:04:34.250 - [req-001] evidence_assembler: 250 chars extracted
10:04:34.251 - [req-001] answer_generator: Calling LLM
10:04:34.400 - [req-001] answer_generator: LLM response: "To install, first unbox..."
10:04:34.401 - [req-001] orchestrator: Answer complete; confidence=0.82
```

## How to Investigate Issues

### Symptom: Low Confidence Score (<0.50)

1. **Check logs for warnings**
   ```bash
   grep "req-001" logs/vectorless_rag.log | grep -i "warning\|error"
   ```

2. **Possible causes**
   - No evidence nodes found (tree search returned 0 results)
   - Evidence too short or truncated
   - LLM confidence reduction (constraint violation detected)

3. **Fix**
   - Verify question matches document content
   - Check tree building (did it find section headings?)
   - Try a more specific question

### Symptom: LLM Timeout

1. **Check error logs**
   ```bash
   grep "req-001" logs/vectorless_rag.log | grep "TimeoutError"
   ```

2. **Causes**
   - LLM service is slow or unavailable
   - Evidence bundle too large (LLM struggling with context)
   - Network latency

3. **Fix**
   - Increase timeout in config: `VECTORLESS_RAG_LM_TIMEOUT_SECONDS=10`
   - Reduce evidence max chars: `VECTORLESS_RAG_EVIDENCE_MAX_CHARS=1500`
   - Check network connectivity

### Symptom: PDF Parse Failure

1. **Check PDF parser logs**
   ```bash
   grep "pdf_parser" logs/vectorless_rag.log | grep -i "error\|failed"
   ```

2. **Causes**
   - PDF is encrypted or corrupted
   - Unsupported PDF format
   - Missing `reportlab` dependency

3. **Fix**
   - Try with a different PDF
   - Install `reportlab`: `pip install reportlab`
   - Check PDF validity with external tool

### Distinguishing Code vs Config vs Infra Issues

| Issue Type | Symptom | How to Debug |
| --- | --- | --- |
| **Code bug** | Repeated failure on same input; stack trace in logs | Check logs for exception types; re-run tests |
| **Config issue** | Works locally, fails in different environment; wrong thresholds | Verify config file exists; check env var overrides |
| **Infra issue** | Network timeout; service unavailable errors | Check service health; verify networking |

## Success / Failure Signals

### Success Signals

- ✅ **Answer generated with confidence >= 0.70** — High confidence answer grounded in evidence
- ✅ **No constraint violations** — Answer length reasonable relative to evidence
- ✅ **Latency < 5 seconds** — System responding within SLA
- ✅ **All tests pass** — `pytest tests/ -v` returns 82 passed, 3 skipped
- ✅ **Logs show INFO level events** — No ERROR or CRITICAL logs

Example success log:
```
10:04:34 - answer_generator - INFO - Answer generated: id=abc123, confidence=0.82, violations=0, latency=150.2ms
```

### Failure Signals

- ❌ **Fallback answer returned** — Confidence < 0.50; indicates low evidence quality
- ❌ **Constraint violation detected** — Answer >> evidence length
- ❌ **Timeout errors in logs** — LLM call exceeds max_tokens or timeout_seconds
- ❌ **Test failures** — `pytest tests/` shows failures or errors
- ❌ **ERROR logs** — Indicates recoverable failure (fallback used)
- ❌ **CRITICAL logs** — Indicates unrecoverable system failure

Example failure log:
```
10:04:34 - answer_generator - ERROR - LLM call failed (TimeoutError); returning fallback
10:04:34 - answer_generator - INFO - Answer generated: id=abc123, confidence=0.0, violations=1, latency=5000ms
```

## Debugging Checklist

When something isn't working:

- [ ] Check logs: `tail -50 logs/vectorless_rag.log`
- [ ] Run unit tests: `pytest tests/unit/ -v`
- [ ] Verify config: `python -c "from src.config import Config; Config()"`
- [ ] Check correlation ID in trace for all stages
- [ ] Search for ERROR or CRITICAL in logs
- [ ] Try with a simpler question or shorter document
- [ ] Verify all dependencies installed: `pip list | grep -E "pyyaml|pytest|langsmith"`
- [ ] Check file permissions on `config/thresholds.yaml` and `logs/` directory

