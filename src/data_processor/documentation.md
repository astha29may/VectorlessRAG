# Data Processor Module Documentation

**Module**: `src/data_processor.py`  
**Task**: D-3 (PDF Text Extraction & Heading Detection)  
**Status**: Complete  
**Last Updated**: 2025-01-15

---

## 1. Summary

The Data Processor module orchestrates the end-to-end PDF processing workflow. It coordinates PDF text extraction (via `pdf_parser.py`) and metadata extraction (via `metadata_extractor.py`) to transform raw PDF files into structured Document entities with heading hierarchy and metadata tags.

---

## 2. Design of the Module

The module implements a **facade pattern** that orchestrates two specialized components:

```
Input: PDF file path
  ↓
[PDFParser] → extract text, detect headings → ParsedPDF
  ↓
[MetadataExtractor] → derive title, category, tags → Document metadata
  ↓
Output: Document entity (with full metadata)
```

**Key Design Decisions**:
- **Single responsibility**: Orchestration only; parsing and metadata extraction delegated to specialized modules
- **Deterministic**: No randomization; same PDF input always produces identical output
- **Batch-capable**: Supports processing single PDF or entire directory with error recovery
- **Logging**: Structured logging at key checkpoints for observability

---

## 3. Pre-requisites

**Python Packages**:
- `PyPDF2>=3.0.0` (PDF text extraction)
- `src.pdf_parser` (PDF parsing module)
- `src.metadata_extractor` (Metadata extraction module)
- Standard library: `pathlib`, `logging`

**Data Requirements**:
- Raw PDF files in local filesystem or accessible path

**Configuration**:
- None; uses defaults from `pdf_parser.py` and `metadata_extractor.py`

---

## 4. End-to-End Flow

### Single PDF Processing

```python
from src.data_processor import DataProcessor

processor = DataProcessor()
document = processor.process_pdf("/path/to/document.pdf")

# Returns:
# Document(
#     document_id="document",
#     title="Sample PDF Title",
#     source_path="/path/to/document.pdf",
#     category="Manual",
#     doc_type="technical_manual",
#     language="en",
#     tags=["installation", "product-hitachi"],
#     page_count=156,
#     extraction_metadata=ExtractionMetadata(...)
# )
```

### Batch Directory Processing

```python
documents = processor.process_directory("/path/to/pdfs/")
# Recursively finds all .pdf files, processes each, returns list of Document entities
```

---

## 5. External Services & Configuration

**No external services** required. All processing is local.

**Configuration** (implicit from pdf_parser and metadata_extractor):
- PDF heading detection patterns (in `pdf_parser.py`)
- Category and tag mapping (in `metadata_extractor.py`)
- Whitespace normalization rules (deterministic)

---

## 6. Local Setup

```bash
# Install dependencies
pip install PyPDF2>=3.0.0

# Verify module loads
python -c "from src.data_processor import DataProcessor; print('OK')"

# Run unit tests (if available)
pytest tests/unit/test_data_processor.py -v
```

---

## 7. Cloud Setup

**Not applicable for POC**. Data processor runs locally.

For future Azure deployment:
- Copy PDFs to Azure Blob Storage
- Run data processor in Azure Batch or Azure Functions
- Persist output to Azure Blob Storage or Table Storage

---

## 8. Publish / Refresh Workflow

**Initial Publish**:
1. Point processor to raw PDF directory: `./data/raw_pdfs/`
2. Run: `processor.process_directory("./data/raw_pdfs/")`
3. Outputs: List of Document entities → consumed by Tree Builder (D-5)

**Refresh** (when PDF corpus updated):
1. Re-run `process_directory()` on updated directory
2. New PDFs get new document_ids
3. Updated PDFs: document_id remains same (based on filename); new metadata extracted
4. Pass updated Document list to Tree Builder for re-indexing

---

## 9. Code Structure

| File | Purpose | Key Classes/Functions |
|------|---------|---|
| `src/data_processor.py` | Orchestration | `DataProcessor`, `process_pdf()`, `process_directory()` |
| `src/pdf_parser.py` | PDF extraction | `PDFParser`, `ParsedPDF`, `extract_text()` |
| `src/metadata_extractor.py` | Metadata extraction | `MetadataExtractor`, `extract()` |

**Key Methods**:
- `DataProcessor.process_pdf(pdf_path: str) -> Document`: Process single PDF
- `DataProcessor.process_directory(directory_path: str) -> List[Document]`: Batch process
- `DataProcessor._estimate_tree_depth(heading_count: int) -> float`: Heuristic for tree depth

---

## 10. Operating Modes

**Normal Mode**: Process PDFs and output Document entities
- Input: PDF file or directory path
- Output: Structured Document with metadata
- Error handling: Logs errors, continues with next file (batch mode)

**Fallback Mode**: Triggered if heading detection fails
- If < 5 headings detected, `tree_builder.py` will later fall back to page-level nodes
- Data processor doesn't need to know about fallback; just reports heading_count

---

## 11. Debugging Tips

**Issue: PDF text extraction returns empty**
- Check PDF is not encrypted or corrupt
- Verify PyPDF2 version supports PDF structure
- Try manual extraction: `PDFParser().extract_text(path)`

**Issue: Wrong category/tags assigned**
- Review `metadata_extractor.py` regex patterns (CATEGORY_PATTERNS, TAG_KEYWORDS)
- Likely cause: folder name doesn't match pattern, or content lacks expected keywords
- Fix: Add new pattern or tag keyword

**Issue: Tree depth estimate too high/low**
- Check heading_count returned; adjust `_estimate_tree_depth()` heuristic if needed

**Observability**:
- Enable debug logging: `logging.getLogger("src.data_processor").setLevel(logging.DEBUG)`
- Check log output for "Processing PDF: {path}" entries and error details

---

## 12. Incremental Refresh

**Not applicable** (non-pipeline module). Refresh is complete re-processing of directory.

For tree builder incremental updates, see `src/tree_builder/documentation.md`.

---

## 13. When to Touch Which File

| Task | File to Edit | Note |
|------|---|---|
| Change PDF parsing strategy | `src/pdf_parser.py` | Data processor delegates to PDFParser |
| Add new category/tags | `src/metadata_extractor.py` | Metadata patterns live there |
| Change tree depth estimation | `data_processor.py` line ~80 | Local heuristic in DataProcessor |
| Add new extraction logic | New file in src/ | Import and use in DataProcessor.__init__ |

---

## 14. FAQs

**Q: Can data processor handle scanned PDFs (no text layer)?**  
A: No, not yet. OCR is explicitly out of scope for POC. Scanned PDFs will fail extraction and be logged as errors.

**Q: How does data processor handle PDF with no headings?**  
A: Sets heading_count=0, avg_tree_depth=1.5 (low estimate). Tree builder later falls back to page-level nodes.

**Q: What if two PDFs have the same filename?**  
A: Document_id is based on filename (stem). Rename PDFs to be unique, or use full paths with folder prefixes.

**Q: Can data processor run in parallel?**  
A: `process_directory()` is sequential. For parallel processing, call `process_pdf()` in separate threads/processes (thread-safe by design).

**Q: What metadata is derived from content vs. path?**  
A: Title: filename (primary) or first heading (fallback). Category: folder name. Tags: folder structure + content keywords. Language: hardcoded "en" for POC.
