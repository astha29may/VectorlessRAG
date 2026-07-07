# TreeSchema Contract

**Status**: Active  
**Version**: 1.0  
**Published by**: Data Lane (Task D-6: Persistence Layer)  
**Consumed by**: Backend Lane (Task T-1: Tree Search), AI Lane (Task A-1: Answer Generator)  
**Blocking**: Task T-1, Task A-1

---

## 1. Summary

The TreeSchema contract defines the persistent structure for hierarchical document trees and retrieval traces. This is the data contract between the Data lane (which builds and persists trees) and the Backend/AI lanes (which search and answer questions using those trees).

---

## 2. TreeNode Entity

Represents a single node in the document tree hierarchy.

### 2.1 JSON Schema

```json
{
  "node_id": "string (required, unique within document)",
  "document_id": "string (required, references Document.document_id)",
  "parent_node_id": "string | null (null for document root)",
  "level": "integer (0 = document root, 1 = top-level section, etc.)",
  "heading": "string (required, node title/section heading)",
  "content_ref": {
    "page": "integer (0-indexed page number in PDF)",
    "offset": "integer (character offset in page text, optional)"
  },
  "summary": "string (first N words of node content; deterministically generated)",
  "content_length": "integer (byte count of full content for this node)"
}
```

### 2.2 Constraints

- `node_id` must be unique across all nodes for a given `document_id`.
- `node_id` format: `{document_id}:node_{level}_{sequence}` (e.g., `doc-001:node_2_003`).
- `parent_node_id` must exist in the same document tree (no orphaned nodes).
- No circular parent-child links.
- `level` must be consistent with tree depth (root = 0, children of root = 1, etc.).
- `level` must be >= 0 and <= 3 (configurable max depth; see `config/thresholds.yaml`).
- `heading` must be non-empty (required for search).
- `summary` is deterministically generated: first 150 characters of node content, normalized whitespace.

### 2.3 Serialization

Trees are persisted as JSONL (one TreeNode per line) to `data/trees/{document_id}.jsonl`.

```jsonl
{"node_id":"doc-001:node_0_0","document_id":"doc-001","parent_node_id":null,"level":0,"heading":"Product Overview Manual","content_ref":{"page":0,"offset":0},"summary":"This document describes the Hitachi XYZ product line...","content_length":45230}
{"node_id":"doc-001:node_1_0","document_id":"doc-001","parent_node_id":"doc-001:node_0_0","level":1,"heading":"Chapter 1: Getting Started","content_ref":{"page":2,"offset":150},"summary":"To get started with your Hitachi device, first unbox it...","content_length":3450}
```

---

## 3. Document Entity

Represents metadata for a single document.

### 3.1 JSON Schema

```json
{
  "document_id": "string (required, unique)",
  "title": "string (required)",
  "source_path": "string (path to original PDF file)",
  "category": "string (e.g., 'Manual', 'FAQ', 'Product', 'Drawing')",
  "doc_type": "string (e.g., 'technical_manual', 'faq', 'product_brochure')",
  "language": "string (e.g., 'en', 'ja')",
  "tags": ["string"] (e.g., ['product-xyz', 'safety', 'installation']),
  "page_count": "integer",
  "extraction_metadata": {
    "extracted_at": "ISO8601 timestamp",
    "parser_version": "string",
    "heading_count": "integer (for quality assessment)",
    "avg_tree_depth": "float"
  }
}
```

### 3.2 Serialization

Document metadata is persisted to `data/documents.jsonl`.

```jsonl
{"document_id":"doc-001","title":"Product XYZ Installation Manual","source_path":"data/raw_pdfs/hitachi/product_xyz_manual.pdf","category":"Manual","doc_type":"technical_manual","language":"en","tags":["product-xyz","installation","troubleshooting"],"page_count":156,"extraction_metadata":{"extracted_at":"2025-01-15T10:30:00Z","parser_version":"0.1.0","heading_count":42,"avg_tree_depth":2.3}}
```

---

## 4. RetrievalTrace Entity

Represents the search history for a single question (used for evaluation and debugging).

### 4.1 JSON Schema

```json
{
  "trace_id": "string (UUID, required)",
  "question": "string (the question asked)",
  "question_id": "string (reference to evaluation question, if applicable)",
  "timestamp": "ISO8601 string",
  "candidate_node_ids": ["string"] (all nodes considered during search),
  "candidate_scores": {
    "node_id": "float (relevance score 0.0-1.0)"
  },
  "selected_node_ids": ["string"] (nodes used for answer generation, ordered by rank),
  "search_latency_ms": "float",
  "answer_text": "string (final answer, if generated)",
  "answer_latency_ms": "float",
  "confidence_score": "float (0.0-1.0)",
  "evidence_node_count": "integer"
}
```

### 4.2 Serialization

Retrieval traces are appended to `data/traces.jsonl` (one trace per line).

```jsonl
{"trace_id":"550e8400-e29b-41d4-a716-446655440000","question":"How do I install the Hitachi XYZ?","question_id":"eval-001","timestamp":"2025-01-15T10:35:00Z","candidate_node_ids":["doc-001:node_1_0","doc-001:node_1_1","doc-002:node_1_2"],"candidate_scores":{"doc-001:node_1_0":0.92,"doc-001:node_1_1":0.87,"doc-002:node_1_2":0.45},"selected_node_ids":["doc-001:node_1_0","doc-001:node_1_1"],"search_latency_ms":215.4,"answer_text":"Based on the documentation: To install the Hitachi XYZ...","answer_latency_ms":2340.1,"confidence_score":0.85,"evidence_node_count":2}
```

---

## 5. Index Schema

An in-memory or CSV-based index is built from the TreeNode JSONL for fast lookup.

### 5.1 CSV Index Format

`data/index.csv`:

```csv
node_id,document_id,level,heading,source_file
doc-001:node_0_0,doc-001,0,Product Overview Manual,data/trees/doc-001.jsonl
doc-001:node_1_0,doc-001,1,Chapter 1: Getting Started,data/trees/doc-001.jsonl
doc-002:node_1_2,doc-002,1,FAQ: Installation,data/trees/doc-002.jsonl
```

### 5.2 Lookup Performance

- Index lookup by `node_id`: O(1) with dict; O(log n) with CSV scan.
- Index lookup by `document_id`: O(n) with full table scan; optional secondary index for production.

---

## 6. Backward Compatibility

- Schema version is stored in `data/schema_version.txt` and checked at load time.
- Changes to node_id format, parent-child constraints, or level semantics require version bump and migration script.
- Current version: **1.0**

---

## 7. Acceptance Criteria (for Data Lane Task D-6)

- [ ] TreeNode JSONL files created for all documents in test corpus.
- [ ] All nodes serialize/deserialize without loss of data.
- [ ] Parent-child links are consistent (no orphans, no cycles).
- [ ] Index built and lookup tested (select by node_id, by document_id).
- [ ] Document metadata persisted to `documents.jsonl`.
- [ ] RetrievalTrace appended to `traces.jsonl` during integration test.
- [ ] Load time for full corpus < 5s (local SSD).

---

## 8. Files Published by This Contract

- `data/trees/{document_id}.jsonl` — one file per document
- `data/documents.jsonl` — all document metadata
- `data/index.csv` — lookup index
- `data/traces.jsonl` — append-only trace log (created as pipeline runs)

---

## 9. Example Tree Structure (from Sample PDF)

```
Document: doc-001 (Product XYZ Manual)
├── node_0_0 (level 0) [root]
│   └── heading: "Product XYZ Installation Manual"
│
├── node_1_0 (level 1) [section]
│   └── heading: "Chapter 1: Getting Started"
│   ├── node_2_0 (level 2) [subsection]
│   │   └── heading: "What is the Hitachi XYZ?"
│   └── node_2_1 (level 2) [subsection]
│       └── heading: "System Requirements"
│
└── node_1_1 (level 1) [section]
    └── heading: "Chapter 2: Installation"
    ├── node_2_2 (level 2) [subsection]
    │   └── heading: "Hardware Setup"
    └── node_2_3 (level 2) [subsection]
        └── heading: "Software Installation"
```

---

## 10. Notes for Consumers (Backend & AI Lanes)

- TreeNode entities are immutable after persistence. Do not modify trees at runtime.
- Tree search should use the index for fast node lookup, not linear scan.
- RetrievalTrace is appended during question answering; use correlation ID to match traces to API responses.
- Timestamps in traces are critical for evaluation scoring; ensure clock sync across lanes.
