# Implementation Plan — Vectorless RAG POC (Multi-PDF Technical QA)

> Derived from output/DESIGN.md (Checkpoint C approved), output/TechnicalGaps.md (gaps 1-4 assumed closed, gap 5 open), and output/PROBLEMSTATEMENT.md.
> 
> Ready for sequential coding or parallel build orchestration across the lanes outlined below.

---

## 1. Scope

### In Scope for This POC Iteration
- Offline pipeline: raw PDF processing, metadata extraction, tree construction, persistence.
- Online pipeline: question analysis, tree-based retrieval, evidence assembly, answer generation.
- Single local runtime (Python CLI / REST API endpoint).
- Deterministic file-backed persistence (JSONL + JSON structure files).
- Structured tracing and observability via local logs.
- Configurable thresholds for traversal, candidate selection, and answer confidence.
- Test-first implementation across all modules.
- Evaluation harness for the 20-question baseline set.
- Documentation: system-level docs (architecture, local setup, testing, evaluation) and module-level docs (one per module).

### Explicitly Excluded
- Azure deployment (covered in DESIGN mapping for future iteration).
- Vector embeddings or vector database.
- Fine-tuning or model training.
- Multi-tenant infrastructure.
- OCR or scanned document handling (fallback to page-level nodes; detailed OCR out of scope).
- Production hardening (error recovery, rate limiting, advanced auth).
- Data retention / sanitization policy enforcement (Gap 5 intentionally open).

### Assumptions Encoding Closed Gaps
- **Gap 1 (Evaluation baseline)**: 20 representative questions finalized offline; structured as JSON with expected document_id and section anchors.
- **Gap 2 (Tree extraction rules)**: Heading regex + font/size heuristics for PDFs; fallback to page-level nodes if structure weak.
- **Gap 3 (Runtime mode)**: Local-only approved for this iteration; Azure mapping in DESIGN for future.
- **Gap 4 (Acceptance thresholds)**: Configurable defaults: retrieval_grounding >= 0.70, evidence_trace_coverage = 1.00, p95_latency <= 12s.

---

## 2. Assumptions & Open Questions

### Explicit Assumptions (Grounding This Plan)

1. **PDF parsing foundation**
   - PyPDF2, pdfminer, or similar library is available and adequate for extracting text + structural signals (headings, fonts, page numbers).
   - PDFs in the Hitachi corpus contain sufficient heading hierarchy and section markers for tree extraction.
   - If a PDF is unstructured (scans, minimal headings), fallback is page-level nodes without higher structure.

2. **LLM availability**
   - OpenAI API or compatible LLM endpoint (e.g., local Ollama, Azure OpenAI) is accessible during tree search and answer generation.
   - LLM calls are synchronous for this POC; async/batching deferred.
   - LLM inference cost is acceptable for a POC (no rate-limiting or token budgeting).

3. **Data availability**
   - Raw Hitachi PDF corpus is accessible at a known local path (e.g., `./data/raw_pdfs/`).
   - Synthetic starter dataset (documents.jsonl, qa_pairs.jsonl) exists in `.github/SampleData/vectorless-rag-poc/`.
   - Evaluation questions (20-question baseline) will be provided as `data/evaluation_questions.json` before testing begins.

4. **Persistence model**
   - File-backed JSONL for scalability testing; no database required for POC.
   - Tree structure persisted as JSON (one tree per document for simplicity).
   - Node metadata indexed in a CSV/TSV summary for quick lookup during traversal.

5. **Determinism and reproducibility**
   - All non-LLM operations are deterministic (parsing, tree construction, node scoring heuristics).
   - LLM-based operations (node reasoning, answer generation) use fixed temperature/seed for reproducibility during test runs.
   - No randomization in reranking or traversal except tie-breaking by stable node_id ordering.

6. **Question analysis scope**
   - Question intent extraction is lightweight: keyword extraction + simple NLP (no heavy intent classification).
   - Tag filters are optional and derived from question keywords matching document tags.
   - No dialogue history or multi-turn conversation in this iteration.

7. **Evaluation harness**
   - Manual or simple heuristic scoring of answer relevance (not ML-based).
   - Grounding verification is manual inspection of evidence nodes against expected document/section.
   - Comparison against "chunk-and-embed" RAG is qualitative (documented observations, not numeric benchmark).

### Open Questions & Provisional Defaults

1. **Q: What is the exact PDF parsing strategy for weakly structured PDFs?**
   - **Provisional default**: Use heading regex for structure; if < 5 heading markers detected, fall back to page-level nodes with page number + section position as metadata.
   - **Fallback rule**: Any node with < 50 words is merged with sibling; maintain min depth of 2 levels.

2. **Q: Should tree traversal use BFS or DFS for candidate search?**
   - **Provisional default**: BFS with depth limit (max 3 levels from root) for breadth, then rerank candidates by relevance score.
   - **Rationale**: BFS explores broader context early, avoiding premature depth-first commitment.

3. **Q: How are conflicting relevance signals resolved (heading match vs. tag match vs. content semantic fit)?**
   - **Provisional default**: Scoring is weighted: heading_match (0.4) + tag_match (0.3) + lm_judgment (0.3).
   - **Configurable**: Weights externalized in config/thresholds.yaml.

4. **Q: Should evidence assembly cap node context length, and if so, how?**
   - **Provisional default**: Max 2000 chars per answer evidence; if excess, truncate from tail and mark as "[...]".
   - **Configurable**: Externalized in config.

5. **Q: Will the system support filtering answers by category/document at query time?**
   - **Provisional default**: Yes; optional `filter_documents` parameter in question payload.
   - **Implementation**: Pre-filter tree search to specified document_ids if filter provided.

6. **Q: What are acceptable node formatting rules for text extraction from PDFs?**
   - **Provisional default**: Normalize whitespace, preserve heading structure, remove headers/footers if detected, preserve inline codes/lists.
   - **Failure tolerance**: If extraction corrupts > 20% of content, flag for manual inspection; do not auto-correct.

### Known Open Items (Not Blocking POC)

- **Gap 5 (Data retention policy)**: Intentionally open per stakeholder. POC will log all traces without retention enforcement; prod hardening deferred.
- **Scanned PDF OCR**: Deferred unless failure rate on Hitachi corpus exceeds 20% unreadable pages.
- **Multi-language support**: English only for POC; i18n deferred.
- **Real-time indexing**: Batch processing only; live document ingestion deferred.

---

## 3. Milestones

Milestones are ordered, independently shippable, and verifiable. Each milestone bundles tasks that can be integrated and tested together.

### Milestone 1: Foundation & Configuration (Days 1-2)
- **Goal**: Project structure, config framework, logging, and core data models ready.
- **Acceptance**: Config loads without error; logging writes to file with correlation IDs; sample data models instantiate correctly.
- **Owning lanes**: Shared (config + logging infrastructure).

### Milestone 2: Data Processing & Tree Building (Days 3-5)
- **Goal**: Raw PDFs parsed, metadata extracted, document tree constructed and persisted.
- **Acceptance**: Sample PDF produces a tree with >= 3 levels; metadata tags are assigned per document; tree JSON validates against schema.
- **Owning lanes**: Data lane (PDF parsing, metadata extraction, tree construction).

### Milestone 3: Tree Search Engine & Retrieval (Days 6-7)
- **Goal**: Question analyzer, tree traversal, candidate scoring, and evidence assembly operational.
- **Acceptance**: Sample question retrieves >= 2 nodes from tree; latency measured; trace includes node IDs and scores.
- **Owning lanes**: Backend lane (question analysis, tree traversal, evidence assembly).

### Milestone 4: Answer Generation & Tracing (Days 8-9)
- **Goal**: LLM-based answer generation grounded in selected nodes; full pipeline trace recorded.
- **Acceptance**: Answer generated for sample question; evidence_node_ids match retrieved nodes; trace written to trace log.
- **Owning lanes**: AI lane (answer generation, constraint enforcement, trace formatting).

### Milestone 5: Evaluation & Comparison (Days 10-11)
- **Goal**: Evaluation harness operational; 20-question baseline run; qualitative comparison vs. chunk-and-embed RAG documented.
- **Acceptance**: Baseline run completes; grounding >= 0.70 or reason documented; comparison memo written.
- **Owning lanes**: Data lane + Evaluation (test data, harness, scoring, reporting).

### Milestone 6: System Hardening & Documentation (Days 12-13)
- **Goal**: Error handling, config externalization, observability dashboards sketched, system-level and module-level docs complete.
- **Acceptance**: Config thresholds can be changed without code changes; logs are parseable; docs cover local setup and deployment; README updated.
- **Owning lanes**: Shared + Backend (error handling, config, observability).

---

## 4. Task Breakdown

Each task is identified by `id`, assigned to a **lane**, lists dependencies, names the test(s) that prove completion, and defines acceptance criteria.

### **Data/Parsing Domain**

#### Task D-1: Core Data Models & Config Framework
- **Lane**: Shared
- **Dependencies**: None
- **Target files**: 
  - `src/models/__init__.py`
  - `src/models/document.py`
  - `src/models/tree_node.py`
  - `src/models/evaluation.py`
  - `src/config.py`
  - `config/thresholds.yaml`
- **Test(s)**: 
  - `tests/unit/test_models.py` — data model instantiation, serialization to/from JSON.
  - `tests/unit/test_config.py` — config loading, env var override, validation.
- **Acceptance criteria**:
  - All models instantiate with valid/invalid inputs correctly; JSON round-trip preserves data.
  - Config loads from YAML; default values present; env vars override YAML.
  - Invalid config raises ValueError with clear message.

#### Task D-2: Logging & Tracing Infrastructure
- **Lane**: Shared
- **Dependencies**: D-1
- **Target files**:
  - `src/observability.py`
  - `src/trace_logger.py`
- **Test(s)**:
  - `tests/unit/test_observability.py` — logger initialization, correlation ID injection, log format.
- **Acceptance criteria**:
  - Logs write to file with timestamp, level, correlation ID, module name.
  - No secrets/PII in logs (verified by grep).
  - Correlation ID is consistent across a single question lifecycle.

#### Task D-3: PDF Text Extraction & Heading Detection
- **Lane**: Data
- **Dependencies**: D-1, D-2
- **Target files**:
  - `src/data_processor.py`
  - `src/pdf_parser.py`
- **Test(s)**:
  - `tests/unit/test_pdf_parser.py` — extract text from sample PDF; detect heading levels.
  - `tests/integration/test_data_processor.py` — end-to-end parse + metadata extraction on sample PDF.
- **Acceptance criteria**:
  - Sample PDF text extracted; whitespace normalized.
  - Heading levels detected; hierarchy preserved.
  - Metadata (title, source_path, category, tags) assigned per document.
  - Parser logs parsing steps (pages read, headings found, errors).

#### Task D-4: Document Metadata & Tag Extraction
- **Lane**: Data
- **Dependencies**: D-3
- **Target files**:
  - `src/metadata_extractor.py`
- **Test(s)**:
  - `tests/unit/test_metadata_extractor.py` — extract title, category, language, doc_type from raw PDF path and content.
- **Acceptance criteria**:
  - Tags are deterministic per document (no randomization).
  - Tags derived from folder structure (e.g., "FAQ", "Manual", "Product") and content keywords.
  - Tags are stored in document metadata record.

#### Task D-5: Hierarchical Tree Construction
- **Lane**: Data
- **Dependencies**: D-3, D-4
- **Target files**:
  - `src/tree_builder.py`
- **Test(s)**:
  - `tests/unit/test_tree_builder.py` — build tree from parsed PDF; validate parent-child links; check node summary generation.
  - `tests/integration/test_tree_builder_full.py` — build tree from real Hitachi PDF; verify >= 3 levels.
- **Acceptance criteria**:
  - Tree structure has root node (document) and child nodes (sections/subsections).
  - Parent-child links are consistent (no cycles, no orphaned nodes).
  - Each node has node_id (unique), heading, content_ref (page + offset), level, summary.
  - Summary is deterministically generated (first N words of content).
  - Tree JSON validates against schema.

#### Task D-6: Persistence Layer (JSONL + Indexes)
- **Lane**: Data
- **Dependencies**: D-5
- **Target files**:
  - `src/persistence.py`
  - `src/index_builder.py`
- **Test(s)**:
  - `tests/unit/test_persistence.py` — write/read tree and node records; index lookup by document_id.
  - `tests/integration/test_persistence_full.py` — round-trip a full tree; verify index consistency.
- **Acceptance criteria**:
  - Trees and nodes persisted to JSONL without corruption.
  - Index (CSV) built from JSONL; lookup by node_id is O(log n) with index scan.
  - Load time for 18-document corpus is < 5s locally.

---

### **Tree Building Domain** (Largely covered by D-5-6)

#### Task T-1: Tree Search Algorithm (BFS + Reranking)
- **Lane**: Backend
- **Dependencies**: D-6
- **Target files**:
  - `src/tree_search.py`
  - `src/candidate_scorer.py`
- **Test(s)**:
  - `tests/unit/test_tree_search.py` — BFS traversal, candidate collection, depth limit enforcement.
  - `tests/unit/test_candidate_scorer.py` — scoring with heading + tag + LM judgment weights.
  - `tests/integration/test_tree_search_full.py` — search for sample question; return top N candidates with scores.
- **Acceptance criteria**:
  - BFS explores tree to max depth (default 3) without revisiting nodes.
  - Candidates are scored; scores sum correctly; reranked by score descending.
  - Tie-breaking by node_id is stable.
  - Latency < 500ms for a single question on local tree.

#### Task T-2: Document Filter Support
- **Lane**: Backend
- **Dependencies**: T-1
- **Target files**:
  - `src/tree_search.py` (extend)
- **Test(s)**:
  - `tests/unit/test_tree_search.py` (add filter tests) — search with optional document_ids filter.
- **Acceptance criteria**:
  - If filter_documents provided, search is scoped to those document_ids only.
  - If no filter, search spans all documents.

---

### **Retrieval/Orchestration Domain**

#### Task R-1: Question Analyzer
- **Lane**: Backend
- **Dependencies**: D-1, D-2
- **Target files**:
  - `src/question_analyzer.py`
- **Test(s)**:
  - `tests/unit/test_question_analyzer.py` — extract keywords, detect answer type, infer tag filters.
- **Acceptance criteria**:
  - Keywords extracted from question (top 5 terms by TF-IDF or simple frequency).
  - Answer type inferred (e.g., "list", "definition", "procedure", "comparison").
  - Tag filters inferred from keywords matching known document tags.
  - Deterministic per input (no randomization).

#### Task R-2: Evidence Assembler
- **Lane**: Backend
- **Dependencies**: T-1
- **Target files**:
  - `src/evidence_assembler.py`
- **Test(s)**:
  - `tests/unit/test_evidence_assembler.py` — given node_ids, compose evidence bundle with context.
- **Acceptance criteria**:
  - Evidence bundle includes node text, heading, document_id, node_id.
  - Total evidence size capped at configurable limit (default 2000 chars).
  - Excess evidence truncated gracefully with "[...]" marker.
  - Evidence includes node hierarchy breadcrumbs (e.g., "Manual > Chapter 2 > Section 2.3").

#### Task R-3: Orchestrator (Online Pipeline)
- **Lane**: Backend
- **Dependencies**: R-1, R-2, T-1, T-2
- **Target files**:
  - `src/orchestrator.py`
- **Test(s)**:
  - `tests/integration/test_orchestrator.py` — end-to-end: question → analyze → search → assemble → response.
- **Acceptance criteria**:
  - Orchestrator handles question input.
  - Routes through question analyzer → tree search → evidence assembler.
  - Returns structured response with answer_text, evidence_node_ids, latency_ms.
  - Latency measured and logged.
  - All steps logged with correlation ID.

---

### **AI/Answer Generation Domain**

#### Task A-1: Answer Generator (LLM-based)
- **Lane**: AI
- **Dependencies**: D-1, D-2, R-2
- **Target files**:
  - `src/answer_generator.py`
- **Test(s)**:
  - `tests/unit/test_answer_generator.py` — given evidence + question, generate answer; check that LLM is invoked.
  - `tests/integration/test_answer_generator_with_llm.py` — end-to-end with live LLM call (mock or real).
- **Acceptance criteria**:
  - LLM receives question + evidence as prompt.
  - Answer is generated; temperature/seed set for reproducibility.
  - Answer includes traceability (evidence_node_ids included in output).
  - Latency for LLM call is logged separately.

#### Task A-2: Evidence Constraint Enforcement
- **Lane**: AI
- **Dependencies**: A-1
- **Target files**:
  - `src/answer_generator.py` (extend)
- **Test(s)**:
  - `tests/unit/test_answer_generator.py` (add constraint tests) — verify answer does not introduce unsupported claims.
- **Acceptance criteria**:
  - Answer template enforces grounding in evidence (e.g., "Based on the documentation: ...").
  - If LLM tries to answer outside evidence scope, response is marked as low-confidence or rejected.
  - Constraint violations are logged.

#### Task A-3: Confidence Scoring & Fallback
- **Lane**: AI
- **Dependencies**: A-2
- **Target files**:
  - `src/answer_generator.py` (extend)
- **Test(s)**:
  - `tests/unit/test_answer_generator.py` (add confidence tests).
- **Acceptance criteria**:
  - Confidence score derived from retrieval quality (coverage %) and answer coherence.
  - If confidence < threshold, response includes caveat (e.g., "Limited evidence: ...").
  - Fallback message is configurable.

---

### **Evaluation Domain**

#### Task E-1: Evaluation Harness & Scoring
- **Lane**: Data
- **Dependencies**: R-3, A-3, D-1
- **Target files**:
  - `src/evaluator.py`
  - `src/metrics.py`
  - `data/evaluation_questions.json` (input)
- **Test(s)**:
  - `tests/unit/test_metrics.py` — grounding check, coverage check, latency aggregation.
  - `tests/integration/test_evaluation_full.py` — run evaluator on sample Q&A set.
- **Acceptance criteria**:
  - Evaluator reads evaluation_questions.json (20 questions with expected doc/section anchors).
  - For each question: runs full pipeline; collects answer, evidence nodes, latency.
  - Scores grounding: does expected document appear in retrieved nodes? (0/1 per question).
  - Scores coverage: are evidence_node_ids non-empty for all answers? (0/1 per question).
  - Aggregates latency percentiles (p50, p95, p99).
  - Outputs JSON report with per-question scores and aggregates.

#### Task E-2: Baseline Evaluation Run
- **Lane**: Data
- **Dependencies**: E-1
- **Target files**:
  - `scripts/run_evaluation.py`
  - `data/evaluation_questions.json`
  - `output/evaluation_report.json`
- **Test(s)**:
  - Manual execution of evaluation script; inspection of report.
- **Acceptance criteria**:
  - Evaluation script runs without errors on 20-question set.
  - Report shows grounding >= 0.70 OR reason documented in memo.
  - Report shows evidence_coverage = 1.00 (all answers have evidence).
  - Report shows p95_latency <= 12s.
  - Evaluation memo captures findings: retrieval quality, answer quality, latency profile.

#### Task E-3: Comparison vs. Chunk-and-Embed RAG
- **Lane**: Data
- **Dependencies**: E-2
- **Target files**:
  - `docs/comparison-memo.md`
- **Test(s)**:
  - Manual evaluation and documentation.
- **Acceptance criteria**:
  - Qualitative comparison memo written (not < 500 words).
  - Covers: retrieval approach differences, answer quality differences, latency differences, maintainability/explainability advantages.
  - Grounded in baseline run results and sample answers.

---

### **Observability & Hardening Domain**

#### Task O-1: Structured Logging & Metrics
- **Lane**: Backend
- **Dependencies**: D-2, T-1, R-3
- **Target files**:
  - `src/observability.py` (extend)
  - `src/metrics_collector.py`
- **Test(s)**:
  - `tests/unit/test_metrics_collector.py` — metric emit and aggregation.
- **Acceptance criteria**:
  - Every pipeline stage logs entry/exit with latency.
  - Metrics emitted: retrieval_latency_ms, answer_latency_ms, evidence_node_count, retrieved_doc_ids.
  - Logs include question context (first 100 chars, question_id).
  - No secrets/PII in logs.

#### Task O-2: Config Externalization & Validation
- **Lane**: Backend
- **Dependencies**: D-1
- **Target files**:
  - `config/thresholds.yaml`
  - `src/config.py` (extend)
  - `src/schema.json` (config schema)
- **Test(s)**:
  - `tests/unit/test_config.py` (extend) — load config, override values, validate schema.
- **Acceptance criteria**:
  - All thresholds (retrieval_grounding, evidence_coverage, latency_target, tree_depth, max_nodes, etc.) are in YAML.
  - Config can be modified without code changes.
  - Invalid values rejected with clear error messages.
  - Defaults match design assumptions (Gap 4).

#### Task O-3: Error Handling & Fallbacks
- **Lane**: Backend
- **Dependencies**: All core modules (T-1, R-3, A-3)
- **Target files**:
  - `src/error_handling.py`
  - Module-level error handlers (catch, log, return structured error).
- **Test(s)**:
  - `tests/unit/test_error_handling.py` — simulate parser failure, LLM timeout, missing nodes.
  - `tests/integration/test_error_handling_full.py` — end-to-end with injected failures.
- **Acceptance criteria**:
  - Parser failure on PDF: logs error, falls back to page-level nodes.
  - LLM timeout: logs, returns partial answer with low confidence or fallback message.
  - Missing nodes in retrieval: logs warning, continues with fewer candidates.
  - All errors return structured response (not crash).

---

### **Documentation Domain**

#### Task Doc-1: System-Level Documentation
- **Lane**: Shared
- **Dependencies**: All tasks (to capture final architecture).
- **Target files**:
  - `docs/architecture.md` (update with final module design).
  - `docs/local-setup.md` (update with setup steps, seed data).
  - `docs/testing.md` (update with test strategy and commands).
  - `docs/evaluation.md` (update with evaluation harness and baseline results).
  - `docs/observability.md` (update with logging, metrics, dashboard).
- **Test(s)**:
  - Manual review: can a new engineer follow setup steps and run tests?
- **Acceptance criteria**:
  - Each doc covers the required sections (see section headers below).
  - Setup steps are runnable (command-by-command).
  - Test commands are correct (unit, integration, e2e).
  - Evaluation steps are clear.
  - Observability coverage is documented (what metrics/logs matter).

#### Task Doc-2: Module-Level Documentation
- **Lane**: Shared
- **Dependencies**: All tasks.
- **Target files**:
  - `src/data_processor/documentation.md`
  - `src/tree_builder/documentation.md`
  - `src/tree_search/documentation.md`
  - `src/orchestrator/documentation.md`
  - `src/answer_generator/documentation.md`
  - `src/evaluator/documentation.md`
- **Test(s)**:
  - Manual review: does each doc follow the required 14-section structure?
- **Acceptance criteria**:
  - Each module doc has exact sections: Summary, Design, Pre-requisites, End-to-End Flow, External Services & Config, Local Setup, Cloud Setup, Publish/Refresh, Code Structure, Operating Modes, Debugging Tips, Incremental Refresh (if applicable), When to Touch Which File, FAQs.
  - Sections are concrete (not placeholder text).
  - Design and code structure match reality.

---

## 5. Test Strategy

### Unit Tests
- **Scope**: Individual functions, data models, utilities.
- **Framework**: pytest + unittest.mock.
- **Execution**: `pytest tests/unit/` locally before commit.
- **Coverage target**: >= 80% for core modules (models, parser, tree builder, search, answer generator).

### Integration Tests
- **Scope**: Multi-module workflows (e.g., parse PDF → build tree → persist, or question → search → evidence → answer).
- **Framework**: pytest with fixtures for test data.
- **Execution**: `pytest tests/integration/` locally or in CI.
- **Coverage target**: >= 1 per milestone / per major workflow.
- **Test data**: Synthetic sample PDF (from PROBLEMSTATEMENT) + 5-question mini evaluation set.

### End-to-End Tests
- **Scope**: Full pipeline from raw PDF through answer generation.
- **Execution**: `pytest tests/e2e/` or `scripts/run_e2e.py` locally.
- **Test data**: 20-question baseline evaluation set (run manually or as batch).
- **Success criteria**: 
  - All 20 questions produce answers with non-empty evidence_node_ids.
  - Latency percentiles meet design targets.
  - No crashes or unhandled exceptions.

### Evaluation Tests
- **Scope**: Grounding, coverage, latency metrics on baseline question set.
- **Execution**: `scripts/run_evaluation.py` locally; output to `output/evaluation_report.json`.
- **Manual review**: Spot-check 5 answers for relevance and grounding.
- **Success criteria**: Grounding >= 0.70 OR blockers documented; coverage = 1.00; p95 latency <= 12s.

### Local Validation Checklist (Before Handoff)
```
✓ Unit tests pass: pytest tests/unit/ -v
✓ Integration tests pass: pytest tests/integration/ -v
✓ E2E test runs: scripts/run_e2e.py (no crashes)
✓ Evaluation completes: scripts/run_evaluation.py
✓ Config loads: python -c "from src.config import load_config; load_config()"
✓ No secrets in logs: grep -r "SECRET|KEY|TOKEN" logs/ (should be empty or false positives only)
✓ Docs build and are readable: all .md files validate as markdown
```

### Test Execution Order (Dependency Chain)
1. **Day 2 (Milestone 1)**: Run D-1, D-2 unit tests.
2. **Day 5 (Milestone 2)**: Run D-3 through D-6 unit + integration tests.
3. **Day 7 (Milestone 3)**: Run T-1, T-2, R-1 through R-3 integration tests.
4. **Day 9 (Milestone 4)**: Run A-1 through A-3 integration tests.
5. **Day 11 (Milestone 5)**: Run evaluation script (E-1, E-2); manual review for E-3.
6. **Day 13 (Milestone 6)**: Run full E2E + documentation review.

---

## 6. File-Level Change Map

This table maps each file to its owning lane, operation (create/modify), and purpose.

| File Path | Op | Lane | Purpose |
| --- | --- | --- | --- |
| `src/__init__.py` | create | Shared | Package marker. |
| `src/models/__init__.py` | create | Shared | Models package. |
| `src/models/document.py` | create | Shared | Document, TreeNode, RetrievalTrace, AnswerRecord dataclasses. |
| `src/models/evaluation.py` | create | Shared | EvaluationQuestion, EvaluationScore dataclasses. |
| `src/config.py` | create | Shared | Configuration loader, defaults, schema validation. |
| `src/observability.py` | create | Shared | Logging setup, correlation ID injection, metrics base. |
| `src/trace_logger.py` | create | Shared | Structured trace logging (question lifecycle events). |
| `src/pdf_parser.py` | create | Data | PDF text extraction, heading detection, page normalization. |
| `src/data_processor.py` | create | Data | Orchestrates raw PDF reading, parsing, metadata extraction. |
| `src/metadata_extractor.py` | create | Data | Derives document title, category, tags from path and content. |
| `src/tree_builder.py` | create | Data | Builds hierarchical tree from parsed content, generates node summaries. |
| `src/persistence.py` | create | Data | Persists trees/nodes to JSONL, loads from disk. |
| `src/index_builder.py` | create | Data | Builds CSV index for node lookup by document_id. |
| `src/tree_search.py` | create | Backend | BFS traversal, candidate collection, filtering by document. |
| `src/candidate_scorer.py` | create | Backend | Scores candidates by heading + tag + LM judgment weights. |
| `src/question_analyzer.py` | create | Backend | Extracts keywords, infers answer type, derives tag filters from question. |
| `src/evidence_assembler.py` | create | Backend | Composes evidence bundles from selected node IDs with context. |
| `src/orchestrator.py` | create | Backend | Online pipeline: question → analyze → search → assemble → answer. |
| `src/error_handling.py` | create | Backend | Error types, handling strategies, fallback messages. |
| `src/answer_generator.py` | create | AI | LLM-based answer generation, constraint enforcement, confidence scoring. |
| `src/metrics_collector.py` | create | Backend | Metric emission and aggregation (latency, count, coverage). |
| `src/evaluator.py` | create | Data | Runs full pipeline on evaluation questions; computes grounding, coverage. |
| `src/metrics.py` | create | Data | Metrics functions (grounding check, coverage check). |
| `tests/__init__.py` | create | Shared | Test package marker. |
| `tests/unit/test_models.py` | create | Shared | Unit tests for models (instantiation, serialization). |
| `tests/unit/test_config.py` | create | Shared | Unit tests for config loading and validation. |
| `tests/unit/test_observability.py` | create | Shared | Unit tests for logging and correlation IDs. |
| `tests/unit/test_pdf_parser.py` | create | Data | Unit tests for PDF text extraction and heading detection. |
| `tests/unit/test_metadata_extractor.py` | create | Data | Unit tests for metadata extraction. |
| `tests/unit/test_tree_builder.py` | create | Data | Unit tests for tree construction and validation. |
| `tests/unit/test_persistence.py` | create | Data | Unit tests for JSONL persistence and index. |
| `tests/unit/test_tree_search.py` | create | Backend | Unit tests for BFS, scoring, filtering. |
| `tests/unit/test_candidate_scorer.py` | create | Backend | Unit tests for candidate scoring weights. |
| `tests/unit/test_question_analyzer.py` | create | Backend | Unit tests for keyword extraction and intent inference. |
| `tests/unit/test_evidence_assembler.py` | create | Backend | Unit tests for evidence bundle composition. |
| `tests/unit/test_answer_generator.py` | create | AI | Unit tests for LLM answer generation and constraint enforcement. |
| `tests/unit/test_metrics.py` | create | Data | Unit tests for metric computation. |
| `tests/unit/test_error_handling.py` | create | Backend | Unit tests for error handling fallbacks. |
| `tests/integration/test_data_processor.py` | create | Data | Integration: parse PDF → extract metadata. |
| `tests/integration/test_tree_builder_full.py` | create | Data | Integration: full tree construction end-to-end. |
| `tests/integration/test_persistence_full.py` | create | Data | Integration: persist and reload tree; verify index. |
| `tests/integration/test_tree_search_full.py` | create | Backend | Integration: question → search → candidates. |
| `tests/integration/test_orchestrator.py` | create | Backend | Integration: full online pipeline (question → answer). |
| `tests/integration/test_answer_generator_with_llm.py` | create | AI | Integration: LLM-based answer generation. |
| `tests/integration/test_evaluation_full.py` | create | Data | Integration: evaluator on mini question set. |
| `tests/integration/test_error_handling_full.py` | create | Backend | Integration: error handling with injected failures. |
| `tests/e2e/test_e2e_pipeline.py` | create | Shared | E2E: full pipeline from raw PDF to evaluated answers. |
| `config/__init__.py` | create | Shared | Config package marker. |
| `config/thresholds.yaml` | create | Shared | All configurable thresholds (tree depth, max nodes, grounding target, etc.). |
| `config/schema.json` | create | Shared | JSON schema for config validation. |
| `data/__init__.py` | create | Shared | Data package marker. |
| `data/evaluation_questions.json` | create | Data | 20-question baseline evaluation set with expected doc/section anchors. |
| `data/sample_pdfs/` | (reference) | Data | Hitachi corpus + synthetic sample PDF. |
| `scripts/run_evaluation.py` | create | Data | Executable: run evaluator on question set; output report. |
| `scripts/run_e2e.py` | create | Shared | Executable: full E2E test from raw PDF to answers. |
| `docs/architecture.md` | modify | Shared | Update with final module design and data flow. |
| `docs/local-setup.md` | modify | Shared | Update with setup steps, dependencies, seed data, validation. |
| `docs/testing.md` | modify | Shared | Update with test commands, expected outputs, coverage. |
| `docs/evaluation.md` | modify | Shared | Update with evaluation harness, baseline results, comparison memo. |
| `docs/observability.md` | modify | Shared | Update with logging layout, metrics, alerts, troubleshooting. |
| `docs/deployment.md` | modify | Shared | Update with note that POC is local-only; Azure mapping for future iteration. |
| `src/data_processor/documentation.md` | create | Data | Module docs: Summary, Design, Pre-requisites, End-to-End Flow, etc. |
| `src/tree_builder/documentation.md` | create | Data | Module docs. |
| `src/tree_search/documentation.md` | create | Backend | Module docs. |
| `src/orchestrator/documentation.md` | create | Backend | Module docs. |
| `src/answer_generator/documentation.md` | create | AI | Module docs. |
| `src/evaluator/documentation.md` | create | Data | Module docs. |
| `README.md` | modify | Shared | Update with POC overview, quick start, link to docs. |
| `requirements.txt` | modify | Shared | Add dependencies: PyPDF2 (or pdfminer), pydantic, pytest, openai (or local LLM). |
| `output/evaluation_report.json` | create | Data | Baseline evaluation results (auto-generated by E-2). |
| `.github/SampleData/vectorless-rag-poc/documents.jsonl` | (reference) | Data | Existing synthetic dataset (referenced in PROBLEMSTATEMENT). |
| `.github/SampleData/vectorless-rag-poc/qa_pairs.jsonl` | (reference) | Data | Existing synthetic QA pairs. |

---

## 7. Workstream Parallelization

The plan is designed for parallel execution across **four specialist lanes**: Data, Backend, AI, and Shared.

### Lane Dependencies & Sequencing

```
Shared (Data Models, Config, Logging)
├─ Day 1-2: D-1, D-2 (foundational)
│
├─ Data Lane (PDF Parsing, Tree Building, Evaluation)
│  ├─ Day 3-5: D-3 (PDF parsing) → D-4 (metadata) → D-5 (tree build) → D-6 (persist)
│  ├─ Parallel: E-1 (evaluation harness) can start after D-6
│  └─ Day 10-11: E-2 (baseline run), E-3 (comparison memo)
│
├─ Backend Lane (Search, Orchestration, Error Handling, Observability)
│  ├─ Day 6-7: T-1, T-2 (tree search)
│  ├─ Day 6-7: R-1 (question analysis) → R-2 (evidence assembly) → R-3 (orchestrator)
│  ├─ Parallel: O-1, O-2, O-3 (observability, config, error handling) can run after R-3
│  └─ Day 12-13: Final hardening
│
├─ AI Lane (Answer Generation)
│  ├─ Day 8-9: A-1 (LLM answer gen) → A-2 (constraints) → A-3 (confidence)
│  ├─ Depends on: Evidence Assembler (R-2) ready
│
└─ Shared (Documentation)
   └─ Day 12-13: Doc-1, Doc-2 (all system and module docs)
      (Depends on: All tasks complete)
```

### Parallel Execution Model

**Parallel blocks (can run simultaneously)**:

1. **Block 1 (Days 1-2)**: Shared foundation
   - Task D-1, D-2 (Data models, config, logging)
   - No parallelization; these must complete first.

2. **Block 2 (Days 3-7)**: Data + Backend work in parallel
   - **Data stream**: D-3 → D-4 → D-5 → D-6 (sequential within lane)
   - **Backend stream**: T-1 (depends on D-6) + R-1 (can start after D-2) in parallel
   - **Interface contract 1**: Data produces `TreeNode` records in JSONL; Backend reads and searches.

3. **Block 3 (Days 6-9)**: Backend + AI work in parallel
   - **Backend stream**: R-2, R-3 (continue from Block 2)
   - **AI stream**: A-1, A-2, A-3 (depends on Evidence Assembler from Backend ready)
   - **Interface contract 2**: Backend produces `evidence_bundle`; AI consumes and generates answer.

4. **Block 4 (Days 10-11)**: Evaluation (Data)
   - Data runs E-1, E-2, E-3 (depends on Orchestrator ready from Backend + Answer Generator ready from AI).
   - **Interface contract 3**: Full pipeline (`orchestrator` + `answer_generator`) is the input to evaluator.

5. **Block 5 (Days 12-13)**: Hardening + Documentation (Shared + Backend)
   - **Backend**: O-1, O-2, O-3 (observability, config, error handling)
   - **Shared**: Doc-1, Doc-2 (all documentation)
   - Can run in parallel.

### Interface Contracts (Cross-Lane Coordination)

#### Contract 1: Tree Store → Tree Search
- **Producer**: Data lane (D-6: Persistence Layer)
- **Consumer**: Backend lane (T-1: Tree Search)
- **Schema**: 
  ```json
  {
    "document_id": "string",
    "trees": [
      {
        "node_id": "string",
        "parent_node_id": "string|null",
        "heading": "string",
        "content_ref": {"page": int, "offset": int},
        "level": int,
        "summary": "string"
      }
    ],
    "index_path": "path/to/index.csv"
  }
  ```
- **Dependency**: Tree Search can begin only after Persistence layer writes valid trees.

#### Contract 2: Question Analyzer Output → Tree Search Input
- **Producer**: Backend lane (R-1: Question Analyzer)
- **Consumer**: Backend lane (T-1: Tree Search)
- **Schema**:
  ```json
  {
    "question": "string",
    "keywords": ["string"],
    "answer_type": "string",
    "tag_filters": ["string"],
    "document_filters": ["string"]
  }
  ```
- **Dependency**: Question analyzer can start immediately after foundational tasks.

#### Contract 3: Evidence Assembler Output → Answer Generator Input
- **Producer**: Backend lane (R-2: Evidence Assembler)
- **Consumer**: AI lane (A-1: Answer Generator)
- **Schema**:
  ```json
  {
    "question": "string",
    "evidence_bundle": {
      "nodes": [
        {
          "node_id": "string",
          "document_id": "string",
          "heading": "string",
          "content": "string",
          "breadcrumb": "string"
        }
      ],
      "total_chars": int,
      "truncated": boolean
    }
  }
  ```
- **Dependency**: Answer Generator can start once Evidence Assembler interface is defined.

#### Contract 4: Orchestrator → Evaluator
- **Producer**: Backend lane (R-3: Orchestrator) + AI lane (A-3: Answer Generator)
- **Consumer**: Data lane (E-1: Evaluation Harness)
- **Schema**:
  ```json
  {
    "question": "string",
    "answer_text": "string",
    "evidence_node_ids": ["string"],
    "latency_ms": float,
    "confidence_note": "string"
  }
  ```
- **Dependency**: Evaluator can start once Orchestrator and Answer Generator are integrated and callable.

### Estimated Timeline (Ideal Path)

| Phase | Days | Activities | Owner(s) |
| --- | --- | --- | --- |
| Foundation | 1-2 | D-1, D-2 (config, logging, models) | Shared |
| Core Modules | 3-7 | D-3 to D-6 (Data lane); T-1, R-1 to R-3 (Backend lane) | Data + Backend (parallel) |
| AI Integration | 8-9 | A-1 to A-3 (Answer Gen); integrate with Orchestrator | AI + Backend |
| Evaluation | 10-11 | E-1 to E-3 (Baseline, comparison) | Data |
| Hardening | 12-13 | O-1 to O-3 (Observability); Doc-1, Doc-2 (Docs) | Backend + Shared (parallel) |

**Critical path**: Shared → Data → Backend → AI → Evaluation (depends on all preceding).

---

## 8. Acceptance Rubric

This rubric guides the coding agent and verification evaluator. Scores are weighted; total must equal 1.0.

### Weighted Scoring Rubric

| Criterion | Weight | Scoring Logic | Pass Threshold |
| --- | --- | --- | --- |
| **Correctness** | 0.30 | Unit + integration tests pass; modules produce expected outputs on known inputs; no hangs/crashes. | >= 0.90 (1 point each for: unit tests pass, integration tests pass, e2e runs without crash) |
| **Retrieval Quality** | 0.20 | Baseline evaluation: grounding score (expected doc/section in retrieved nodes) >= 0.70; coverage = 1.00 (all answers have evidence). | grounding >= 0.70 AND coverage = 1.00 |
| **Performance** | 0.15 | End-to-end latency p95 <= 12s on local environment; tree search latency < 500ms. | p95 latency <= 12s AND tree search < 500ms |
| **Observability** | 0.15 | Structured logs present (one per pipeline stage); correlation IDs injected; metrics emitted (retrieval latency, node count, etc.); no secrets in logs. | >= 0.80 (logs formatted correctly, metrics emitted, no PII/secrets detected) |
| **Config & Hardening** | 0.10 | All thresholds externalized in YAML; config loads without code change; error handling exists (fallbacks for parser failure, LLM timeout, missing nodes); no hardcoded values. | >= 0.90 (config loads, all thresholds external, error paths tested) |
| **Documentation** | 0.10 | System-level docs (architecture, setup, testing, eval, observability) complete and accurate; module docs follow 14-section format; setup steps are runnable. | All required docs present and sections complete; setup tested |

### Per-Milestone Scoring

**Milestone 1** (Foundation):
- Config loads: Pass/Fail
- Logging initialized: Pass/Fail
- Data models valid: Pass/Fail
- **Target**: All Pass

**Milestone 2** (Data Processing):
- PDF parser unit tests pass: Pass/Fail
- Tree constructed and validated: Pass/Fail
- Persistence round-trip successful: Pass/Fail
- **Target**: All Pass

**Milestone 3** (Retrieval):
- Tree search unit + integration tests pass: Pass/Fail
- Candidate scoring valid: Pass/Fail
- Evidence assembly correct: Pass/Fail
- **Target**: All Pass; tree search latency < 500ms

**Milestone 4** (Answer Generation):
- Answer generator produces output: Pass/Fail
- Constraints enforced: Pass/Fail
- Confidence scoring works: Pass/Fail
- **Target**: All Pass; LLM latency logged

**Milestone 5** (Evaluation):
- Evaluator runs without crash: Pass/Fail
- Grounding >= 0.70: Pass/Fail (or reason documented)
- Evidence coverage = 1.00: Pass/Fail
- Latency p95 <= 12s: Pass/Fail
- **Target**: Grounding >= 0.70 OR documented blockers; coverage = 1.00; latency <= 12s

**Milestone 6** (Hardening & Docs):
- Config externalizable: Pass/Fail
- Error handling tested: Pass/Fail
- System docs complete: Pass/Fail
- Module docs complete: Pass/Fail
- **Target**: All Pass

### Overall Success Criteria

The implementation passes when:

1. **All unit tests pass** (`pytest tests/unit/` > 80% coverage of core modules).
2. **All integration tests pass** (`pytest tests/integration/`; at least 1 test per major workflow).
3. **E2E pipeline runs** (`scripts/run_e2e.py` completes without crash).
4. **Evaluation baseline completes**:
   - Grounding >= 0.70 (or blockers documented in memo).
   - Evidence coverage = 1.00.
   - p95 latency <= 12s.
5. **Thresholds are externalized** (all in `config/thresholds.yaml`; no hardcoded values in code).
6. **Logs are clean** (no secrets/PII; correlation IDs present; structured format).
7. **Documentation is complete**:
   - System-level docs (6 files) present and accurate.
   - Module-level docs (6 files) follow 14-section format.
   - Setup steps runnable (tested by human or script).
8. **No unhandled exceptions** or panics in any module.

---

## 9. Risks & Rollbacks

### Known Risks

#### Risk 1: PDF Parsing Quality on Hitachi Corpus
- **Symptom**: Tree extraction produces flat/shallow trees (avg depth < 2) due to poorly structured PDFs.
- **Likelihood**: Medium (scanned or legacy PDFs common in technical corpora).
- **Impact**: Retrieval performance degraded; may fail to meet grounding >= 0.70.
- **Mitigation**:
  - Implement heading detection with fallback to page-level nodes (Task D-3).
  - Run parser on sample PDF early (Milestone 2); inspect trees manually.
  - If avg tree depth < 2, escalate and consider OCR or manual tagging.
- **Rollback**: If tree quality unacceptable, switch to page-level chunking (no hierarchical structure); accept reduced retrieval sophistication.

#### Risk 2: LLM Reasoning Instability
- **Symptom**: LLM-based tree traversal or answer generation varies across runs even with fixed seed/temperature.
- **Likelihood**: Low-medium (depends on LLM provider stability).
- **Impact**: Evaluation results may not be reproducible; baseline grounding varies.
- **Mitigation**:
  - Set temperature=0, use fixed seed in LLM calls (Task A-1).
  - Run baseline evaluation multiple times (N=3); report mean ± std dev.
  - If variation > 10%, escalate and consider non-LLM candidate scoring.
- **Rollback**: Use deterministic heuristics for tree traversal (keyword + tag match only); remove LLM-based node scoring.

#### Risk 3: Latency Budget Overrun
- **Symptom**: p95 end-to-end latency > 12s due to LLM call overhead or tree traversal complexity.
- **Likelihood**: Medium (LLM calls are typically 1-3s).
- **Impact**: Does not meet design target; evaluation may fail acceptance.
- **Mitigation**:
  - Profile each stage (D-2: Trace Logger; Task O-1: Metrics).
  - Implement early candidate cutoff if > 20 nodes; rerank top 10 only.
  - Run baseline with instrumentation (Day 11); identify slow stages.
  - If LLM call is bottleneck, batch requests or use faster model.
- **Rollback**: Accept p95 <= 20s for POC (documented in memo); re-optimize for production.

#### Risk 4: Evaluation Set Misalignment
- **Symptom**: 20-question baseline doesn't match expected grounding anchors; manual review flags > 30% false positives.
- **Likelihood**: Medium (questions may not match corpus structure).
- **Impact**: Grounding score may be artificially low; invalidates comparison.
- **Mitigation**:
  - Finalize evaluation_questions.json early (before Milestone 2); manually verify 5 questions against tree structure.
  - Run pilot evaluation on 5 questions at Milestone 5 start; adjust anchors if needed.
  - Document any mismatch and adjust scoring (e.g., partial credit for nearby sections).
- **Rollback**: Use synthetic QA pairs from `.github/SampleData/` for baseline; defer Hitachi corpus evaluation.

#### Risk 5: Configuration Complexity
- **Symptom**: Too many external thresholds; system becomes hard to tune for new PDFs.
- **Likelihood**: Low-medium (many parameters in design).
- **Impact**: POC usability degraded; evaluation setup complex.
- **Mitigation**:
  - Externalize only critical thresholds (Task O-2): tree_depth, max_nodes, retrieval_grounding_target, latency_target.
  - Use sensible defaults; provide comments in YAML.
  - Create `config/presets.yaml` with recommended profiles (e.g., "strict", "balanced", "permissive").
- **Rollback**: Hard-code thresholds; make config optional (read defaults if missing).

#### Risk 6: Insufficient Evidence for Answer Generation
- **Symptom**: Tree search retrieves very few nodes (< 2); answer generator cannot ground answer.
- **Likelihood**: Medium (some questions may not match tree structure).
- **Impact**: Answers marked low-confidence; may fail evidence coverage criterion.
- **Mitigation**:
  - Implement breadth-first traversal (Task T-1) to explore multiple paths.
  - Implement fallback: if < 2 nodes, expand search radius by 1 level (Task O-3).
  - Log "insufficient evidence" warnings; include in evaluation report.
- **Rollback**: Return explicit "No relevant information found" message; do not attempt answer generation.

### Rollback Procedures

#### If Grounding < 0.70 at Milestone 5
1. Inspect top 5 failed questions; identify pattern (e.g., "questions about safety" consistently miss).
2. Check tree structure for those documents; assess if pattern is PDF parsing issue or retrieval logic.
3. If parsing: revisit Task D-3 (heading detection); re-parse corpus.
4. If retrieval: revisit Task T-1 (traversal depth, candidate scoring); loosen thresholds in config.
5. Run evaluation again; document adjustments in `output/evaluation_report.json`.
6. If still < 0.70, escalate and document as known limitation; proceed to Milestone 6 with caveat.

#### If Latency > 12s at Milestone 5
1. Profile each stage (instrumentation from Task O-1).
2. If PDF parsing: optimize PDF parser or batch-process offline.
3. If tree search: cap candidate breadth or depth; pre-compute scoring.
4. If LLM call: use faster model, smaller prompt, or async batching (not in POC).
5. Document latency findings in `output/evaluation_report.json`.
6. If still > 12s, accept and document as POC limitation; recommend optimization for prod.

#### If Module Crashes or Hangs
1. Isolate to specific module (unit test failure).
2. Add error handling (Task O-3) and log detailed failure.
3. Return structured error response to caller (not crash).
4. Document error mode and recovery in module docs (Task Doc-2).
5. Re-run tests; ensure error is non-fatal.

#### If Configuration Cannot be Externalized
1. Review hardcoded values in code (grep "= [0-9]", "= \"").
2. Move to `config/thresholds.yaml`; add type validation.
3. Test config load + override via env var.
4. Document in Task O-2.

---

## 10. Known Open Items & Provisional Defaults

### Gap 1: Canonical Evaluation Question Set
- **Status**: Assumed Closed (POC)
- **Definition**: 20 representative questions covering Hitachi corpus (8 manuals, 5 FAQ, 4 product brochures, 3 drawings) with expected document_id and section anchors.
- **Provisional default**: To be finalized before Milestone 5; placeholder structure provided in `data/evaluation_questions.json` template.
- **Action**: Product owner to populate `data/evaluation_questions.json` by Day 10.

### Gap 2: Tree Extraction Rules for Weakly Structured PDFs
- **Status**: Assumed Closed (POC)
- **Definition**: Heading regex + font/size heuristics; fallback to page-level nodes if structure weak.
- **Provisional default**:
  - Heading detection: lines matching regex `^#+\s+` or font size > base + 2pts → heading.
  - Fallback: If < 5 headings in document, treat each page as a node.
  - Merge small nodes (< 50 words) with siblings.
- **Action**: Implemented in Task D-3; tested on sample PDF by Milestone 2.

### Gap 3: Runtime Mode
- **Status**: Closed (Local-only for POC)
- **Definition**: POC runs on local machine; Azure mapping provided for future iteration.
- **Rationale**: Simplifies setup, avoids infra costs, focuses on algorithm validation.
- **Action**: Confirmed in DESIGN Checkpoint C; no infra tasks in this plan.

### Gap 4: Acceptance Threshold Values
- **Status**: Assumed Closed (POC)
- **Definition**: Configurable defaults externalized in `config/thresholds.yaml`.
- **Provisional defaults**:
  - `retrieval_grounding`: >= 0.70
  - `evidence_trace_coverage`: = 1.00
  - `p95_latency_target_sec`: <= 12
  - `tree_traversal_max_depth`: 3
  - `tree_traversal_max_candidates`: 20
  - `evidence_assembly_max_chars`: 2000
  - `answer_confidence_threshold`: >= 0.6 (for explicit low-confidence marking)
- **Action**: Implemented in Task D-1 (config framework); validated in Task O-2.

### Gap 5: Data Retention & Sanitization Policy
- **Status**: Intentionally Open (Not blocking POC)
- **Definition**: How long to retain raw PDFs, parsed content, and trace logs; what telemetry is allowed.
- **Provisional posture**: POC logs all traces without enforcement; production hardening deferred.
- **Action**: Document as known limitation in docs; flag for security review before production.

---

## 11. Deliverables Summary

### By Milestone

| Milestone | Deliverable | Format | Location |
| --- | --- | --- | --- |
| 1 | Config framework, logging setup, data models | Python code | `src/config.py`, `src/models/`, `src/observability.py` |
| 2 | PDF parser, metadata extractor, tree builder, persistence | Python code + JSONL trees | `src/data_processor.py`, `src/pdf_parser.py`, `src/tree_builder.py`, data trees in `data/trees/` |
| 3 | Tree search, question analyzer, evidence assembler | Python code | `src/tree_search.py`, `src/question_analyzer.py`, `src/evidence_assembler.py` |
| 4 | Answer generator, orchestrator | Python code | `src/answer_generator.py`, `src/orchestrator.py` |
| 5 | Evaluator, baseline run, comparison memo | Python code + JSON report + markdown memo | `src/evaluator.py`, `output/evaluation_report.json`, `docs/comparison-memo.md` |
| 6 | Hardening (error handling, observability, config), docs | Python code + markdown | `src/error_handling.py`, `src/metrics_collector.py`, `docs/*.md`, module `documentation.md` files |

### Final Artifacts

```
output/
├── IMPLEMENTATIONPLAN.md (this file)
├── evaluation_report.json (baseline eval results)
├── DESIGN.md (approved, for reference)
├── PROBLEMSTATEMENT.md (approved, for reference)
└── TechnicalGaps.md (approved, for reference)

src/
├── __init__.py
├── models/
│   ├── __init__.py
│   ├── document.py
│   └── evaluation.py
├── config.py
├── observability.py
├── trace_logger.py
├── pdf_parser.py
├── data_processor.py
├── metadata_extractor.py
├── tree_builder.py
├── persistence.py
├── index_builder.py
├── tree_search.py
├── candidate_scorer.py
├── question_analyzer.py
├── evidence_assembler.py
├── orchestrator.py
├── answer_generator.py
├── evaluator.py
├── metrics.py
├── metrics_collector.py
├── error_handling.py
├── data_processor/
│   └── documentation.md
├── tree_builder/
│   └── documentation.md
├── tree_search/
│   └── documentation.md
├── orchestrator/
│   └── documentation.md
├── answer_generator/
│   └── documentation.md
└── evaluator/
    └── documentation.md

tests/
├── __init__.py
├── unit/
│   ├── test_models.py
│   ├── test_config.py
│   ├── test_observability.py
│   ├── test_pdf_parser.py
│   ├── test_metadata_extractor.py
│   ├── test_tree_builder.py
│   ├── test_persistence.py
│   ├── test_tree_search.py
│   ├── test_candidate_scorer.py
│   ├── test_question_analyzer.py
│   ├── test_evidence_assembler.py
│   ├── test_answer_generator.py
│   ├── test_metrics.py
│   └── test_error_handling.py
├── integration/
│   ├── test_data_processor.py
│   ├── test_tree_builder_full.py
│   ├── test_persistence_full.py
│   ├── test_tree_search_full.py
│   ├── test_orchestrator.py
│   ├── test_answer_generator_with_llm.py
│   ├── test_evaluation_full.py
│   └── test_error_handling_full.py
└── e2e/
    └── test_e2e_pipeline.py

config/
├── __init__.py
├── thresholds.yaml
├── schema.json
└── presets.yaml (optional)

scripts/
├── run_evaluation.py
└── run_e2e.py

data/
├── __init__.py
├── evaluation_questions.json
└── trees/ (generated during Milestone 2)

docs/
├── architecture.md (updated)
├── local-setup.md (updated)
├── testing.md (updated)
├── evaluation.md (updated)
├── observability.md (updated)
└── deployment.md (updated with local-only note)

README.md (updated with POC overview)
requirements.txt (updated with dependencies)
```

---

## 12. Success Criteria Checklist

A human reviewer can verify completion by checking:

- [ ] All 6 milestones have passing tests.
- [ ] Unit test coverage >= 80% for core modules (models, parser, tree, search, answer gen).
- [ ] Integration tests pass for all 8 workflows (data → tree, question → search, evidence → answer, etc.).
- [ ] E2E pipeline runs without crash on sample PDF.
- [ ] Evaluation baseline completes:
  - [ ] Grounding >= 0.70 (or documented blockers in memo).
  - [ ] Evidence coverage = 1.00.
  - [ ] p95 latency <= 12s.
- [ ] Config fully externalized in `config/thresholds.yaml`; no hardcoded values.
- [ ] Logs are structured (JSON or key=value format); no secrets/PII.
- [ ] System-level docs present and accurate (6 files under `docs/`).
- [ ] Module-level docs present and complete (14 sections each; 6 files under `src/*/`).
- [ ] Setup steps tested and runnable (at least one human or script validation).
- [ ] All error handlers in place; no unhandled exceptions.
- [ ] Comparison memo written (vs. chunk-and-embed RAG).

---

## 13. Handoff & Next Steps

### Immediate Actions (Before Coding Begins)

1. **Finalize evaluation_questions.json** (Gap 1): Product owner populates with 20 questions and expected anchors by Day 1.
2. **Confirm LLM endpoint**: Verify OpenAI API, Azure OpenAI, or local Ollama is accessible; document endpoint in config template.
3. **Prepare Hitachi corpus**: Confirm 18 PDFs are accessible at `./data/raw_pdfs/` or similar; assess tree extraction quality on sample PDF.
4. **Assign lanes**: Confirm Data, Backend, AI, and Shared engineer assignments.

### Coding Phase

- **Shared engineer**: Start D-1, D-2 (config, logging) immediately.
- **Data engineer**: Once D-2 ready, start D-3 through D-6 in sequence.
- **Backend engineer**: Once D-2 ready, start R-1 and T-1 in parallel; integrate as dependencies complete.
- **AI engineer**: Once R-2 ready, start A-1 through A-3.
- **All lanes**: Commit test-first; run tests locally before pushing.

### Verification Phase (Milestone 5)

- Run baseline evaluation on 20 questions; capture report to `output/evaluation_report.json`.
- Manual spot-check 5 answers for grounding and relevance.
- Profile latency; document findings.
- If grounding >= 0.70: mark evaluation PASS; proceed to hardening.
- If grounding < 0.70: document blockers and escalate per risk mitigation; decide whether to re-tune or accept limitation.

### Documentation Phase (Milestone 6)

- Update all system docs under `docs/` with final design, setup, testing, evaluation, observability.
- Write module docs (one per module) following 14-section structure.
- Review for completeness: can a new engineer onboard using only the docs?
- Update README and requirements.txt.

### Deliverable Gate

- [ ] IMPLEMENTATIONPLAN.md signed off by all lanes.
- [ ] All tests pass (unit, integration, e2e).
- [ ] Evaluation baseline complete (grounding >= 0.70 OR documented).
- [ ] Docs reviewed and complete.
- [ ] Ready for handoff to verification-evaluator and Documentation Governance Agent.

---

**Plan Status**: Ready for Coding  
**Approval Required**: Human sign-off on milestones, lane assignments, and LLM endpoint.  
**Estimated Duration**: 13 days (sequential) or 9 days (parallel with 3 lanes).  
**Plan Owner**: Implementation Planner  
**Last Updated**: 2026-07-07  
