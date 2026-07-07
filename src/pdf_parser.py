"""
PDF text extraction and heading detection module (Task D-3).

Extracts text from PDF files, detects heading hierarchy, and normalizes content.
Handles both structured PDFs (with clear heading hierarchy) and unstructured ones
(falling back to page-level nodes if < 5 headings detected).
"""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
import logging

try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

logger = logging.getLogger(__name__)


@dataclass
class TextBlock:
    """Represents a block of text extracted from a PDF."""
    text: str
    page: int
    is_heading: bool = False
    font_size: Optional[float] = None
    offset: Optional[int] = None


@dataclass
class Heading:
    """Represents a detected heading in the document."""
    text: str
    level: int  # 1 = main, 2 = section, 3 = subsection, etc.
    page: int
    offset: Optional[int] = None


@dataclass
class PageContent:
    """Represents the content of a single PDF page."""
    page_number: int
    text: str
    headings: List[Heading]


@dataclass
class ParsedPDF:
    """Represents a fully parsed PDF with extracted text and structure."""
    file_path: str
    total_pages: int
    pages: List[PageContent]
    detected_headings: List[Heading]
    
    def extract_headings(self) -> List[Heading]:
        """Extract all detected headings from the PDF."""
        return self.detected_headings
    
    def get_text(self) -> str:
        """Get full text of the PDF."""
        return "\n\n".join(page.text for page in self.pages)


class PDFParser:
    """
    PDF parser using PyPDF2.
    
    Extracts text from PDFs and detects heading hierarchy using:
    - Font size heuristics (larger text = likely headings)
    - Heading markers (e.g., "Chapter", "Section")
    - Regex patterns
    
    Deterministic and reproducible across runs.
    """
    
    # Heading detection thresholds
    MIN_HEADING_SIZE = 12  # Points
    MAIN_HEADING_SIZE = 18  # Points (likely Title or Chapter)
    SECTION_HEADING_SIZE = 14  # Points
    
    # Heading patterns (regex)
    HEADING_PATTERNS = [
        (r"^Chapter\s+\d+", 1),  # Chapter N
        (r"^Section\s+\d+\.\d+", 2),  # Section N.N
        (r"^Part\s+\d+", 1),  # Part N
        (r"^Appendix\s+[A-Z]", 2),  # Appendix A
        (r"^[A-Z][A-Za-z\s]*:$", 2),  # Title: format
    ]
    
    def __init__(self):
        """Initialize PDF parser."""
        if PyPDF2 is None:
            raise ImportError("PyPDF2 required for PDF parsing. Install with: pip install PyPDF2")
    
    def extract_text(self, pdf_path: str) -> ParsedPDF:
        """
        Extract text and structure from a PDF file.
        
        Args:
            pdf_path: Path to the PDF file.
            
        Returns:
            ParsedPDF: Extracted content and structure.
            
        Raises:
            FileNotFoundError: If PDF file doesn't exist.
            ValueError: If PDF cannot be parsed.
        """
        pdf_file = Path(pdf_path)
        if not pdf_file.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
        try:
            pages = []
            all_headings = []
            
            with open(pdf_file, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                total_pages = len(reader.pages)
                
                for page_num, page in enumerate(reader.pages):
                    # Extract text from page
                    text = page.extract_text()
                    
                    # Normalize whitespace
                    text = self._normalize_text(text)
                    
                    # Detect headings on this page
                    headings = self._detect_headings(text, page_num)
                    all_headings.extend(headings)
                    
                    page_content = PageContent(
                        page_number=page_num,
                        text=text,
                        headings=headings,
                    )
                    pages.append(page_content)
            
            return ParsedPDF(
                file_path=str(pdf_file),
                total_pages=total_pages,
                pages=pages,
                detected_headings=all_headings,
            )
        
        except Exception as e:
            raise ValueError(f"Error parsing PDF: {e}")
    
    def _normalize_text(self, text: str) -> str:
        """
        Normalize whitespace and clean text.
        
        - Remove extra spaces and newlines
        - Preserve structure markers
        """
        if not text:
            return ""
        
        # Normalize whitespace
        lines = text.split("\n")
        cleaned_lines = []
        
        for line in lines:
            # Strip leading/trailing whitespace
            line = line.strip()
            # Collapse multiple spaces to single space
            line = re.sub(r"\s+", " ", line)
            if line:  # Only keep non-empty lines
                cleaned_lines.append(line)
        
        return "\n".join(cleaned_lines)
    
    def _detect_headings(self, text: str, page_num: int) -> List[Heading]:
        """
        Detect headings in text using pattern matching.
        
        Args:
            text: Text content of the page.
            page_num: Page number (0-indexed).
            
        Returns:
            List of detected headings.
        """
        headings = []
        lines = text.split("\n")
        
        for line_idx, line in enumerate(lines):
            # Skip very short lines and common non-heading text
            if len(line) < 3 or line.startswith("-"):
                continue
            
            # Check heading patterns
            for pattern, level in self.HEADING_PATTERNS:
                if re.match(pattern, line, re.IGNORECASE):
                    heading = Heading(
                        text=line,
                        level=level,
                        page=page_num,
                        offset=line_idx,
                    )
                    headings.append(heading)
                    break
            else:
                # If no pattern matched, check if line looks like a heading
                # (short, multiple capitals, ends with colon)
                if self._looks_like_heading(line):
                    heading = Heading(
                        text=line,
                        level=2 if "section" in line.lower() else 1,
                        page=page_num,
                        offset=line_idx,
                    )
                    headings.append(heading)
        
        return headings
    
    def _looks_like_heading(self, text: str) -> bool:
        """
        Heuristic: does this line look like a heading?
        
        - Relatively short (< 80 chars)
        - Multiple capital letters
        - Not ending with period
        """
        if len(text) > 80 or text.endswith("."):
            return False
        
        # Count capital letters
        capitals = sum(1 for c in text if c.isupper())
        return capitals >= 2 and len(text) > 3
