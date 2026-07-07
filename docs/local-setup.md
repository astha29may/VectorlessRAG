# Local Setup

> Complete guide for setting up the Vectorless RAG POC locally for development and testing.

## Required Tools & Versions

- **Python**: 3.10 or later (tested with Python 3.14)
- **pip**: Latest (included with Python)
- **Git**: For cloning and version control
- **Optional**: A text editor or IDE (VS Code recommended) with Python extension

## Dependency Installation

### 1. Clone the Repository
```bash
git clone <repository-url>
cd VectorlessRAG
```

### 2. Create a Virtual Environment (Recommended)
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

This installs:
- `pyyaml` — Configuration management
- `pypdf2` — PDF parsing (deprecated; consider `pypdf` for future upgrades)
- `pytest` — Testing framework
- `langsmith` — LLM observability
- Other utility packages

## Local Environment Configuration

### Configuration File
The system loads configuration from `config/thresholds.yaml`. All values are externalized here (no hardcodes in code).

**Example `config/thresholds.yaml`:**
```yaml
tree:
  max_depth: 3
  max_nodes_per_document: 100

search:
  max_candidates: 20
  scoring:
    heading_weight: 0.4
    tag_weight: 0.3
    lm_weight: 0.3

evidence:
  max_chars: 2000
  snippet_max_chars: 500

lm:
  timeout_seconds: 5.0
  temperature: 0.0
  max_tokens: 500

acceptance:
  retrieval_grounding_threshold: 0.70
  evidence_coverage_target: 1.00
  p95_latency_target_ms: 12000
```

### Environment Variables (Optional)
Override config values with environment variables in the format:
```
VECTORLESS_RAG_<SECTION>_<KEY>=<value>
```

Example:
```bash
export VECTORLESS_RAG_LM_TEMPERATURE=0.1
export VECTORLESS_RAG_TREE_MAX_DEPTH=4
```

### Logging Configuration
Logs are written to `logs/vectorless_rag.log` by default. The log level is configured in `config/thresholds.yaml` under the `logging` section.

## Startup Commands

### Run the Orchestrator on a Sample PDF
```bash
python -c "
from src.orchestrator import Orchestrator
from src.config import Config

# Initialize configuration
config = Config()

# Create orchestrator
orchestrator = Orchestrator()

# Execute on a question
response = orchestrator.execute(
    question='How do I install this product?',
    document_paths=['sample.pdf'],
)

print('Answer:', response.answer_text)
print('Confidence:', response.confidence_score)
"
```

### Start the Main Script
```bash
python src/orchestrator.py
```

## Seed / Sample Data

The POC works with any PDF document. For testing, provide a sample PDF (e.g., `sample.pdf` in the repo root).

**Recommended structure for a sample PDF:**
- Multiple chapters with clear headings
- Sections covering installation, troubleshooting, and common questions
- At least 10-20 pages to test tree depth and breadth

The evaluator uses `data/evaluation_questions.json` as the baseline test set (20 questions with expected answers).

## Local Validation

### 1. Verify Installation
```bash
python -c "import src; print('✓ Source modules importable')"
```

Expected output:
```
✓ Source modules importable
```

### 2. Run Unit Tests
```bash
python -m pytest tests/unit/ -v
```

Expected: **72 passed, 3 skipped** (PDFparser tests skip if `reportlab` is missing)

### 3. Run Integration Tests
```bash
python -m pytest tests/integration/ -v
```

Expected: **10 passed** (end-to-end scenarios)

### 4. Run All Tests with Coverage
```bash
python -m pytest tests/ -v --cov=src --cov-report=term-missing
```

### 5. Quick Sanity Check: Configuration Loading
```bash
python -c "
from src.config import Config
config = Config()
print('✓ Configuration loaded')
print('Max tree depth:', config.get('tree', 'max_depth'))
print('Evidence max chars:', config.get('evidence', 'max_chars'))
"
```

Expected output:
```
✓ Configuration loaded
Max tree depth: 3
Evidence max chars: 2000
```

### 6. Smoke Test: Module Imports
```bash
python -c "
from src.orchestrator import Orchestrator
from src.answer_generator import AnswerGenerator
from src.question_analyzer import QuestionAnalyzer
from src.tree_search import TreeSearchEngine
from src.evidence_assembler import EvidenceAssembler
from src.config import Config
print('✓ All key modules imported successfully')
"
```

## Common Local Setup Issues

### Issue 1: `ModuleNotFoundError: No module named 'src'`
**Cause**: Running Python from the wrong directory or virtual environment not activated.

**Fix**:
```bash
cd <repo-root>
python -m pytest tests/unit/ -v
# Or activate venv:
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate   # Windows
```

### Issue 2: `PyYAML not available`
**Cause**: `pyyaml` not installed.

**Fix**:
```bash
pip install pyyaml
```

The system will still work with env vars or defaults, but config file won't load.

### Issue 3: PDF tests are skipped
**Cause**: `reportlab` dependency missing.

**Fix**:
```bash
pip install reportlab
```

These tests are optional; the core RAG pipeline does not require `reportlab`.

### Issue 4: Tests fail with `TimeoutError` or connection errors
**Cause**: LLM is mocked but something is trying to make a real call.

**Fix**: Ensure mock LLM is set up correctly. Check that fixtures in `tests/unit/conftest.py` are being used.

## Expected Directory Structure After Setup

```
VectorlessRAG/
├── config/
│   └── thresholds.yaml          # Configuration (copied or created)
├── data/
│   └── evaluation_questions.json # Test questions
├── docs/
│   ├── architecture.md
│   ├── local-setup.md           # This file
│   ├── deployment.md
│   ├── observability.md
│   ├── evaluation.md
│   └── diagrams/
├── src/
│   ├── orchestrator.py
│   ├── answer_generator.py
│   ├── question_analyzer.py
│   ├── tree_search.py
│   ├── evidence_assembler.py
│   ├── config.py
│   └── models/
├── tests/
│   ├── unit/
│   └── integration/
├── logs/
│   └── vectorless_rag.log       # Created on first run
├── requirements.txt
├── README.md
└── AGENTS.md
```

## Troubleshooting

For additional issues, consult:
- [observability.md](observability.md) — Logging and debugging
- [testing.md](testing.md) — Test execution details
- [architecture.md](architecture.md) — System design and failure modes

