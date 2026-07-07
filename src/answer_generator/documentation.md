# answer_generator Module Documentation

## 1. Summary

The `answer_generator` module (Tasks A-1, A-2, A-3) implements LLM-based answer generation with evidence grounding, constraint enforcement, and confidence scoring. It takes question and evidence data as input and produces structured Answer entities with explicit confidence levels and traceability to evidence nodes.

**Core responsibility**: Transform evidence-based questions into grounded, verified answers using language models, with built-in hallucination detection and confidence assessment.

---

## 2. Design of the Module

### 2.1 Architecture Overview

The answer_generator module has three layered responsibilities:

1. **A-1 (Answer Generation)**: Takes a question and evidence bundle, constructs a grounded prompt, and calls an LLM to generate answer text.
2. **A-2 (Constraint Enforcement)**: Detects unsupported claims and potential hallucinations by comparing answer length to evidence length; flags constraint violations.
3. **A-3 (Confidence Scoring)**: Computes confidence as a weighted formula of grounding quality (evidence node count) and coherence (internal consistency and constraint compliance).

### 2.2 Key Classes

- **`AnswerGenerator`**: Main class that orchestrates answer generation with all three tasks.
  - `answer_from_evidence(question, evidence_bundle, question_id)` — generates an Answer entity
  - `_build_prompt()` — constructs grounded LLM prompt
  - `_compute_confidence()` — calculates confidence score
  - `_create_fallback_answer()` — returns safe fallback if confidence insufficient

- **`LLMClient`**: Abstract interface for LLM calls.
  - `complete(prompt, temperature, max_tokens, timeout_seconds)` — returns `{"text": str, "latency_ms": float}`

- **`MockLLMClient`**: Test double for deterministic testing.

### 2.3 Data Flow

```
Question + Evidence Bundle
  ↓
Prompt Construction (grounded template, A-2)
  ↓
LLM Call (temperature=0, deterministic)
  ↓
Answer Text + Latency
  ↓
Constraint Check (answer >> evidence?, A-2)
  ↓
Confidence Scoring (grounding + coherence, A-3)
  ↓
Answer Entity (with metadata, fallback if confidence < 0.50, A-3)
```

### 2.4 Constraint Enforcement (A-2)

**Pre-generation constraints**:
- Verify evidence is non-empty (else return fallback).
- Check total evidence size <= config limit (default 2000 chars).

**Post-generation constraints**:
- Flag if answer length > 3x evidence length (potential hallucination).
- Count constraint violations; adjust confidence_score if violations > 0.

**Fallback condition**: If confidence < 0.50, return fallback message:
```
"I don't have sufficient information in the documentation to fully answer this question. 
Please consult the vendor support or check the full manual for more details."
```

### 2.5 Confidence Scoring Formula (A-3)

```
confidence_score = (grounding_score * 0.6) + (coherence_score * 0.4)

where:
  grounding_score = min(1.0, evidence_node_count / 3.0)
    // Expected 2-3 nodes; capped at 1.0
  
  coherence_score = 1.0 (default)
    // Reduced by 0.2 per constraint violation (min 0.6)
    // Reduced by 0.1 if evidence truncated
```

**Confidence levels**:
- **high**: score >= 0.75
- **medium**: 0.50 <= score < 0.75
- **low**: score < 0.50

---

## 3. Pre-requisites

### 3.1 System Dependencies

- Python 3.10+
- PyYAML (config loading)
- OpenAI Python SDK (if using OpenAI models)
- pytest, pytest-mock (for testing)

### 3.2 Configuration Requirements

Module requires:
- `config/thresholds.yaml` — LLM model, temperature, max_tokens, timeouts, constraint thresholds
- Environment variable `VECTORLESS_RAG_CONFIG` (optional override)

### 3.3 Upstream Dependencies

- **D-1 (Data Models)**: Requires `Answer`, `EvidenceBundle`, `EvidenceNode` entities
- **D-2 (Logging)**: Uses `src.observability` for structured logging
- **R-2 (Evidence Assembler)**: Consumes evidence bundles (nodes with snippets + breadcrumbs)

### 3.4 Upstream Contracts

- **TreeSchema** (consumed): Defines TreeNode structure; answer_generator references node_ids from tree
- **AnswerContract** (publishes): Defines Answer entity schema and output format

---

## 4. End-to-End Flow

### 4.1 Happy Path: Good Evidence, High Confidence

1. **Input**: `question="How do I install?"`, `evidence_bundle=[node_1, node_2, node_3]`
2. **Build prompt**: Grounded template with evidence snippets injected
3. **Call LLM**: temperature=0, max_tokens=1000, timeout=10s
4. **Receive answer**: ~2000ms latency, 300-500 token response
5. **Check constraints**:
   - Answer length (500 chars) vs evidence (900 chars): ratio 0.56 < 3.0 ✓
   - No violations
6. **Score confidence**:
   - grounding_score = min(1.0, 3/3) = 1.0
   - coherence_score = 1.0 (no violations)
   - confidence_score = 1.0 * 0.6 + 1.0 * 0.4 = 1.0 (capped) → 0.95
   - confidence_level = "high"
7. **Output**: Answer entity with `confidence_score=0.95, confidence_level="high", evidence_node_ids=[...]`

### 4.2 Hallucination Path: Evidence Insufficient, Low Confidence

1. **Input**: `question="..."`, `evidence_bundle=[node_1]` (only 1 node, minimal content)
2. **Build prompt** & **call LLM**
3. **Receive answer**: LLM generates 800 chars despite minimal evidence
4. **Check constraints**:
   - Answer (800 chars) >> evidence (100 chars): ratio 8.0 > 3.0 ✗
   - constraint_violations = 1
5. **Score confidence**:
   - grounding_score = min(1.0, 1/3) ≈ 0.333
   - coherence_score = 1.0 * (1.0 - 0.2) = 0.8 (1 violation)
   - confidence_score = 0.333 * 0.6 + 0.8 * 0.4 = 0.2 + 0.32 = 0.52
   - confidence_level = "medium"
6. **Output**: Answer with reduced confidence; include caveat in rationale

### 4.3 Fallback Path: Empty Evidence or Low Confidence

1. **Input**: `question="..."`, `evidence_bundle=[]` (empty)
2. **Pre-constraint check**: No evidence nodes detected
3. **Return fallback immediately**:
   - answer_text = fallback message
   - evidence_node_ids = []
   - confidence_score = 0.0
   - confidence_level = "low"
   - confidence_rationale = "Fallback: No evidence available"

---

## 5. External Services & Configuration

### 5.1 LLM Service

**Required**: LLM endpoint (OpenAI, Azure OpenAI, or local via Ollama)

**Configuration**:
```yaml
answer_generation:
  model: "gpt-4"              # Model identifier
  temperature: 0.0            # Deterministic (no randomness)
  max_tokens: 1000            # Output limit
  timeout_seconds: 10         # API call timeout
```

**Integration**: Implement `LLMClient` interface; inject via `AnswerGenerator(llm=my_client)`

### 5.2 Configuration File

**Path**: `config/thresholds.yaml`

**Key settings**:
```yaml
answer_generation:
  max_evidence_chars: 2000       # Max total evidence size
  max_answer_to_evidence_ratio: 3.0  # Hallucination threshold
  min_confidence_for_answer: 0.50    # Fallback threshold
```

### 5.3 Dependencies on Other Modules

- **Evidence Assembler (R-2)**: Provides EvidenceBundle with node snippets
- **Orchestrator (R-3)**: Calls answer_generator as final pipeline stage
- **Evaluation Harness (E-1)**: Consumes Answer entities for grading

---

## 6. Local Setup

### 6.1 Installation

```bash
# Clone repo and install dependencies
pip install -r requirements.txt

# Verify config exists
ls config/thresholds.yaml
```

### 6.2 Running Tests Locally

```bash
# Unit tests (A-1, A-2, A-3 logic)
pytest tests/unit/test_answer_generator.py -v

# Integration tests (end-to-end workflows)
pytest tests/integration/test_answer_generator_integration.py -v

# All tests together
pytest tests/unit/test_answer_generator.py tests/integration/test_answer_generator_integration.py -v
```

### 6.3 Quick Start Example

```python
from src.answer_generator import AnswerGenerator, MockLLMClient
from src.models.answer import EvidenceBundle, EvidenceNode

# Create mock LLM for testing
llm = MockLLMClient(
    response_text="Based on the documentation: The answer is..."
)
gen = AnswerGenerator(llm=llm)

# Create evidence
evidence = EvidenceBundle(
    nodes=[
        EvidenceNode(
            node_id="doc:node_1",
            document_id="doc",
            heading="Section 1",
            content_snippet="This is evidence content...",
            breadcrumb="Manual > Section 1"
        )
    ],
    total_chars=150,
    truncated=False
)

# Generate answer
answer = gen.answer_from_evidence(
    question="What is X?",
    evidence_bundle=evidence,
    question_id="eval-001"
)

print(f"Answer: {answer.answer_text}")
print(f"Confidence: {answer.confidence_level} ({answer.confidence_score:.2f})")
print(f"Evidence nodes: {answer.evidence_node_ids}")
```

---

## 7. Cloud Setup

### 7.1 Azure Deployment Model

Planned for future iteration. For POC, all processing is local.

**Recommended Azure services** (when cloud-ready):
- **Azure OpenAI**: LLM endpoint (replaces mock or local LLM)
- **Azure Container Apps**: Runtime host for answer_generator service
- **Azure Key Vault**: Store LLM endpoint keys and config
- **Application Insights**: Telemetry for answer generation latency, confidence distribution

### 7.2 Environment Variables (When Deployed)

```bash
VECTORLESS_RAG_CONFIG=config/thresholds.yaml    # Config path
OPENAI_API_KEY=<key>                            # LLM API key (from Key Vault)
OPENAI_API_BASE=https://<azure-openai>.openai.azure.com/
```

---

## 8. Publish / Refresh Workflow

### 8.1 Publishing AnswerContract

**When**: After A-3 complete (day 9-10)
**Action**: Finalize and publish [gan-harness/contracts/AnswerContract.md](../../gan-harness/contracts/AnswerContract.md)
**Content**: Answer entity schema, constraints, confidence scoring formula, example

**Unblocks**: Backend R-3 (orchestrator finalizes integration with Answer output format)

### 8.2 Contract Versioning

- **AnswerContract version**: 1.0 (initial)
- **Breaking changes**: Require version increment and downstream coordination

### 8.3 Updating answer_generator When Contracts Change

1. If AnswerContract schema changes → update `Answer` dataclass in `src/models/answer.py`
2. If confidence formula changes → update `_compute_confidence()` method
3. If thresholds change → update `config/thresholds.yaml`
4. Run tests: `pytest tests/ -v` to ensure backward compatibility

---

## 9. Code Structure

### 9.1 File Organization

```
src/
├── answer_generator.py
│   ├── LLMClient (abstract)
│   ├── MockLLMClient (test double)
│   └── AnswerGenerator (main class)
│       ├── answer_from_evidence()
│       ├── _build_prompt()
│       ├── _compute_confidence()
│       └── _create_fallback_answer()
├── models/
│   └── answer.py (Answer, AnswerMetadata, EvidenceBundle, EvidenceNode)
├── config.py (Config loader)
└── observability.py (Logging)

tests/
├── unit/
│   └── test_answer_generator.py
│       ├── TestAnswerGenerationA1 (5 tests)
│       ├── TestConstraintEnforcementA2 (4 tests)
│       ├── TestConfidenceScoringA3 (5 tests)
│       └── TestAnswerOutputContract (2 tests)
└── integration/
    └── test_answer_generator_integration.py
        ├── TestAnswerGeneratorIntegration (8 tests)
        └── TestAnswerGeneratorErrorHandling (2 tests)

config/
└── thresholds.yaml
```

### 9.2 Class Responsibilities

**`AnswerGenerator`**:
- Orchestrates A-1, A-2, A-3 in sequence
- Manages LLM lifecycle (call, timeout, error handling)
- Computes confidence and applies fallback logic

**`LLMClient`**:
- Abstract interface; implementable by OpenAI, Azure OpenAI, Ollama, etc.

**`Answer` entity**:
- Dataclass with JSON serialization
- Enforces AnswerContract constraints

---

## 10. Operating Modes

### 10.1 Deterministic Mode (Default for POC)

- Temperature = 0.0
- Fixed seed (where applicable)
- Same question + evidence → same answer across runs
- Used for: evaluation, baseline reproducibility

### 10.2 Production Mode (Future)

- Temperature > 0.0 (adds variety)
- Cost controls (token budgeting per call)
- Rate limiting (429 backoff)
- Observability enhancements (tracing, metrics)

### 10.3 Test/Debug Mode

- MockLLMClient for fast iteration
- Configurable responses for edge case testing
- Full logging at DEBUG level

---

## 11. Debugging Tips

### 11.1 Low Confidence Answers

**Symptom**: All answers have confidence < 0.50, fallback returned

**Root causes**:
- Insufficient evidence nodes (< 1-2 expected)
- Evidence severely truncated
- Evidence retrieval failing upstream (R-2)

**Debug steps**:
```python
# Check evidence count and size
print(f"Nodes: {len(evidence_bundle.nodes)}")
print(f"Total chars: {evidence_bundle.total_chars}")
print(f"Truncated: {evidence_bundle.truncated}")

# Check grounding_score calculation
grounding = min(1.0, len(evidence_bundle.nodes) / 3.0)
print(f"Grounding score: {grounding}")
```

### 11.2 Hallucinations Detected

**Symptom**: Constraint violations flagged; answer >> evidence

**Debug steps**:
```python
# Check answer vs evidence length ratio
answer_len = len(answer.answer_text)
evidence_len = evidence_bundle.total_chars
ratio = answer_len / evidence_len if evidence_len > 0 else 0
print(f"Answer/Evidence ratio: {ratio:.2f}")

# Check constraint_violations count
print(f"Violations: {answer.generation_metadata.constraint_violations}")
```

### 11.3 Latency Issues

**Symptom**: LLM call timeout or p95 latency > 12s

**Debug steps**:
```python
# Check LLM latency separately
print(f"LLM latency: {answer.generation_metadata.llm_latency_ms}ms")
print(f"Total latency: {answer.generation_metadata.answer_generation_latency_ms}ms")

# If LLM latency > timeout_seconds, increase or add retry logic
```

### 11.4 Empty/Malformed Answers

**Symptom**: answer_text is empty or malformed JSON

**Debug steps**:
1. Verify LLM is returning valid UTF-8
2. Check if answer_text meets minimum length
3. Inspect raw LLM response:
   ```python
   llm_response = llm.complete(prompt, temperature=0.0, max_tokens=1000)
   print(llm_response)
   ```

---

## 12. Incremental Refresh

**Not applicable**: answer_generator does not perform data processing or caching. Each call is stateless and reads configuration fresh.

---

## 13. When to Touch Which File

| Task | File | Reason |
| --- | --- | --- |
| Add new LLM model | `src/answer_generator.py` (create subclass of LLMClient) | New LLM integration |
| Change confidence formula | `src/answer_generator.py` (_compute_confidence method) | Adjust scoring |
| Change constraint thresholds | `config/thresholds.yaml` | Tune hallucination detection |
| Update Answer schema | `src/models/answer.py` | Breaking AnswerContract changes |
| Fix confidence logic | `src/answer_generator.py` + `tests/unit/test_answer_generator.py` | Bug fix with test |
| Add prompt template | `src/answer_generator.py` (_build_prompt method) | Improve grounding |
| Change fallback message | `config/thresholds.yaml` | Update user-facing text |

---

## 14. FAQs

### Q: Why is temperature always 0?

**A**: Determinism is required for:
- Reproducible evaluation (same question → same answer)
- Baseline establishment for future improvements
- Debugging and tracing issues

Production mode may use temperature > 0 for variety.

### Q: How does confidence scoring differ from answer quality?

**A**: 
- **Confidence**: Computed from evidence availability and coherence (output of generator)
- **Quality**: Assessed by evaluator against ground truth (external evaluation metric)

Confidence informs end-users about answer reliability; quality is measured post-facto.

### Q: What happens if evidence nodes are very small?

**A**: Grounding score is low (< 1.0), reducing overall confidence. If evidence_node_count < 1, fallback is returned. Calibrate min_confidence_for_answer threshold in config.

### Q: Can I use a local LLM (e.g., Ollama)?

**A**: Yes. Implement `LLMClient` interface with your local LLM endpoint:
```python
class OllamaClient(LLMClient):
    def complete(self, prompt, ...):
        response = requests.post("http://localhost:11434/api/generate", ...)
        return {"text": response.text, "latency_ms": ...}

gen = AnswerGenerator(llm=OllamaClient())
```

### Q: How is answer_generator tested for hallucinations?

**A**: 
1. **Unit tests**: Mock LLM returns oversized answer; verify constraint violation detected
2. **Integration tests**: Realistic evidence + mocked long response; verify confidence reduced
3. **Evaluation**: Manual spot-check of baseline answers against evidence

### Q: What's the expected answer generation latency?

**A**: 
- LLM call: ~1-3s (depends on model and endpoint)
- Prompt construction + constraint check: < 100ms
- Total: typically 1.5-4s per question
- Target p95: < 5s per answer

### Q: Can I adjust min_confidence_for_answer threshold?

**A**: Yes, in `config/thresholds.yaml`:
```yaml
answer_generation:
  min_confidence_for_answer: 0.50  # Lower for more permissive; higher for stricter
```

Lower → more answers returned (but possibly lower quality)
Higher → fewer answers, only high-confidence

---

## Version History

| Version | Date | Author | Changes |
| --- | --- | --- | --- |
| 1.0 | 2025-01-15 | AI Engineer | Initial implementation (A-1, A-2, A-3) |

