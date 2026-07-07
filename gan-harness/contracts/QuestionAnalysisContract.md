# QuestionAnalysisContract

**Status**: Active  
**Version**: 1.0  
**Published by**: Backend Lane (Task R-1: Question Analyzer)  
**Consumed by**: Backend Lane (Task T-1: Tree Search), Backend Lane (Task R-3: Orchestrator)  
**Blocking**: Task T-1

---

## 1. Summary

The QuestionAnalysisContract defines the output schema of the Question Analyzer module. The analyzer takes a raw user question and produces structured metadata that guides tree search and answer generation. This contract ensures consistent question parsing across the online pipeline.

---

## 2. AnalyzedQuestion Entity

Represents the parsed and classified version of a raw user question.

### 2.1 JSON Schema

```json
{
  "question_id": "string (UUID or sequence ID, required)",
  "raw_question": "string (the original question text, required)",
  "normalized_question": "string (lowercased, whitespace-normalized version)",
  "keywords": {
    "primary": ["string"] (top 3-5 most important terms),
    "secondary": ["string"] (supporting terms),
    "excluded": ["string"] (words to exclude, e.g., 'not', 'don\'t')
  },
  "answer_type": "string (enum: 'definition', 'procedure', 'comparison', 'list', 'explanation', 'unknown')",
  "expected_doc_ids": ["string"] (optional; pre-filtered document IDs, if user specifies),
  "tag_filters": ["string"] (derived tags to filter tree search, e.g., ['installation', 'troubleshooting']),
  "confidence": "float (0.0-1.0; how confident is the analyzer in this parsing)",
  "analysis_latency_ms": "float"
}
```

### 2.2 Constraints

- `question_id` must be unique across a single session.
- `raw_question` must be non-empty and >= 5 characters.
- `keywords.primary` must have >= 1 and <= 5 elements.
- `keywords.secondary` can be empty.
- `answer_type` must be one of the defined enum values.
- `tag_filters` must reference tags that exist in the document corpus (validated against `data/documents.jsonl` tags).
- `confidence` must be in [0.0, 1.0].
- `analysis_latency_ms` must be >= 0 and typically < 100ms.

### 2.3 Example

```json
{
  "question_id": "q-001",
  "raw_question": "How do I install the Hitachi XYZ product?",
  "normalized_question": "how do i install the hitachi xyz product",
  "keywords": {
    "primary": ["install", "hitachi", "xyz"],
    "secondary": ["product"],
    "excluded": []
  },
  "answer_type": "procedure",
  "expected_doc_ids": null,
  "tag_filters": ["installation", "product-xyz"],
  "confidence": 0.92,
  "analysis_latency_ms": 48.3
}
```

---

## 3. Keyword Extraction Logic

### 3.1 Primary Keywords
- Extract top 3-5 terms by frequency or TF-IDF from the question.
- Exclude stop words (the, a, an, is, to, how, what, where, when, why, etc.).
- Preserve noun phrases and key verbs (e.g., "install" not "installing").

### 3.2 Secondary Keywords
- Include supporting terms, proper nouns, and product names.
- Examples: "Hitachi", "manual", "troubleshooting".

### 3.3 Excluded Keywords
- Negation words: "not", "don't", "doesn't", "can't", "won't", "no", "never".
- Used to inform tree search to avoid nodes with negations of the primary topic.

---

## 4. Answer Type Classification

Inferred from question patterns:

| Pattern | Answer Type | Example |
| --- | --- | --- |
| "What is / Define / Explain" | `definition` | "What is the Hitachi XYZ?" |
| "How do I / Steps to / Procedure for" | `procedure` | "How do I install the XYZ?" |
| "Compare / Difference / vs." | `comparison` | "Difference between mode A and B?" |
| "List / What are / Name" | `list` | "List the system requirements." |
| "Why / Reason / Cause" | `explanation` | "Why is my device overheating?" |
| Other / unclear | `unknown` | "Tell me about X." |

---

## 5. Tag Filter Derivation

### 5.1 Tag Matching
- Cross-reference `keywords.primary` against known document tags (from `data/documents.jsonl`).
- If a keyword matches a tag (case-insensitive, substring match allowed), include that tag.
- Example: Question keyword "installation" matches document tag "installation" → include "installation" in filters.

### 5.2 Validation
- Only include tags that exist in the corpus.
- If no tags match, leave `tag_filters` empty (tree search will search across all documents).

---

## 6. Serialization

AnalyzedQuestion is typically consumed in-memory (passed between modules), but can be serialized to a trace log for debugging.

### 6.1 JSON Storage (Optional Debug Log)

`data/question_analyses.jsonl`:

```jsonl
{"question_id":"q-001","raw_question":"How do I install the Hitachi XYZ product?","normalized_question":"how do i install the hitachi xyz product","keywords":{"primary":["install","hitachi","xyz"],"secondary":["product"],"excluded":[]},"answer_type":"procedure","expected_doc_ids":null,"tag_filters":["installation","product-xyz"],"confidence":0.92,"analysis_latency_ms":48.3}
```

---

## 7. API Contract (Question Analyzer Module Input/Output)

### 7.1 Input
```python
def analyze_question(raw_question: str, expected_doc_ids: List[str] = None) -> AnalyzedQuestion:
    """
    Parse and classify a user question.
    
    Args:
        raw_question: The user's question string.
        expected_doc_ids: Optional list of document IDs to restrict search to.
    
    Returns:
        AnalyzedQuestion object with parsed metadata.
    
    Raises:
        ValueError: If raw_question is empty or too short.
    """
    pass
```

### 7.2 Output
Returns an `AnalyzedQuestion` object conforming to the JSON schema in Section 2.1.

---

## 8. Determinism Guarantee

Question analysis must be **fully deterministic**:
- Same `raw_question` input → same `AnalyzedQuestion` output (across runs, across machines).
- No randomization in keyword extraction, answer type classification, or tag filtering.
- Timestamp and latency may differ, but semantic content must be identical.

---

## 9. Acceptance Criteria (for Backend Lane Task R-1)

- [ ] Question analyzer instantiates and loads stop word list.
- [ ] Keyword extraction produces 3-5 primary keywords per question.
- [ ] Answer type classification covers all 6 defined types with test cases.
- [ ] Tag filtering correctly matches keywords to document tags.
- [ ] Confidence score reflects parsing quality (high for clear questions, lower for ambiguous).
- [ ] Analysis latency < 100ms for typical question.
- [ ] Determinism verified: same question → same output (3 runs, 3 different machines).
- [ ] Unit tests cover: standard questions, ambiguous questions, questions with product names, questions with excluded keywords.

---

## 10. Notes for Consumers

- **Tree Search (Task T-1)**: Use `tag_filters` to pre-filter documents before BFS traversal; use `keywords.primary` to score node relevance.
- **Orchestrator (Task R-3)**: Include `answer_type` in the prompt to the LLM to guide answer structure (e.g., "Generate a step-by-step procedure..." for `procedure` type).
- **Logging**: Log `question_id`, `confidence`, and `answer_type` to trace output (include in correlation ID).

---

## 11. Future Extensions (Not Blocking POC)

- Multi-turn dialogue: extend AnalyzedQuestion to include conversation history.
- Intent ranking: if multiple answer types are plausible, return ranked list.
- Semantic embeddings: optionally include low-rank embedding of normalized_question for future soft filtering.
