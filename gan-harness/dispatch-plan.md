# Parallel Build Dispatch Plan — Vectorless RAG POC

**Status**: READY TO DISPATCH  
**Date**: 2025-01-15  
**Plan Version**: 1.0  
**Parallel Build Mode**: Three specialist lanes (Data, Backend, AI) + Shared foundation  

---

## 1. Executive Summary

This dispatch plan decomposes the approved IMPLEMENTATIONPLAN.md into four independent workstreams for parallel execution. Three specialist agents will work concurrently on Data, Backend, and AI lanes, coordinated by explicit interface contracts. A shared foundation (config, logging, docs) unblocks all lanes. Expected completion: **9 days** vs. 13 days sequential (30% speedup).

---

## 2. Lane Structure & Ownership

### Lane 1: Shared Foundation
**Specialist Agent**: Not assigned (orchestrator-owned)  
**Responsible for**: D-1, D-2, Doc-1, Doc-2 (part of hardening)  
**Owned files**:

| File | Task | Operation | Purpose |
| --- | --- | --- | --- |
| `src/models/document.py` | D-1 | Create | Document, TreeNode, RetrievalTrace, AnswerRecord dataclasses |
| `src/models/evaluation.py` | D-1 | Create | EvaluationQuestion, EvaluationScore dataclasses |
| `src/config.py` | D-1 | Create | Config loader, defaults, schema validation |
| `config/thresholds.yaml` | D-1 | Create | All configurable thresholds |
| `config/schema.json` | D-1 | Create | JSON schema for config validation |
| `src/observability.py` | D-2 | Create | Logging setup, correlation ID injection |
| `src/trace_logger.py` | D-2 | Create | Structured trace logging |
| `tests/unit/test_models.py` | D-1 | Create | Unit tests for models |
| `tests/unit/test_config.py` | D-1 | Create | Unit tests for config |
| `tests/unit/test_observability.py` | D-2 | Create | Unit tests for logging |

**Timeline**: Days 1-2 (CRITICAL PATH - blocks all other lanes)  
**Start condition**: Immediate  
**Dependencies**: None  
**Upstream contracts**: None

---

### Lane 2: Data Processing & Evaluation
**Specialist Agent**: `@data-engineer`  
**Responsible for**: D-3, D-4, D-5, D-6, E-1, E-2, E-3 (data tasks + evaluation)  
**Owned files**:

| File | Task | Operation | Purpose |
| --- | --- | --- | --- |
| `src/pdf_parser.py` | D-3 | Create | PDF text extraction, heading detection |
| `src/data_processor.py` | D-3 | Create | Orchestrates PDF reading, parsing, metadata extraction |
| `src/metadata_extractor.py` | D-4 | Create | Derives document title, category, tags |
| `src/tree_builder.py` | D-5 | Create | Builds hierarchical tree, generates node summaries |
| `src/persistence.py` | D-6 | Create | Persists trees/nodes to JSONL |
| `src/index_builder.py` | D-6 | Create | Builds CSV index for node lookup |
| `src/evaluator.py` | E-1 | Create | Evaluation harness, scoring logic |
| `src/metrics.py` | E-1 | Create | Metrics functions (grounding, coverage) |
| `tests/unit/test_pdf_parser.py` | D-3 | Create | Unit tests for PDF extraction |
| `tests/unit/test_metadata_extractor.py` | D-4 | Create | Unit tests for metadata extraction |
| `tests/unit/test_tree_builder.py` | D-5 | Create | Unit tests for tree construction |
| `tests/unit/test_persistence.py` | D-6 | Create | Unit tests for JSONL persistence |
| `tests/unit/test_metrics.py` | E-1 | Create | Unit tests for metrics |
| `tests/integration/test_data_processor.py` | D-3 | Create | Integration: parse → extract metadata |
| `tests/integration/test_tree_builder_full.py` | D-5 | Create | Integration: full tree construction |
| `tests/integration/test_persistence_full.py` | D-6 | Create | Integration: persist and reload |
| `tests/integration/test_evaluation_full.py` | E-1 | Create | Integration: evaluator on mini Q&A set |
| `scripts/run_evaluation.py` | E-2 | Create | Evaluation script; outputs report |
| `data/evaluation_questions.json` | E-1 | Create | 20-question baseline set |
| `output/evaluation_report.json` | E-2 | Create | Auto-generated baseline results |
| `docs/comparison-memo.md` | E-3 | Create | Comparison vs. chunk-and-embed RAG |
| `src/data_processor/documentation.md` | Doc-2 | Create | Module-level docs |
| `src/tree_builder/documentation.md` | Doc-2 | Create | Module-level docs |
| `src/evaluator/documentation.md` | Doc-2 | Create | Module-level docs |

**Timeline**: Days 3-11  
**Start condition**: D-1, D-2 complete (shared foundation ready)  
**Dependencies**:
- Upstream: Shared foundation (D-1, D-2)
- Cross-lane: None (data is a pure producer; doesn't depend on backend/AI)
- Blocking downstream: TreeSchema contract published (D-6 output)

**Blocking/Unblocking**:
- **Blocking**: T-1 (tree search) cannot start until D-6 (persistence) is done.
- **Unblocking**: E-1 (evaluation) can start once D-6 is done (trees persisted); does NOT need R-3 or A-3 yet. E-1 builds harness; E-2 and E-3 depend on full pipeline (R-3 + A-3).

---

### Lane 3: Backend (Tree Search & Orchestration)
**Specialist Agent**: `@backend-engineer`  
**Responsible for**: T-1, T-2, R-1, R-2, R-3, O-1, O-2, O-3 (search, orchestration, observability, error handling)  
**Owned files**:

| File | Task | Operation | Purpose |
| --- | --- | --- | --- |
| `src/tree_search.py` | T-1, T-2 | Create | BFS traversal, candidate collection, filtering |
| `src/candidate_scorer.py` | T-1 | Create | Scores candidates by heading + tag + LM |
| `src/question_analyzer.py` | R-1 | Create | Extracts keywords, infers answer type, derives tags |
| `src/evidence_assembler.py` | R-2 | Create | Composes evidence bundles from node IDs |
| `src/orchestrator.py` | R-3 | Create | Online pipeline orchestration |
| `src/error_handling.py` | O-3 | Create | Error types, handling, fallback messages |
| `src/metrics_collector.py` | O-1 | Create | Metric emission and aggregation |
| `tests/unit/test_tree_search.py` | T-1, T-2 | Create | Unit tests for BFS, scoring, filtering |
| `tests/unit/test_candidate_scorer.py` | T-1 | Create | Unit tests for candidate scoring |
| `tests/unit/test_question_analyzer.py` | R-1 | Create | Unit tests for question analysis |
| `tests/unit/test_evidence_assembler.py` | R-2 | Create | Unit tests for evidence assembly |
| `tests/unit/test_metrics_collector.py` | O-1 | Create | Unit tests for metric collection |
| `tests/unit/test_error_handling.py` | O-3 | Create | Unit tests for error handling |
| `tests/integration/test_tree_search_full.py` | T-1, T-2 | Create | Integration: question → search → candidates |
| `tests/integration/test_orchestrator.py` | R-3 | Create | Integration: full online pipeline |
| `tests/integration/test_error_handling_full.py` | O-3 | Create | Integration: error handling with failures |
| `src/tree_search/documentation.md` | Doc-2 | Create | Module-level docs |
| `src/orchestrator/documentation.md` | Doc-2 | Create | Module-level docs |

**Timeline**: Days 3-12  
**Start condition**: D-1, D-2 complete (shared foundation ready); T-1 blocked until D-6 (trees persist)  
**Dependencies**:
- Upstream: Shared foundation (D-1, D-2)
- Cross-lane: TreeSchema contract (published by D-6 from Data lane)
- Blocking downstream: TreeSearchContract (published by T-1), QuestionAnalysisContract (published by R-1), EvidenceContract (published by R-2)

**Critical path within lane**:
1. R-1 (question analysis) can start immediately after shared foundation (doesn't depend on D-6).
2. T-1, T-2 (tree search) MUST wait for D-6 (data persistence ready) before coding.
3. R-2 (evidence assembly) depends on T-1 being designed/partially coded.
4. R-3 (orchestrator) depends on R-1, R-2, T-1 all being at least partially ready.
5. O-1, O-2, O-3 (observability, config, error handling) can run in parallel with retrieval once R-3 is partially ready.

---

### Lane 4: AI (Answer Generation)
**Specialist Agent**: `@ai-engineer`  
**Responsible for**: A-1, A-2, A-3 (LLM answer generation, constraint enforcement, confidence scoring)  
**Owned files**:

| File | Task | Operation | Purpose |
| --- | --- | --- | --- |
| `src/answer_generator.py` | A-1, A-2, A-3 | Create | LLM-based answer generation, constraints, confidence |
| `tests/unit/test_answer_generator.py` | A-1, A-2, A-3 | Create | Unit tests for answer generation and constraints |
| `tests/integration/test_answer_generator_with_llm.py` | A-1 | Create | Integration: LLM-based answer generation |
| `src/answer_generator/documentation.md` | Doc-2 | Create | Module-level docs |

**Timeline**: Days 6-10  
**Start condition**: D-1, D-2 complete (shared foundation); can parallelize with Backend R-1  
**Dependencies**:
- Upstream: Shared foundation (D-1, D-2)
- Cross-lane: EvidenceContract (published by R-2 from Backend lane)
- Blocking downstream: AnswerContract (published by A-3), integration into R-3 (orchestrator)

**Critical path within lane**:
1. A-1 (answer generation) can start once EvidenceContract is available (day 6-7).
2. A-2 (constraint enforcement) depends on A-1.
3. A-3 (confidence scoring) depends on A-2.
4. Integration into R-3 (orchestrator) requires A-3 to be complete.

---

## 3. Shared Lane: Documentation & Cross-Cutting

**Specialist Agent**: Orchestrator-owned (coordinate with all lanes)  
**Responsible for**: D-1, D-2 (foundation), Doc-1, Doc-2 (final docs)  
**System-level docs** (Doc-1):

| File | Task | Content |
| --- | --- | --- |
| `docs/architecture.md` | Doc-1 | Update with final module design, data flow |
| `docs/local-setup.md` | Doc-1 | Setup steps, dependencies, seed data, validation |
| `docs/testing.md` | Doc-1 | Test commands, expected outputs, coverage |
| `docs/evaluation.md` | Doc-1 | Evaluation harness, baseline results, comparison |
| `docs/observability.md` | Doc-1 | Logging layout, metrics, alerts, troubleshooting |
| `docs/deployment.md` | Doc-1 | Note: POC is local-only; Azure mapping for future |

**Timeline**: Days 12-13 (depends on all lanes completing)  
**Start condition**: All tasks complete (or near completion)

---

## 4. Contract Dependency Map

### 4.1 Contracts (Published & Consumed)

| Contract | Publisher | Consumer(s) | Pub Day | Blocking Consumer |
| --- | --- | --- | --- | --- |
| **TreeSchema.md** | Data (D-6) | Backend (T-1), AI (A-1) | ~Day 5 | Day 6 (T-1 can start coding) |
| **QuestionAnalysisContract.md** | Backend (R-1) | Backend (T-1), Backend (R-3) | ~Day 3 | Day 3 (T-1 can read schema) |
| **TreeSearchContract.md** | Backend (T-1) | Backend (R-2), Data (E-1) | ~Day 6 | Day 6-7 (R-2, E-1) |
| **AnswerContract.md** | AI (A-3) | Backend (R-3), Data (E-1) | ~Day 9 | Day 9-10 (R-3 integration, E-2 eval) |

### 4.2 Data Dependency Graph

```
Shared (D-1, D-2)  [Days 1-2, CRITICAL PATH]
  ↓
Data (D-3→D-6)      [Days 3-5] → publishes TreeSchema (Day ~5)
  ↓
Backend:
  ├─ R-1 (Question Analysis) [Days 3-4, can start Day 3]
  ├─ T-1 (Tree Search) [Days 6-7, BLOCKED until D-6 & TreeSchema]
  │  ↓
  ├─ R-2 (Evidence Assembly) [Days 6-7]
  │  ↓
  └─ R-3 (Orchestrator) [Days 7-8]
       ↓ ↓ ↓
AI:
  └─ A-1→A-2→A-3 (Answer Generation) [Days 8-9, BLOCKED until R-2 ready]
       ↓
Data:
  └─ E-1→E-2→E-3 (Evaluation) [Days 10-11, BLOCKED until R-3 & A-3]

Backend:
  └─ O-1,O-2,O-3 (Observability) [Days 9-12, can parallel with above]

Shared:
  └─ Doc-1, Doc-2 [Days 12-13, depends on all above]
```

---

## 5. Execution Timeline

### Phase 1: Foundation (Days 1-2)
**Orchestrator (Shared)**

| Task | Day | Owner | Deliverable | Acceptance |
| --- | --- | --- | --- | --- |
| D-1: Data Models & Config | 1-2 | Orchestrator | `src/models/`, `src/config.py`, `config/thresholds.yaml` | Config loads; models instantiate; env var override works |
| D-2: Logging & Tracing | 1-2 | Orchestrator | `src/observability.py`, `src/trace_logger.py` | Logs write with correlation ID; no secrets |

**Unlock**: All downstream lanes (Data, Backend, AI)

---

### Phase 2: Parallel Data + Backend Foundation (Days 3-5)

**Data Lane (@data-engineer)**:

| Task | Days | Milestone | Deliverable | Acceptance |
| --- | --- | --- | --- | --- |
| D-3: PDF Parsing | 3-4 | M2 | `src/pdf_parser.py`, `src/data_processor.py` | Sample PDF text extracted; headings detected; tests pass |
| D-4: Metadata Extraction | 4 | M2 | `src/metadata_extractor.py` | Tags assigned deterministically; tests pass |
| D-5: Tree Construction | 4-5 | M2 | `src/tree_builder.py` | Tree with >= 3 levels; no cycles; tests pass |
| D-6: Persistence | 5 | M2 | `src/persistence.py`, `src/index_builder.py` | JSONL round-trip; index lookup fast; **TreeSchema published** |

**Backend Lane (@backend-engineer)**:

| Task | Days | Milestone | Deliverable | Acceptance |
| --- | --- | --- | --- | --- |
| R-1: Question Analyzer | 3-4 | M3 | `src/question_analyzer.py` | Keywords extracted; answer type inferred; deterministic; **QuestionAnalysisContract published** |
| (T-1 blocked by D-6) | 5-6 | M3 | — | Wait for TreeSchema |

**AI Lane (@ai-engineer)**:

| Task | Days | Status | Notes |
| --- | --- | --- | --- |
| (A-1 blocked by R-2) | — | Blocked | Wait for EvidenceContract from Backend |

**Unlock at end of Phase 2**: TreeSchema → T-1 can start; everything else ready for Phase 3

---

### Phase 3: Backend Tree Search + AI Foundation (Days 6-7)

**Backend Lane (@backend-engineer)**:

| Task | Days | Milestone | Deliverable | Acceptance |
| --- | --- | --- | --- | --- |
| T-1: Tree Search | 6-7 | M3 | `src/tree_search.py`, `src/candidate_scorer.py` | BFS traversal; candidates scored; latency < 500ms; tests pass; **TreeSearchContract published** |
| T-2: Document Filtering | 6-7 | M3 | Extend `src/tree_search.py` | Filter_documents works; tests pass |
| R-2: Evidence Assembly | 6-7 | M3 | `src/evidence_assembler.py` | Evidence bundled; context capped; tests pass; **EvidenceContract published** |

**AI Lane (@ai-engineer)**:

| Task | Days | Milestone | Deliverable | Acceptance |
| --- | --- | --- | --- | --- |
| A-1: Answer Generation | 6-7 | M4 | `src/answer_generator.py` | LLM called; answer generated; traceability preserved; tests pass |

**Data Lane**:

| Task | Days | Status | Notes |
| --- | --- | --- | --- |
| E-1 (Evaluation Harness) | 6-7 | Ready | Can now implement with TreeSchema + TreeSearchContract |

**Unlock at end of Phase 3**: EvidenceContract → A-1 can finalize; R-3 can start

---

### Phase 4: Backend Orchestration + AI Constraints (Days 8-9)

**Backend Lane (@backend-engineer)**:

| Task | Days | Milestone | Deliverable | Acceptance |
| --- | --- | --- | --- | --- |
| R-3: Orchestrator | 8 | M3 | `src/orchestrator.py` | Question → search → assemble → integrate with AI; end-to-end test; latency logged |

**AI Lane (@ai-engineer)**:

| Task | Days | Milestone | Deliverable | Acceptance |
| --- | --- | --- | --- | --- |
| A-2: Constraints | 8 | M4 | Extend `src/answer_generator.py` | Constraint enforcement works; violations logged |
| A-3: Confidence Scoring | 9 | M4 | Extend `src/answer_generator.py` | Confidence score computed; fallback works; **AnswerContract published** |

**Data Lane**:

| Task | Days | Milestone | Deliverable | Acceptance |
| --- | --- | --- | --- | --- |
| E-1: Evaluation Harness | 8-9 | M5 | `src/evaluator.py`, `src/metrics.py` | Harness reads Q&A; runs pipeline; computes metrics |

**Unlock at end of Phase 4**: AnswerContract → E-2 (baseline evaluation) can start; R-3 integration complete

---

### Phase 5: Evaluation (Days 10-11)

**Data Lane (@data-engineer)**:

| Task | Days | Milestone | Deliverable | Acceptance |
| --- | --- | --- | --- | --- |
| E-2: Baseline Run | 10-11 | M5 | Populate `data/evaluation_questions.json`; run `scripts/run_evaluation.py` | Grounding >= 0.70 (or reason documented); coverage = 1.00; p95 latency <= 12s |
| E-3: Comparison | 11 | M5 | `docs/comparison-memo.md` | Comparison vs. chunk-and-embed written; >500 words; grounded in results |

**Backend Lane**:

| Task | Days | Milestone | Deliverable | Acceptance |
| --- | --- | --- | --- | --- |
| O-1: Metrics | 9-10 | M6 | `src/metrics_collector.py` | Metrics emitted; aggregation correct; tested |
| O-2: Config Externalization | 9-10 | M6 | Extend `config/thresholds.yaml`; validate in tests | Config loadable; env var override; schema validation |
| O-3: Error Handling | 10-11 | M6 | `src/error_handling.py`; integrate into all modules | PDF failure fallback; LLM timeout; missing nodes; all tested |

**Unlock at end of Phase 5**: Full pipeline validated; ready for hardening and docs

---

### Phase 6: Hardening & Documentation (Days 12-13)

**Shared Lane (Orchestrator)**:

| Task | Days | Milestone | Deliverable | Acceptance |
| --- | --- | --- | --- | --- |
| E2E Integration Test | 12 | M6 | `tests/e2e/test_e2e_pipeline.py` | Full pipeline from raw PDF to answers; no crashes |
| Doc-1: System Docs | 12-13 | M6 | Update `docs/architecture.md`, `docs/local-setup.md`, `docs/testing.md`, `docs/evaluation.md`, `docs/observability.md`, `docs/deployment.md` | All 6 docs complete; setup steps runnable; test commands correct |
| Doc-2: Module Docs | 12-13 | M6 | Create `src/*/documentation.md` (6 modules) | All 14-section format; sections concrete; no placeholders |
| README.md | 12-13 | M6 | Update with POC overview, quick start, links | Clear, professional, onboarding-ready |

**Status at end**: Implementation complete; ready for code review and verification

---

## 6. Inter-Lane Synchronization

### 6.1 Handoff Points (Contract Boundaries)

1. **Day 5**: Data publishes TreeSchema → Backend T-1 unblocked (Day 6).
2. **Day 4**: Backend publishes QuestionAnalysisContract → T-1 can read/code against it.
3. **Day 6-7**: Backend publishes TreeSearchContract → Data E-1 can implement using it.
4. **Day 7**: Backend publishes EvidenceContract → AI A-1 unblocked (Days 6-7).
5. **Day 9**: AI publishes AnswerContract → Backend R-3 integration complete; Data E-2 can run.

### 6.2 Blocking Resolution

| Blocker | Caused By | Resolution | Escalation |
| --- | --- | --- | --- |
| T-1 blocked by D-6 | Trees not persisted | D-6 completes Day 5; T-1 starts Day 6 | If D-6 slips: extend timeline or T-1 uses mock trees |
| A-1 blocked by R-2 | Evidence format undefined | R-2 publishes Day 7; A-1 starts Day 6-7 | If R-2 slips: AI codes against draft contract |
| E-2 blocked by R-3+A-3 | Full pipeline not ready | R-3 (Day 8) + A-3 (Day 9) ready; E-2 starts Day 10 | If either slips: run E-2 with partial pipeline or mock modules |

---

## 7. File Ownership & Merge Points

### 7.1 Exclusive File Ownership (No Merge Conflicts)

| File | Owner | Notes |
| --- | --- | --- |
| `src/pdf_parser.py` | Data | No shared ownership |
| `src/data_processor.py` | Data | No shared ownership |
| `src/tree_search.py` | Backend | No shared ownership |
| `src/orchestrator.py` | Backend | No shared ownership |
| `src/answer_generator.py` | AI | No shared ownership |
| `tests/` | By lane | Each lane owns its tests |
| `src/models/` | Shared | D-1 creates; others read only |
| `src/config.py` | Shared | D-1 creates; all extend config file, not code |
| `config/thresholds.yaml` | Shared | Central config; all read; can be extended by lane configs |
| `docs/` | Shared | System-level; orchestrator merges lane docs |

### 7.2 Merge Strategy

- **Per-lane branches**: `lane/data`, `lane/backend`, `lane/ai` (git worktrees or branches).
- **Fan-in merge**: Orchestrator cherry-picks or rebases each lane onto `main` or staging branch at end of Phase 5.
- **Conflict resolution**: Minimal expected; each lane has exclusive file ownership. Only `config/` and `docs/` shared; managed centrally.

---

## 8. Verification & Quality Gates

### 8.1 Per-Lane Verification (Before Handoff)

Each lane runs its own local verification loop before reporting done:

```
✓ Unit tests pass: pytest tests/unit/lane_name/ -v
✓ Integration tests pass: pytest tests/integration/lane_name/ -v
✓ Coverage >= 80%: pytest --cov=src/lane_name
✓ No secrets in code: grep -r "SECRET|KEY|TOKEN|PASSWORD" src/ (excluding config/)
✓ Modules import cleanly: python -c "from src.module import ..."
✓ Code style: black, flake8 (if configured)
```

---

### 8.2 Integrated Verification (After Fan-In)

Orchestrator runs full verification on merged code:

```
✓ Full unit tests pass: pytest tests/unit/ -v
✓ Full integration tests pass: pytest tests/integration/ -v
✓ E2E test runs: pytest tests/e2e/ (or scripts/run_e2e.py)
✓ Evaluation completes: scripts/run_evaluation.py (produces output/evaluation_report.json)
✓ Build succeeds: no import errors, no missing dependencies
✓ Docs are readable: all .md files parse; no broken links
```

---

### 8.3 Post-Merge Quality Gates (Before Sign-Off)

1. **@code-reviewer**: Review integrated change for correctness, security (OWASP), alignment with DESIGN.md.
2. **@verification-evaluator**: Score against acceptance rubric (target >= 7.0/10).
3. **@observability-engineer**: Add telemetry (logs + correlation IDs, metrics, traces, health checks, alerts).

---

## 9. Risk Mitigation & Contingency

### 9.1 High-Risk Lanes

| Lane | Risk | Mitigation | Contingency |
| --- | --- | --- | --- |
| Data (D-3, D-5) | PDF parsing quality may be poor on Hitachi corpus | Run parser on sample PDF by Day 4.5; inspect manually | Fallback to page-level nodes (no tree hierarchy) |
| Backend (T-1 scoring) | LLM judgment calls may timeout or be expensive | Cache LM judgment; set 5s timeout per call | Use deterministic heuristics only (heading + tag match) |
| AI (A-1, A-3) | LLM response may not be deterministic (even with temperature=0) | Run baseline 3x; report mean ± std | Accept variance; document in evaluation memo |

### 9.2 Timeline Contingency

If a lane slips by 1 day:
- **Data slips (D-6)**: T-1 starts Day 7 instead of 6; overall delay 1 day. Use mock trees for T-1 unit tests in parallel.
- **Backend slips (R-3)**: E-2 pushed to Day 11; overall delay 1 day. Run E-1 harness with mock orchestrator in parallel.
- **AI slips (A-3)**: E-2 pushed to Day 11; overall delay 1 day. Run orchestrator with mock answer generator in parallel.
- **Evaluation slips (E-2)**: Non-critical; doesn't block hardening/docs. Accept delay into Day 12.

---

## 10. Specialist Agent Dispatch Orders

### Dispatch 1: @data-engineer (Tasks DA-1 through DA-5)

**Task IDs**: D-3, D-4, D-5, D-6, E-1, E-2, E-3  
**Start condition**: Shared foundation (D-1, D-2) complete  
**Unblocking condition**: Publish TreeSchema contract on Day ~5  
**Timeline**: Days 3-11  
**Key deliverables**:
- PDF parser with heading detection and fallback rules (Task D-3)
- Hierarchical tree construction and validation (Tasks D-4, D-5)
- JSONL persistence + index for fast lookup (Task D-6)
- Evaluation harness + baseline run (Tasks E-1, E-2, E-3)

**Blocking dependencies resolved by**: Shared (D-1, D-2)

---

### Dispatch 2: @backend-engineer (Tasks BE-1 through BE-10)

**Task IDs**: T-1, T-2, R-1, R-2, R-3, O-1, O-2, O-3  
**Start condition**: Shared foundation (D-1, D-2) complete; some tasks (R-1) unblocked immediately  
**Unblocking condition**: 
- Publish QuestionAnalysisContract on Day ~3 (R-1 output)
- Publish TreeSearchContract on Day ~7 (T-1 output)
- Publish EvidenceContract on Day ~7 (R-2 output)

**Timeline**: Days 3-12  
**Key deliverables**:
- Question analyzer with keyword + answer type extraction (Task R-1)
- BFS tree search with weighted candidate scoring (Tasks T-1, T-2)
- Evidence assembly with context bounding (Task R-2)
- Orchestrator integrating all retrieval stages (Task R-3)
- Error handling and observability (Tasks O-1, O-2, O-3)

**Blocking dependencies resolved by**: Shared (D-1, D-2); Data (D-6 for T-1 onwards)

---

### Dispatch 3: @ai-engineer (Tasks AI-1 through AI-4)

**Task IDs**: A-1, A-2, A-3  
**Start condition**: Shared foundation (D-1, D-2) complete; unblocked by EvidenceContract from Backend  
**Unblocking condition**: Publish AnswerContract on Day ~9 (A-3 output)  
**Timeline**: Days 6-10  
**Key deliverables**:
- LLM-based answer generation grounded in evidence (Task A-1)
- Constraint enforcement to prevent hallucinations (Task A-2)
- Confidence scoring reflecting retrieval quality + answer coherence (Task A-3)

**Blocking dependencies resolved by**: Shared (D-1, D-2); Backend (R-2 EvidenceContract)

---

## 11. Synchronization Checkpoints

| Checkpoint | Date | Participants | Check |
| --- | --- | --- | --- |
| **Foundation Complete** | Day 2 (EOD) | Orchestrator | D-1, D-2 done; all lanes unblocked |
| **Data M2 Milestone** | Day 5 (EOD) | Data + Orchestrator | PDF parsing, tree building, persistence done; TreeSchema published |
| **Backend R-1 Complete** | Day 4 (EOD) | Backend + Orchestrator | Question analyzer done; QuestionAnalysisContract published |
| **Backend T-1 Start** | Day 6 (start) | Backend + Data | TreeSchema available; T-1 unblocked; tree store accessible |
| **Backend T-1 Complete** | Day 7 (EOD) | Backend + Orchestrator | Tree search done; TreeSearchContract published |
| **AI A-1 Start** | Day 6-7 (start) | AI + Backend | EvidenceContract available (R-2 design); A-1 unblocked |
| **Backend R-3 Complete** | Day 8 (EOD) | Backend + Orchestrator | Orchestrator integrating all modules |
| **AI A-3 Complete** | Day 9 (EOD) | AI + Orchestrator | Answer generator complete; AnswerContract published |
| **Data E-2 Start** | Day 10 (start) | Data + Backend + AI | Full pipeline (R-3 + A-3) ready; evaluation runs |
| **Integrated Verification** | Day 12 (EOD) | All lanes + Orchestrator | E2E tests pass; build clean; docs complete |
| **Code Review Gate** | Day 12-13 | Code Reviewer | Review for correctness, security, alignment |
| **Acceptance Rubric** | Day 13 | Verification Evaluator | Score >= 7.0/10 |

---

## 12. Handoff & Sign-Off

### 12.1 Lane Completion Status

After each specialist agent completes its lane, it reports:

```
LANE COMPLETION REPORT: [Lane Name]
===========================================

Status: ✅ COMPLETE | ❌ INCOMPLETE | ⚠️ PARTIAL

Tasks Completed:
- [Task 1]: ✅ Done (tests pass, contracts published, docs updated)
- [Task 2]: ✅ Done
- ...

Metrics:
- Unit test coverage: X%
- Integration tests passing: Y/Z
- E2E (lane-scoped): ✅ Pass
- Code style/linting: ✅ Clean
- No secrets/PII in logs: ✅ Verified
- Module docs complete: ✅ Yes

Dependencies & Blocking:
- Upstream complete: [List of upstream lanes/tasks needed]
- Downstream unblocked: [Lanes/tasks that can now start]
- Contracts published: [List with publication date]

Known Issues:
- [If any]

Next Steps:
- Ready for merge into shared workspace
- Ready for integrated verification
- Hand off to orchestrator for fan-in
```

### 12.2 Orchestrator Merge & Verification

After all lanes report complete:

1. **Merge branches**: Cherry-pick or rebase each lane branch onto `main`.
2. **Resolve conflicts**: Minimal expected; orchestrator manages `config/` and `docs/`.
3. **Run integrated tests**: Full test suite passes.
4. **Code review**: @code-reviewer reviews merged change.
5. **Rubric scoring**: @verification-evaluator scores against acceptance rubric.
6. **Observability pass**: @observability-engineer adds telemetry if needed.
7. **Sign-off**: All gates pass; implementation complete.

---

## 13. Success Criteria (Overall)

✅ Implementation is **PASS** when:

1. **All contracts written** (4 contracts in `gan-harness/contracts/`) before any code.
2. **All unit tests pass** (pytest tests/unit/ > 80% coverage of core modules).
3. **All integration tests pass** (at least 1 per major workflow).
4. **E2E pipeline runs** without crashes.
5. **Evaluation baseline completes**:
   - Grounding >= 0.70 (or documented blockers)
   - Evidence coverage = 1.00
   - p95 latency <= 12s
6. **All thresholds externalized** in config/thresholds.yaml.
7. **Logs are clean** (no secrets/PII; correlation IDs present).
8. **Documentation complete**:
   - System-level docs (6 files) complete and accurate.
   - Module-level docs (6 files) follow 14-section format.
9. **No unhandled exceptions** in any module.
10. **Code review passes** (correctness, security, alignment).
11. **Rubric score >= 7.0/10** (weighted across correctness, retrieval quality, performance, observability, config, docs).

---

## 14. Timeline Summary

| Phase | Days | Activity | Owner |
| --- | --- | --- | --- |
| **Phase 1** | 1-2 | Shared foundation (D-1, D-2) | Orchestrator |
| **Phase 2** | 3-5 | Data (D-3→D-6) + Backend R-1 | Data + Backend (parallel) |
| **Phase 3** | 6-7 | Backend T-1→R-2 + AI A-1 | Backend + AI (parallel) |
| **Phase 4** | 8-9 | Backend R-3 + AI A-2→A-3 | Backend + AI (parallel) |
| **Phase 5** | 10-11 | Data E-1→E-3; Backend O-1→O-3 | Data + Backend (parallel) |
| **Phase 6** | 12-13 | Integration, verification, docs, code review | All + Orchestrator |

**Total**: 13 days (vs. 13 sequential planned in IMPLEMENTATIONPLAN; parallelization saves ~1-2 days in theory; gains from true concurrent work after Day 5).

---

## 15. Configuration & Environment

### 15.1 Shared Config

All lanes read from `config/thresholds.yaml` (created by D-1) and `src/config.py`.

**Environment variables** (for testing/override):
```
VECTORLESS_RAG_ENV=dev|prod|test
VECTORLESS_RAG_LLM_MODEL=gpt-4|local-llama|...
VECTORLESS_RAG_LOG_LEVEL=DEBUG|INFO|WARNING
VECTORLESS_RAG_CACHE_LM_JUDGMENT=true|false
```

### 15.2 Local Workspace Setup

```
vectorless-rag/
├── src/               (created by all lanes)
├── tests/             (created by all lanes)
├── config/            (created by Shared D-1)
├── data/              (created by Data)
├── docs/              (updated by Shared Doc-1)
├── output/            (evaluation results by Data E-2)
├── gan-harness/
│   ├── contracts/     (4 contract files in this dispatch)
│   ├── feedback/      (agent feedback; optional)
│   └── ...
├── requirements.txt   (updated with dependencies)
└── README.md          (updated with POC overview)
```

### 15.3 Dependencies

Created by shared lane (D-1); extended by each lane:

```
# requirements.txt
PyPDF2>=3.0.0          # PDF parsing
pydantic>=2.0.0        # Data validation
pytest>=7.0.0          # Testing
openai>=1.0.0          # OpenAI LLM (or local equivalent)
pyyaml>=6.0            # YAML config
python-dotenv>=1.0.0   # Env vars
```

---

**END OF DISPATCH PLAN**

Next step: Dispatch the three specialist agents (`@data-engineer`, `@backend-engineer`, `@ai-engineer`) to execute in parallel, starting immediately.
