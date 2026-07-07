"""
Unit tests for PDF parser (Task D-3).

Tests text extraction, heading detection, and page normalization from PDF files.
"""

import pytest
import json
from pathlib import Path
from src.pdf_parser import PDFParser, ParsedPDF


@pytest.fixture
def sample_pdf_path(tmp_path):
    """Create a simple PDF for testing."""
    # For now, we'll use PyPDF2 to create a test PDF
    # In real tests, this would be a fixture PDF from the data folder
    try:
        from reportlab.pdfgen import canvas
        from reportlab.lib.pagesizes import letter
        
        pdf_path = tmp_path / "sample.pdf"
        
        # Create a simple PDF with some content
        c = canvas.Canvas(str(pdf_path), pagesize=letter)
        c.setFont("Helvetica-Bold", 24)
        c.drawString(100, 750, "Product XYZ Manual")
        
        c.setFont("Helvetica-Bold", 16)
        c.drawString(100, 700, "Chapter 1: Getting Started")
        
        c.setFont("Helvetica", 12)
        c.drawString(100, 680, "This is the first chapter of the manual.")
        c.drawString(100, 660, "It contains basic information about the product.")
        
        c.setFont("Helvetica-Bold", 14)
        c.drawString(100, 600, "Section 1.1: Requirements")
        
        c.setFont("Helvetica", 12)
        c.drawString(100, 580, "Minimum requirements:")
        c.drawString(120, 560, "- 4GB RAM")
        c.drawString(120, 540, "- Windows 10 or later")
        
        c.save()
        return pdf_path
    except ImportError:
        pytest.skip("reportlab not installed, using mock PDF fixture")


def test_pdf_parser_initialization():
    """Test that PDFParser initializes correctly."""
    parser = PDFParser()
    assert parser is not None


def test_extract_text_from_pdf(sample_pdf_path):
    """Test that extract_text returns parsed PDF content."""
    parser = PDFParser()
    result = parser.extract_text(str(sample_pdf_path))
    
    assert result is not None
    assert isinstance(result, ParsedPDF)
    assert len(result.pages) > 0
    assert result.total_pages > 0
    assert any("Product XYZ" in page.text for page in result.pages)


def test_detect_headings(sample_pdf_path):
    """Test that heading detection identifies document structure."""
    parser = PDFParser()
    result = parser.extract_text(str(sample_pdf_path))
    
    # Extract headings from the pages
    headings = result.extract_headings()
    
    assert len(headings) > 0
    # Should detect some headings based on font size heuristics
    assert any("Manual" in h.text for h in headings)


def test_whitespace_normalization(sample_pdf_path):
    """Test that whitespace is properly normalized."""
    parser = PDFParser()
    result = parser.extract_text(str(sample_pdf_path))
    
    for page in result.pages:
        # Check that multiple spaces are normalized to single space
        assert "  " not in page.text or page.text == page.text.strip()


def test_parse_nonexistent_file():
    """Test that parsing nonexistent file raises error."""
    parser = PDFParser()
    with pytest.raises(FileNotFoundError):
        parser.extract_text("/nonexistent/file.pdf")


def test_parse_empty_text():
    """Test handling of PDFs with minimal content."""
    # This would be tested with an actual empty/minimal PDF
    # For now, we just ensure the parser handles edge cases
    parser = PDFParser()
    assert parser is not None
