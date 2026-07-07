# AnswerContract

**Status**: Active  
**Version**: 1.0  
**Published by**: AI Lane (Task A-1/A-2/A-3: Answer Generator with Constraints & Confidence)  
**Consumed by**: Backend Lane (Task R-3: Orchestrator), Data Lane (Task E-1: Evaluation Harness)  
**Blocking**: Task R-3 (for response formatting), Task E-1 (for evaluation)

---

## 1. Summary

The AnswerContract defines the final answer output produced by the LLM-based answer generator after grounding in evidence nodes and applying constraint enforcement and confidence scoring. This is the direct output returned to the user/evaluator and the primary input to the evaluation harness.

---

## 2. Answer Entity

Represents a complete answer with supporting evidence and metadata.

### 2.1 JSON Schema

```json
{
  "answer_id": "string (UUID, required)",
  "question": "string (the original user question)",
  "question_id": "string (reference to evaluation question, if applicable)",
  "answer_text": "string (the generated answer, grounded in evidence nodes)",
  "evidence_node_ids": ["string"] (node_ids used to ground the answer, ordered by relevance)",
  "evidence_bundle": {
    "nodes": [
      {
        "node_id": "string",
        "document_id": "string",
        "heading": "string",
        "content_snippet": "string (relevant excerpt from node, <= 500 chars)",
        "breadcrumb": "string (e.g., 'Manual > Chapter 1 > Section 1.2')"
      }
    ],
    "total_chars": "integer (total character count of all evidence)",
    "truncated": "boolean (true if evidence was truncated)"
  },
  "confidence_score": "float (0.0-1.0; reflects quality of grounding and answer coherence)",
  "confidence_level": "string (enum: 'high', 'medium', 'low'; derived from confidence_score)",
  "confidence_rationale": "string (brief explanation of why confidence is low, if applicable)",
  "generation_metadata": {
    "llm_model": "string (e.g., 'gpt-4', 'local-llama')",
    "llm_latency_ms": "float",
    "answer_generation_latency_ms": "float (end-to-end: evidence assembly + LLM call + constraint check)",
    "constraint_violations": "integer (count of times answer violated evidence constraints)",
    "was_constrained": "boolean (true if final answer was modified to satisfy constraints)"
  },
  "timestamp": "ISO8601 string"
}
```

### 2.2 Constraints

- `answer_id` must be unique across a session.
- `answer_text` must be non-empty.
- `evidence_node_ids` must have >= 1 element (answer must be grounded).
- `evidence_node_ids` must reference valid nodes (from TreeSchema).
- `confidence_score` must be in [0.0, 1.0].
- `confidence_level` derived from confidence_score:
  - high: >= 0.75
  - medium: [0.50, 0.75)
  - low: < 0.50
- `llm_latency_ms` must be >= 0; typically 1000-3000ms.
- `constraint_violations` must be >= 0 (count of constraint failures).

### 2.3 Example

```json
{
  "answer_id": "ans-001",
  "question": "How do I install the Hitachi XYZ product?",
  "question_id": "eval-001",
  "answer_text": "Based on the documentation, to install the Hitachi XYZ product: 1) Unbox the device and verify all components are included. 2) Check system requirements (64-bit Windows/Linux, 8GB RAM minimum). 3) Connect hardware: plug in power cord, connect network cable. 4) Install software from the provided CD or download the latest version. 5) Run the installer and follow on-screen prompts. 6) Configure initial settings (language, timezone, admin password). 7) Restart the device and verify it starts normally.",
  "evidence_node_ids": ["doc-001:node_1_0", "doc-001:node_2_2"],
  "evidence_bundle": {
    "nodes": [
      {
        "node_id": "doc-001:node_1_0",
        "document_id": "doc-001",
        "heading": "Chapter 1: Getting Started",
        "content_snippet": "To get started with your Hitachi device, first unbox it carefully and verify that all components listed in the system requirements are included...",
        "breadcrumb": "Product XYZ Installation Manual > Chapter 1: Getting Started"
      },
      {
        "node_id": "doc-001:node_2_2",
        "document_id": "doc-001",
        "heading": "Hardware Setup",
        "content_snippet": "Before installation, ensure the following hardware components are available and connected: power cord (included), network cable (optional for networked deployment), USB keyboard/mouse...",
        "breadcrumb": "Product XYZ Installation Manual > Chapter 2: Installation > Hardware Setup"
      }
    ],
    "total_chars": 1247,
    "truncated": false
  },
  "confidence_score": 0.87,
  "confidence_level": "high",
  "confidence_rationale": null,
  "generation_metadata": {
    "llm_model": "gpt-4",
    "llm_latency_ms": 2345.6,
    "answer_generation_latency_ms": 2567.8,
    "constraint_violations": 0,
    "was_constrained": false
  },
  "timestamp": "2025-01-15T10:35:02Z"
}
```

---

## 3. Answer Text Template & Grounding

### 3.1 Answer Template (for Constraint Enforcement)

To enforce grounding in evidence, answers should follow this template structure:

```
[Confidence prefix, if confidence < 0.75]:
- "Based on limited evidence: ..."
- "The documentation provides partial information: ..."
- "No direct answer found, but related information: ..."

[Core answer]:
"Based on the [document title], [section]: [answer content]"

[Optional: list evidence node headings]:
"This information comes from: [node heading 1], [node heading 2], ..."
```

### 3.2 Constraint Rules

The LLM is instructed to:

1. **Ground all claims**: Every statement in the answer must be traceable to at least one evidence node.
2. **Avoid hallucinations**: If evidence does not support a claim, either exclude it or mark as speculative ("The documentation does not explicitly state this, but...").
3. **Cite sources**: Include breadcrumb (section path) for at least the primary evidence node.
4. **Respect boundaries**: If question asks about feature X and evidence only covers feature Y, say "The documentation does not cover feature X. However, feature Y is described as...".

### 3.3 Confidence Scoring

Confidence is a function of retrieval quality and answer coherence:

```
confidence_score = (grounding_score * 0.6) + (coherence_score * 0.4)

where:
  grounding_score = (evidence_node_count / avg_expected_node_count) capped at 1.0
    // expected = 2-3 nodes for typical question
  coherence_score = LLM assessment (0-1) of whether answer flows logically and is internally consistent
    // if constraint violations > 0: coherence_score *= 0.8 (penalize)
```

**Defaults**:
- If evidence_node_count >= 3: grounding_score = 1.0
- If evidence_node_count == 2: grounding_score = 0.8
- If evidence_node_count == 1: grounding_score = 0.6

---

## 4. Evidence Assembly Integration

The evidence bundle is composed by the Evidence Assembler (Task R-2) and passed to the Answer Generator. The answer generator must include the evidence bundle in its output (as reference).

**Integration point**: Evidence Assembler → Answer Generator → Answer Entity (evidence_bundle field).

---

## 5. Constraint Enforcement (Task A-2)

### 5.1 Pre-Generation Constraints

Before calling LLM:
- [ ] Verify evidence nodes are not empty (else return low-confidence fallback).
- [ ] Verify evidence total character count <= configured limit (e.g., 2000 chars); truncate if needed.

### 5.2 Post-Generation Constraints

After LLM returns answer:
- [ ] Verify answer is non-empty.
- [ ] Check for unsupported claims (heuristic: answer length >> evidence length may indicate hallucination).
- [ ] Count constraint violations; adjust confidence_score if violations > 0.
- [ ] If constraint violations >= 2: return fallback message ("Unable to generate confident answer based on available evidence") and set confidence_score < 0.5.

### 5.3 Fallback Responses

If constraints fail or evidence is insufficient:

```
"I don't have sufficient information in the documentation to fully answer this question. 
The closest relevant information is: [list evidence node headings]. 
You may want to consult the vendor support or check the full manual section for more details."
```

---

## 6. Serialization & Storage

Answer entities are typically returned in-memory (to orchestrator and evaluator), but can be persisted to `data/answers.jsonl` for full trace.

### 6.1 JSONL Format

`data/answers.jsonl`:

```jsonl
{"answer_id":"ans-001","question":"How do I install the Hitachi XYZ product?","question_id":"eval-001","answer_text":"Based on the documentation...","evidence_node_ids":["doc-001:node_1_0","doc-001:node_2_2"],"evidence_bundle":{"nodes":[...],"total_chars":1247,"truncated":false},"confidence_score":0.87,"confidence_level":"high","confidence_rationale":null,"generation_metadata":{"llm_model":"gpt-4","llm_latency_ms":2345.6,"answer_generation_latency_ms":2567.8,"constraint_violations":0,"was_constrained":false},"timestamp":"2025-01-15T10:35:02Z"}
```

---

## 7. API Contract (Answer Generator Module Input/Output)

### 7.1 Function Signature

```python
def generate_answer(
    question: str,
    evidence_bundle: EvidenceBundle,
    llm_client: LLMClient,
    config: Config
) -> Answer:
    """
    Generate a grounded answer based on evidence nodes.
    
    Args:
        question: The original user question.
        evidence_bundle: Composed evidence from Evidence Assembler (includes nodes, total_chars, truncated flag).
        llm_client: Initialized LLM client (OpenAI, local Ollama, etc.).
        config: Config with LLM model name, temperature, max_tokens, constraint_mode.
    
    Returns:
        Answer entity with answer_text, evidence_node_ids, confidence_score, and metadata.
    
    Raises:
        ValueError: If evidence_bundle is empty or invalid.
        TimeoutError: If LLM call exceeds configured timeout (default 10s).
        RuntimeError: If constraint violation count is unrecoverable (>= 3); return fallback answer with low confidence instead of raising.
    """
    pass
```

### 7.2 LLM Configuration

- **Model**: Configurable (default: GPT-4 or local Llama 2 70B).
- **Temperature**: 0 (deterministic for reproducibility).
- **Max tokens**: 1000 (typical technical answer is 200-500 tokens).
- **Prompt template**:
  ```
  You are a helpful technical assistant. Answer the following question based ONLY on the provided documentation excerpts.
  
  Question: {question}
  
  Documentation:
  {evidence_bundle}
  
  Rules:
  1. Ground your answer in the documentation. Do not add information not in the docs.
  2. If the documentation doesn't answer the question, say so explicitly.
  3. Include section references (e.g., "According to the Installation Manual, Chapter 2").
  4. Use a professional, clear tone.
  
  Answer:
  ```

### 7.3 Error Handling

- **Empty evidence**: Return fallback with confidence < 0.5.
- **LLM timeout**: Return fallback after 10s; log error.
- **Rate limit (429)**: Retry with exponential backoff (up to 3 retries); if all fail, return fallback.
- **LLM error (5xx)**: Log error; return fallback with confidence < 0.5.

---

## 8. Confidence Scoring Details (Task A-3)

### 8.1 Grounding Score

Measures how well the evidence supports the answer:

```
grounding_score = min(1.0, evidence_node_count / 3.0)
  // 1 node: 0.33, 2 nodes: 0.67, 3+ nodes: 1.0
```

Plus a coverage bonus:
```
if all_expected_doc_ids present in evidence: grounding_score *= 1.1 (capped at 1.0)
if evidence includes specific section referenced in answer: grounding_score *= 1.05 (capped at 1.0)
```

### 8.2 Coherence Score

LLM or heuristic assessment (simplified for POC):

```
coherence_score = 1.0
if answer length < min_expected: coherence_score = 0.7  // too brief
if answer contains contradictions: coherence_score = 0.5  // self-contradictory
if answer references evidence not provided: coherence_score = 0.4  // hallucination
```

### 8.3 Final Confidence

```
confidence_score = (grounding_score * 0.6) + (coherence_score * 0.4)
confidence_level = {
  'high' if confidence_score >= 0.75,
  'medium' if 0.50 <= confidence_score < 0.75,
  'low' if confidence_score < 0.50
}
```

---

## 9. Acceptance Criteria (for AI Lane Tasks A-1, A-2, A-3)

- [ ] **A-1**: LLM generates non-empty answer for sample question + evidence.
- [ ] **A-1**: Answer includes at least one evidence node reference.
- [ ] **A-1**: LLM latency logged and < 5s (typically 1-3s).
- [ ] **A-2**: Constraint enforcement detects unsupported claims (heuristic test case).
- [ ] **A-2**: If constraint violated, answer marked with caveat or rejected gracefully.
- [ ] **A-3**: Confidence score computed; confidence_level derived correctly.
- [ ] **A-3**: Fallback message returned when confidence < 0.5.
- [ ] **Integration**: Answer entity serializes to JSON without loss.
- [ ] **Unit tests**: Cover: empty evidence fallback, multi-node evidence, constraint violation, confidence thresholds.
- [ ] **Integration test**: End-to-end from question → evidence assembly → LLM answer → confidence scoring.

---

## 10. Example Evaluation Workflow

1. **Input**: Question "How do I install the Hitachi XYZ?"
2. **Evidence Assembler produces**: 2 nodes (Chapter 1, Hardware Setup).
3. **LLM generates**: Answer grounded in both nodes, mentions "Installation Manual > Chapter 1" and "Chapter 2 > Hardware Setup".
4. **Constraint check**: No violations; answer references evidence.
5. **Confidence score**: grounding = 0.8 (2 nodes), coherence = 0.9 (clear, follows structure) → confidence = 0.84 (high).
6. **Output**: Answer entity with confidence_score=0.84, confidence_level='high', evidence_node_ids=['doc-001:node_1_0', 'doc-001:node_2_2'].

---

## 11. Notes for Consumers

- **Orchestrator (Task R-3)**: Return this Answer entity directly to the API response.
- **Evaluator (Task E-1)**: Use `confidence_score` and `evidence_node_ids` for grounding validation; use `answer_text` for manual quality review.
- **Logging**: Include `answer_id`, `confidence_level`, `llm_model`, `llm_latency_ms` in correlation trace.

---

## 12. Future Extensions (Not Blocking POC)

- **Chain-of-Thought prompting**: LLM returns step-by-step reasoning before final answer.
- **Answer refinement**: If confidence < 0.6, automatically expand evidence and retry.
- **Multi-model ensemble**: Average confidence scores from multiple LLM calls for higher reliability.
- **Fact verification**: Cross-check answer claims against all tree nodes (not just selected evidence).
