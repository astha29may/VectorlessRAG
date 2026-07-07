# Tree Builder Module Documentation

**Module**: `src/tree_builder.py`  
**Task**: D-5 (Hierarchical Tree Construction)  
**Status**: Complete  
**Last Updated**: 2025-01-15

---

## 1. Summary

The Tree Builder module constructs hierarchical document trees from parsed PDF content. It transforms flat text with detected headings into a parent-child tree structure where each node represents a logical document section. Trees are validated for consistency (no cycles, all nodes have parents) and serialized to TreeNode entities consumed by the persistence layer.

---

## 2. Design of the Module

The module builds two types of trees depending on document structure:

```
IF heading_count >= 5:
  → Hierarchical tree: root → sections → subsections
    (multi-level, explicit parent-child links based on heading levels)
    
ELSE (heading_count < 5):
  → Page-level tree: root → pages (fallback)
    (deterministic, always works, lower retrieval precision)
```

**Key Design Decisions**:
- **Structure-aware**: Uses PDF heading hierarchy to infer tree levels
- **Fallback strategy**: Pages as last resort when structure weak
- **Deterministic**: Same PDF always produces same tree (no randomization)
- **Node naming**: node_ids include document_id and level for global uniqueness
- **Summary generation**: Deterministic (first N chars), not learned

---

## 3. Pre-requisites

**Python Packages**:
- `src.models` (TreeNode, Document, ExtractionMetadata)
- `src.pdf_parser` (ParsedPDF, Heading)
- Standard library: `dataclasses`, `logging`, `typing`

**Input Data**:
- `ParsedPDF` from `pdf_parser.extract_text()`
- `Document` entity from `metadata_extractor.extract()`
- Full document text (concatenated page contents)

**Configuration**:
- `MAX_TREE_DEPTH` (default: 3) — cap tree depth
- `MIN_NODE_WORDS` (default: 50) — minimum node content (future)
- `SUMMARY_LENGTH` (default: 150 chars) — summary truncation

---

## 4. End-to-End Flow

### Building a Tree

```python
from src.tree_builder import TreeBuilder
from src.pdf_parser import PDFParser
from src.data_processor import DataProcessor

# Step 1: Parse PDF
parser = PDFParser()
parsed_pdf = parser.extract_text("/path/to/document.pdf")

# Step 2: Extract metadata
processor = DataProcessor()
document = processor.process_pdf("/path/to/document.pdf")

# Step 3: Get full text
full_text = parsed_pdf.get_text()

# Step 4: Build tree
builder = TreeBuilder()
result = builder.build_tree(document, parsed_pdf, full_text)

# result.nodes = [TreeNode(...), TreeNode(...), ...]
# result.max_depth = 2
# result.node_count = 42
```

### Tree Structure Example

```
doc-001 (root, level 0)
├── node_1_0: Chapter 1: Getting Started (level 1)
│   ├── node_2_0: What is Hitachi XYZ? (level 2)
│   └── node_2_1: System Requirements (level 2)
├── node_1_1: Chapter 2: Installation (level 1)
│   ├── node_2_2: Hardware Setup (level 2)
│   └── node_2_3: Software Installation (level 2)
└── node_1_2: Chapter 3: Operations (level 1)
    ├── node_2_4: Configuration (level 2)
    └── node_2_5: Monitoring (level 2)
```

---

## 5. External Services & Configuration

**No external services** required. All tree construction is local and deterministic.

**Configuration** (in constants, can be externalized):
```python
MAX_TREE_DEPTH = 3  # Limit tree depth
MIN_NODE_WORDS = 50  # Minimum node content (future validation)
SUMMARY_LENGTH = 150  # Characters in node summary
```

---

## 6. Local Setup

```bash
# Verify imports
python -c "from src.tree_builder import TreeBuilder; print('OK')"

# Run unit tests
pytest tests/unit/test_tree_builder.py -v

# Integration test: build tree from sample PDF
pytest tests/integration/test_tree_builder_full.py -v
```

---

## 7. Cloud Setup

**Not applicable for POC**. Tree building runs locally.

For future Azure deployment:
- Run tree builder in Azure Batch
- Input: Document list from Blob Storage
- Output: TreeNode JSONL files → persisted to Blob Storage
- Index: CSV built and stored in Blob

---

## 8. Publish / Refresh Workflow

**Initial Publish** (after D-4, before D-6):
1. Receive list of Document entities from Data Processor
2. For each document:
   - Get ParsedPDF (re-parse or cached from D-3)
   - Call `build_tree(document, parsed_pdf, full_text)`
   - Output: List of TreeNode entities
3. Pass all TreeNode lists to Persistence Layer (D-6) for JSONL serialization

**Refresh** (when corpus updated):
1. Re-run tree builder on updated Document list
2. New nodes get new node_ids (based on document_id + sequence)
3. Persistence layer overwrites tree files
4. Index rebuilt by Index Builder

---

## 9. Code Structure

| File | Purpose | Key Classes |
|------|---------|---|
| `src/tree_builder.py` | Tree construction | `TreeBuilder`, `TreeBuildResult` |
| Related imports | PDF parsing | `ParsedPDF`, `Heading` (from pdf_parser) |
| Related imports | Metadata | `Document` (from models) |

**Key Methods**:
- `TreeBuilder.build_tree()` — Main entry point; delegates to hierarchical or page-level builder
- `TreeBuilder._build_hierarchical_tree()` — Constructs multi-level tree from headings
- `TreeBuilder._build_page_level_tree()` — Constructs single-level tree from pages (fallback)
- `TreeBuilder._infer_heading_level()` — Determines heading level from content
- `TreeBuilder._find_parent_node()` — Resolves parent-child relationships
- `TreeBuilder._generate_summary()` — Deterministic summary extraction

---

## 10. Operating Modes

**Hierarchical Mode** (heading_count >= 5):
- Input: Document + ParsedPDF with strong heading structure
- Output: Multi-level tree (up to 3 levels deep)
- Precision: Higher (structure preserved)
- Use case: Well-formatted PDFs (manuals, guides)

**Page-Level Mode** (heading_count < 5):
- Input: Document + ParsedPDF with weak structure
- Output: Flat tree (root + pages)
- Precision: Lower (no hierarchy)
- Use case: Unstructured PDFs, scans
- Automatic fallback: Triggered when heading_count < 5

---

## 11. Debugging Tips

**Issue: Tree has wrong structure**
- Check heading detection in `ParsedPDF.detected_headings`
- Verify heading levels are correct (should be 1, 2, 3, not arbitrary)
- Debug: Print `parsed_pdf.extract_headings()` before tree building

**Issue: Parent-child links incorrect**
- Check `_find_parent_node()` logic; currently uses simple heuristic (first recent node at level-1)
- For complex hierarchies, may need to track heading text patterns or depth hints

**Issue: Node summaries truncated or wrong**
- Check `SUMMARY_LENGTH` (default 150 chars)
- Verify `_generate_summary()` is normalizing whitespace correctly

**Observability**:
```python
import logging
logging.getLogger("src.tree_builder").setLevel(logging.DEBUG)
result = builder.build_tree(document, parsed_pdf, full_text)
# Logs: "Built hierarchical tree for doc-001: 42 nodes, max depth 2"
```

---

## 12. Incremental Refresh

**Not applicable** (non-pipeline module). Trees are rebuilt from scratch.

For persistent tree updates, see `src/persistence/documentation.md`.

---

## 13. When to Touch Which File

| Task | File to Edit | Note |
|------|---|---|
| Change tree depth limit | `tree_builder.py` line ~30 | MAX_TREE_DEPTH constant |
| Adjust heading level inference | `_infer_heading_level()` method | Logic for mapping heading → level |
| Fix parent-child resolution | `_find_parent_node()` method | May need smarter heuristic for complex docs |
| Change summary generation | `_generate_summary()` method | Or externalize to config |
| Add new heading pattern support | `pdf_parser.py` | Tree builder delegates detection to parser |

---

## 14. FAQs

**Q: Why MAX_TREE_DEPTH = 3?**  
A: Empirical: most technical docs fit 3 levels (Chapter → Section → Subsection). Prevents deep nesting that hurts search relevance.

**Q: When does fallback to page-level happen?**  
A: Automatically when `heading_count < 5`. Set this threshold in code or config for different corpora.

**Q: Can I merge adjacent nodes with same level?**  
A: Not currently; future enhancement. For now, one node per heading.

**Q: How is node content assigned (full text vs. summary)?**  
A: Currently, `summary` field contains first 150 chars. Full content text is retrieved from `ParsedPDF` at persistence/retrieval time.

**Q: What if heading text is non-unique?**  
A: Node_id includes level + sequence number, so duplicates are still unique. Heading text is preserved for display.

**Q: Can I customize which headings are promoted to nodes?**  
A: Yes; filter `parsed_pdf.detected_headings` before calling `build_tree()`, or adjust heading detection in `pdf_parser.py`.
