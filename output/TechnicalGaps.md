# Technical Gaps — Vectorless RAG POC

| # | Gap | Impact | Minimal info needed to close | Owner | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Canonical evaluation question set for Hitachi corpus is not finalized | Without a baseline set, retrieval-grounding trend can drift across runs | Assumed POC baseline: 20 representative questions (8 manuals, 5 FAQ, 4 product brochures, 3 drawings) with expected doc/section anchors; refine later | Product owner | Assumed Closed (POC) |
| 2 | Tree extraction rules for scanned or weakly structured PDFs are not defined | Retrieval quality may degrade on subset of files | Assumed POC parsing policy: heading regex + font/number cues; fallback to page-level nodes when structure is weak; OCR deferred unless failure rate exceeds threshold | Data/AI owner | Assumed Closed (POC) |
| 3 | Target runtime mode (local-only vs Azure-hosted) not approved | Infra scope ambiguity for planner | Decision provided: local runtime for this POC iteration | Stakeholder | Closed |
| 4 | Acceptance threshold values are not set (grounding %, latency target) | POC completion criteria remain subjective | Assumed configurable defaults: retrieval-grounding >= 0.70, evidence-trace coverage = 1.00, p95 end-to-end latency <= 12s on local environment | Stakeholder | Assumed Closed (POC) |
| 5 | Data retention and sanitization policy for raw technical PDFs not documented | Governance ambiguity for stored artifacts and traces | Retention period and allowed telemetry content policy | Security owner | Open |

## Notes
- Gaps 1-4 are closed for this POC iteration using explicit assumptions and can be re-opened for production hardening.
- Gap 5 intentionally remains open per stakeholder direction.
- Acceptance thresholds are configurable in implementation and should be externalized in config.
