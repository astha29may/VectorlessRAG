# TreeSearchContract

**Status**: Active  
**Version**: 1.0  
**Published by**: Backend Lane (Task T-1: Tree Search)  
**Consumed by**: Backend Lane (Task R-2: Evidence Assembler), AI Lane (Task A-1: Answer Generator)  
**Blocking**: Task R-2, Task A-1

---

## 1. Summary

The TreeSearchContract defines the input query and output result schema for tree-based retrieval. This contract bridges the Question Analyzer (which produces AnalyzedQuestion) and the Evidence Assembler (which consumes TreeSearchResult to compose evidence bundles). Tree search implements BFS-based traversal with weighted scoring and candidate reranking.

---

## 2. TreeSearchQuery (Input)

Represents a query to the tree search engine.

### 2.1 JSON Schema

```json
{
  "query_id": "string (UUID, typically same as question_id)",
  "question": "string (the original question text)",
  "keywords": ["string"] (primary keywords from question analysis),
  "tag_filters": ["string"] (optional document/section tags to filter on)",
  "document_ids": ["string"] (optional document ID pre-filter; if empty, search all)",
  "max_depth": "integer (max tree depth to traverse; default 3)",
  "max_candidates": "integer (max candidate nodes to return; default 20)",
  "scoring_weights": {
    "heading_match": "float (default 0.4)",
    "tag_match": "float (default 0.3)",
    "lm_judgment": "float (default 0.3)"
  },
  "timestamp": "ISO8601 string"
}
```

### 2.2 Constraints

- `query_id` must be unique.
- `question` must be non-empty.
- `keywords` must have >= 1 element.
- `tag_filters` can be empty (searches all tags).
- `document_ids` can be empty (searches all documents); if provided, must reference documents in corpus.
- `max_depth` must be in [1, 3] (configurable; see `config/thresholds.yaml`).
- `max_candidates` must be in [1, 50].
- Scoring weights must sum to 1.0 (or within ±0.01 tolerance for floating-point).

### 2.3 Example

```json
{
  "query_id": "q-001",
  "question": "How do I install the Hitachi XYZ product?",
  "keywords": ["install", "hitachi", "xyz"],
  "tag_filters": ["installation", "product-xyz"],
  "document_ids": null,
  "max_depth": 3,
  "max_candidates": 20,
  "scoring_weights": {
    "heading_match": 0.4,
    "tag_match": 0.3,
    "lm_judgment": 0.3
  },
  "timestamp": "2025-01-15T10:35:00Z"
}
```

---

## 3. TreeSearchResult (Output)

Represents the ranked set of candidate nodes retrieved from the tree search.

### 3.1 JSON Schema

```json
{
  "query_id": "string (matches input query_id)",
  "candidate_nodes": [
    {
      "node_id": "string (TreeNode.node_id from TreeSchema)",
      "document_id": "string",
      "heading": "string",
      "level": "integer",
      "parent_node_id": "string | null",
      "summary": "string",
      "rank": "integer (1-based rank, 1 = highest relevance)",
      "relevance_score": "float (0.0-1.0; combined weighted score)",
      "score_breakdown": {
        "heading_match_score": "float",
        "tag_match_score": "float",
        "lm_judgment_score": "float"
      }
    }
  ],
  "total_candidates_evaluated": "integer (total nodes considered before filtering)",
  "search_latency_ms": "float",
  "timestamp": "ISO8601 string"
}
```

### 3.2 Constraints

- `candidate_nodes` must be sorted by `relevance_score` descending (highest first).
- `relevance_score` must be in [0.0, 1.0].
- `rank` must be 1-based (1 = top candidate).
- Length of `candidate_nodes` must be <= `max_candidates` from input query.
- `score_breakdown` must sum to `relevance_score` (within ±0.01 floating-point tolerance).
- `search_latency_ms` is wall-clock time for BFS traversal + scoring + reranking (typically 100-500ms).

### 3.3 Example

```json
{
  "query_id": "q-001",
  "candidate_nodes": [
    {
      "node_id": "doc-001:node_1_0",
      "document_id": "doc-001",
      "heading": "Chapter 1: Getting Started",
      "level": 1,
      "parent_node_id": "doc-001:node_0_0",
      "summary": "To get started with your Hitachi device, first unbox it...",
      "rank": 1,
      "relevance_score": 0.88,
      "score_breakdown": {
        "heading_match_score": 0.35,
        "tag_match_score": 0.30,
        "lm_judgment_score": 0.23
      }
    },
    {
      "node_id": "doc-001:node_2_2",
      "document_id": "doc-001",
      "heading": "Hardware Setup",
      "level": 2,
      "parent_node_id": "doc-001:node_1_1",
      "summary": "Before installation, ensure the following hardware components are available...",
      "rank": 2,
      "relevance_score": 0.76,
      "score_breakdown": {
        "heading_match_score": 0.25,
        "tag_match_score": 0.28,
        "lm_judgment_score": 0.23
      }
    }
  ],
  "total_candidates_evaluated": 47,
  "search_latency_ms": 234.5,
  "timestamp": "2025-01-15T10:35:00Z"
}
```

---

## 4. Scoring Function

Tree search scores each candidate node using a weighted combination of three signals:

### 4.1 Heading Match Score
- **Calculation**: Proportion of query keywords matching in the node's heading (and its ancestors' headings).
- **Range**: [0.0, 1.0]
- **Logic**: 
  ```
  matching_keywords = len([kw for kw in query.keywords if kw in node.heading or kw in ancestor_headings])
  heading_match_score = matching_keywords / len(query.keywords)
  ```

### 4.2 Tag Match Score
- **Calculation**: Proportion of query tag filters matching the document tags.
- **Range**: [0.0, 1.0]
- **Logic**:
  ```
  if not query.tag_filters:
    tag_match_score = 0.5  # neutral score if no filters
  else:
    matching_tags = len([tag for tag in query.tag_filters if tag in document.tags])
    tag_match_score = matching_tags / len(query.tag_filters)
  ```

### 4.3 LM Judgment Score
- **Calculation**: LLM-based relevance judgment of node content to the query.
- **Range**: [0.0, 1.0]
- **Logic**:
  ```
  prompt = f"How relevant is the following text to the question '{query.question}'? (0-100)"
  prompt += f"\nText: {node.summary}"
  lm_score = llm_call(prompt) / 100.0
  ```
- **Implementation**:
  - Temperature = 0 (deterministic).
  - LLM call is synchronous; timeout after 5s (fallback to 0.5 if timeout).
  - Result is cached per (node_id, question_hash) to avoid duplicate calls.

### 4.4 Combined Score
```
relevance_score = (heading_match_score * w_heading) 
                + (tag_match_score * w_tag) 
                + (lm_judgment_score * w_lm)

where w_heading + w_tag + w_lm = 1.0
```

---

## 5. BFS Traversal Algorithm

### 5.1 Pseudocode

```
Input: query (TreeSearchQuery), document tree(s)
Output: candidate_nodes (sorted by relevance)

1. Initialize: candidates = [], visited = set()
2. Filter documents by query.document_ids (if provided)
3. For each document in filtered set:
   a. Start queue = [document_root_node]
   b. While queue not empty and depth < query.max_depth:
      i. node = queue.pop(0)  // BFS
      ii. Compute score = heading_match + tag_match + lm_judgment
      iii. candidates.append((node, score))
      iv. visited.add(node.node_id)
      v. For each child in node.children (not in visited):
          queue.append(child)
4. Sort candidates by score (descending)
5. Return top query.max_candidates

Performance: O(n) where n = total nodes across all documents (BFS visits each node once)
Latency: typically 100-500ms for corpus of ~200 nodes
```

---

## 6. Reranking (Optional)

After BFS and initial scoring, an optional reranking pass can improve results:

- **Sibling coherence**: Boost score if sibling nodes are also highly relevant (contextual coherence).
- **Parent-child proximity**: Boost score if parent and child are both relevant (topical consistency).
- **Diversity**: If top 3 candidates are from same document section, lower score of 3rd to promote diversity.

**POC status**: Reranking is optional; implement if time permits. Base scoring (Section 4.4) is sufficient for acceptance criteria.

---

## 7. Serialization

TreeSearchResult is typically returned in-memory (passed to Evidence Assembler), but can be logged for debugging.

### 7.1 JSON Storage (Optional Debug Log)

`data/search_results.jsonl`:

```jsonl
{"query_id":"q-001","candidate_nodes":[{"node_id":"doc-001:node_1_0","document_id":"doc-001","heading":"Chapter 1: Getting Started","level":1,"parent_node_id":"doc-001:node_0_0","summary":"To get started...","rank":1,"relevance_score":0.88,"score_breakdown":{"heading_match_score":0.35,"tag_match_score":0.30,"lm_judgment_score":0.23}}],"total_candidates_evaluated":47,"search_latency_ms":234.5,"timestamp":"2025-01-15T10:35:00Z"}
```

---

## 8. API Contract (Tree Search Module Input/Output)

### 8.1 Function Signature

```python
def search_tree(query: TreeSearchQuery, tree_store: TreeStore, config: Config) -> TreeSearchResult:
    """
    Perform BFS-based tree search with weighted candidate scoring.
    
    Args:
        query: TreeSearchQuery with keywords, filters, max_depth, max_candidates.
        tree_store: Loaded tree data (TreeNode JSONL + index).
        config: Config with scoring weights and thresholds.
    
    Returns:
        TreeSearchResult with ranked candidate nodes.
    
    Raises:
        ValueError: If query is invalid (e.g., max_candidates > 50).
        TimeoutError: If LLM judgment calls exceed total 5s timeout.
    """
    pass
```

### 8.2 Error Handling

- **Invalid query**: Raise ValueError with clear message; log error.
- **Missing documents**: If requested document_ids don't exist, raise ValueError; don't silently fail.
- **LLM timeout**: Log warning; use fallback score (0.5 for that node); continue search.
- **Empty result**: Return empty `candidate_nodes` list (not an error); caller (Evidence Assembler) handles gracefully.

---

## 9. Acceptance Criteria (for Backend Lane Task T-1)

- [ ] BFS traversal implemented; visits each node exactly once.
- [ ] Heading match score computed correctly for single and multi-keyword queries.
- [ ] Tag match score handles empty tag filters (neutral score 0.5).
- [ ] LM judgment score produced for each node; cached to avoid duplicate LLM calls.
- [ ] Relevance score = weighted sum of three components (weights configurable).
- [ ] Candidates sorted by relevance score (descending).
- [ ] Total candidates evaluated >= candidates returned (unless corpus smaller).
- [ ] Search latency measured and logged; typically < 500ms for full corpus.
- [ ] Unit tests cover: single-keyword query, multi-keyword query, tag filtering, document filtering, depth limiting, candidate capping.
- [ ] Integration test: search for sample question; retrieve >= 2 candidates; scores are plausible.

---

## 10. Notes for Consumers

- **Evidence Assembler (Task R-2)**: Use only the `candidate_nodes` field (top N ranked nodes) as input to evidence composition; ignore `score_breakdown` details.
- **Logging**: Include `query_id`, `total_candidates_evaluated`, `search_latency_ms` in trace output.
- **Configuration**: Scoring weights and max_depth are externalized in `config/thresholds.yaml`; allow runtime override.

---

## 11. Future Extensions (Not Blocking POC)

- **Semantic similarity**: Add optional embedding-based scoring component.
- **Async LLM calls**: Batch LM judgment calls for faster scoring.
- **Adaptive depth**: Dynamically adjust max_depth based on candidate density.
- **Negative filtering**: Explicitly exclude nodes with excluded keywords (from question analysis).
