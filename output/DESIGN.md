# DESIGN — Vectorless RAG POC (Multi-PDF Technical QA)

> Derived from output/PROBLEMSTATEMENT.md. This design keeps the POC minimal, deterministic where possible, and explainable.

## 1. Summary
The solution is a document-centric Vectorless RAG POC for technical PDFs (Hitachi corpus) where retrieval is done by reasoning over a hierarchical document tree instead of vector similarity search. The pipeline has two major planes: offline preparation (raw file normalization, metadata/tag extraction, tree construction) and online QA (question analysis, tree navigation, evidence assembly, answer generation). The design prioritizes explainability (node-level evidence), low operational complexity (no vector DB), and direct comparison against chunk-and-embed RAG on a bounded question set.

## 2. High-Level Architecture
```mermaid
flowchart LR
  U[User Question] --> O[Orchestrator]
  O --> QA[Question Analyzer]
  QA --> TS[Tree Search Engine]
  TS --> TR[(Tree Store)]
  TS --> NS[(Node Store)]
  TS --> EV[Evidence Assembler]
  EV --> AG[Answer Generator]
  AG --> R[Response + Evidence Nodes]

  RF[Raw PDF Folders] --> DP[Data Processor and Tagger]
  DP --> TB[Tree Builder]
  TB --> TR
  TB --> NS
```

## 3. Checkpoint A: Architecture Summary (Approval)
Proposed architecture is a single-service logical design with explicit modules:
- Data Processor and Tagger: reads raw files and derives deterministic metadata/tags.
- Tree Builder: converts parsed content into hierarchical nodes and parent-child links.
- Tree Search Engine: performs structure-aware traversal and candidate scoring.
- Evidence Assembler: selects and formats supporting nodes.
- Answer Generator: produces answer constrained by selected evidence.
- Trace Layer: returns answer plus node IDs/titles used.

Approval question at Checkpoint A:
- Approve this minimal module decomposition for the POC (Yes/No).

## 4. Azure Service Mapping
This POC can run locally first. Azure mapping is provided for implementation-ready alignment.

| Capability | Azure service | Rationale | POC posture |
| --- | --- | --- | --- |
| Runtime API/orchestration | Azure Container Apps | Simple container hosting, easy scale-to-zero for POC | Optional |
| LLM inference | Azure OpenAI | Managed model endpoint for analysis/answer generation | Optional |
| Tree and node persistence | Azure SQL Database | Deterministic relational model for trees and node metadata | Optional |
| Raw document storage | Azure Blob Storage | Durable PDF/object storage with simple lifecycle | Optional |
| Secrets/config | Azure Key Vault + Managed Identity | No secrets in code, least-privilege access | Recommended |
| Telemetry | Application Insights + Azure Monitor | Request traces, latency, error visibility | Recommended |

## 5. Checkpoint B: Azure Mapping (Approval)
Default Azure recommendation for a cloud-hosted POC:
- Container Apps + Azure OpenAI + Azure SQL + Blob Storage + Key Vault + App Insights.

Approval question at Checkpoint B:
- Approve this Azure baseline, or keep POC local-only and defer cloud mapping.

## 6. Data Model and Integration Boundaries
### 6.1 Core contracts
- Document
  - document_id, title, source_path, category, doc_type, language, tags
- TreeNode
  - node_id, document_id, parent_node_id, level, heading, summary, content_ref
- RetrievalTrace
  - trace_id, question, candidate_node_ids, selected_node_ids, timestamp
- AnswerRecord
  - answer_id, question, answer_text, evidence_node_ids, confidence_note

### 6.2 Boundary rules
- Data Processor can read raw files and write Document metadata only.
- Tree Builder can read Document metadata/content and write TreeNode records only.
- Tree Search Engine can read TreeNode and write RetrievalTrace only.
- Answer Generator can read selected nodes and write AnswerRecord only.
- No module performs direct writes to another module's owned tables except through defined contracts.

### 6.3 Retrieval flow contract
1. Input: question text + optional document filters.
2. Output from Tree Search: ordered node_id list + short relevance rationale.
3. Output from Evidence Assembler: evidence bundle (node text snippets + headings).
4. Output from Answer Generator: answer_text + evidence_node_ids.

## 7. Retrieval and Reasoning Design
- Step 1: Question Analyzer derives intent keywords, expected answer type, and optional tag filters.
- Step 2: Tree Search traverses from document roots to candidate branches using heading/tag match and lightweight LLM judgment.
- Step 3: Candidate nodes are reranked by structural relevance (heading proximity, section depth, sibling coherence).
- Step 4: Evidence Assembler composes a bounded context package from top nodes.
- Step 5: Answer Generator returns grounded answer plus explicit evidence nodes.

Deterministic controls:
- Fixed max nodes per query.
- Fixed traversal depth limits.
- Stable tie-breakers by document_id/node_id.

## 8. Security and Governance
- Identity: Managed Identity for service-to-service auth in Azure mode.
- Secrets: Endpoint keys and config stored in Key Vault only.
- Data boundaries: raw files and parsed text remain in project-owned storage.
- Logging policy: no secrets/PII in logs; include correlation IDs.
- RBAC baseline:
  - Reader role for evaluation users.
  - Contributor role for POC operators.
  - Principle of least privilege for runtime identity.

## 9. Observability
- Structured logs:
  - question_received
  - tree_search_started/completed
  - evidence_selected
  - answer_emitted
- Metrics:
  - retrieval_latency_ms
  - answer_latency_ms
  - evidence_node_count
  - retrieval_hit_rate (expected doc/section matched)
- Traces:
  - one distributed trace per question with span per module.
- Dashboards:
  - latency percentile chart
  - success/failure trend
  - top unresolved question categories

## 10. Failure Modes and Recovery
| Failure mode | Symptom | Recovery |
| --- | --- | --- |
| Weak tree extraction | Missing/flat hierarchy | Re-parse with stricter heading rules, regenerate tree |
| Over-broad retrieval | Irrelevant sections selected | Tighten traversal depth and rerank weights |
| Under-retrieval | Partial answers | Expand candidate breadth by one level and rerun |
| LLM hallucination | Answer unsupported by evidence nodes | Enforce evidence-only answer template and fail closed |
| Metadata drift | Wrong category/tag filters | Recompute tags from source path/title and reindex |

## 11. Facts
- Problem scope is POC-only, non-production.
- Use case selected: multi-PDF technical QA on Hitachi corpus.
- Raw file processing and tagging are required in scope.
- Vector DB and embedding retrieval are intentionally excluded from the core path.
- Local corpus and synthetic starter dataset are available in workspace.

## 12. Assumptions
- PDFs contain enough structural signals (headings/sections) for tree construction.
- Question set is moderate and can be evaluated manually plus with simple checks.
- Runtime mode for this iteration is approved as local-only. Azure mapping is retained as a future option.
- Acceptance thresholds are assumed for POC and must remain configurable (not hardcoded).

## 13. Risks
- Some PDFs may be poorly structured, reducing tree quality.
- Limited benchmark size may overstate quality.
- LLM-based node scoring can vary across runs without strict controls.

## 14. Decisions Needing Approval
1. Runtime mode approved: local-only for this POC iteration.
2. Primary persistence: file-backed JSONL vs Azure SQL schema.
3. Baseline comparison depth: qualitative only vs adding lightweight quantitative scoring.
4. Acceptance threshold defaults approved for POC and configurable in settings: grounding >= 0.70, evidence trace coverage = 1.00, p95 latency <= 12s.

## 15. Checkpoint C: Final Design Sign-off
Sign-off criteria:
- Checkpoint A approved.
- Checkpoint B approved or explicitly deferred.
- Decisions in Section 14 recorded with owner.

Status: Completed for POC scope (local runtime, configurable thresholds, and explicit review findings captured).

## 16. Internal Review Loop and Quality Gate
### 16.1 Persona-Based Detailed Review Findings
| Persona | Severity | Finding | Impact | Resolution in this design |
| --- | --- | --- | --- | --- |
| Skeptical Critic | Medium | Acceptance thresholds were previously implicit and could be interpreted inconsistently. | Pass/fail decisions could drift across runs. | Threshold defaults are now explicit and configurable in Section 14. |
| Skeptical Critic | Medium | Evaluation set definition was not concrete enough for repeatability. | Comparisons could become anecdotal. | POC assumption for a canonical 20-question split is documented in TechnicalGaps with Assumed Closed status. |
| Azure Pragmatist | Low | Azure mapping exists although runtime is local for this iteration. | Potential confusion on immediate implementation scope. | Section 12 and Checkpoint C status now explicitly mark local runtime as approved for this iteration. |
| Security and Compliance Reviewer | Medium | Data retention policy for raw PDFs and traces is still not defined. | Governance ambiguity remains for auditability. | Kept as explicit open item in TechnicalGaps Gap 5; not blocking POC checkpoint completion. |
| Operability and Cost Reviewer | Low | No explicit note that thresholds should be externalized in config. | Hardcoding risk during implementation. | Design and TechnicalGaps now state thresholds must remain configurable and externalized. |

### 16.2 Persona Verdicts
| Persona | Verdict | Notes |
| --- | --- | --- |
| Skeptical Critic | Pass with conditions met | Repeatability concerns addressed for POC through explicit assumptions. |
| Azure Pragmatist | Pass | Local-first decision removes unnecessary cloud complexity for POC. |
| Security and Compliance Reviewer | Conditional pass | Gap 5 remains open intentionally; acceptable for POC, not for production. |
| Operability and Cost Reviewer | Pass | Minimal architecture and bounded evaluation approach are cost-aligned. |

### 16.3 Multi-Model Quality Rubric
| Criterion | Pass condition | Result |
| --- | --- | --- |
| Scope fidelity | Matches PROBLEMSTATEMENT constraints and in-scope items | Pass |
| Simplicity | Minimal components, no unnecessary infra | Pass |
| Explainability | Returns evidence node trace with answers | Pass |
| Security baseline | MI/Key Vault/RBAC/logging boundaries defined; known open governance gap tracked | Pass (POC) |
| Operability | Failure modes + observability defined + configurable thresholds | Pass |

### 16.4 Checkpoint Completion Record
- Checkpoint A: Completed (architecture summary accepted for POC scope).
- Checkpoint B: Deferred by design (local runtime approved; Azure mapping retained for later phase).
- Checkpoint C: Completed for POC scope with one acknowledged open governance gap (TechnicalGaps #5).

Overall gate: Pass (design review checkpoint completed for POC progression to implementation planning).




