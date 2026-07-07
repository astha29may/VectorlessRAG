"""
Data processor module (Task D-3).

Orchestrates PDF reading, text extraction, and metadata extraction.
Handles the end-to-end parsing workflow.
"""

import logging
from pathlib import Path
from typing import List, Optional
from src.pdf_parser import PDFParser
from src.metadata_extractor import MetadataExtractor
from src.models import Document

logger = logging.getLogger(__name__)


class DataProcessor:
    """
    Orchestrates PDF parsing and metadata extraction.
    
    Workflow:
    1. Read PDF file
    2. Extract text and headings (pdf_parser)
    3. Extract metadata (metadata_extractor)
    4. Return Document with full metadata
    """
    
    def __init__(self):
        """Initialize data processor with required components."""
        self.pdf_parser = PDFParser()
        self.metadata_extractor = MetadataExtractor()
    
    def process_pdf(self, pdf_path: str) -> Document:
        """
        Process a single PDF file.
        
        Args:
            pdf_path: Path to PDF file.
            
        Returns:
            Document: Metadata and structure information.
            
        Raises:
            FileNotFoundError: If PDF doesn't exist.
            ValueError: If PDF cannot be parsed.
        """
        logger.info(f"Processing PDF: {pdf_path}")
        
        # Parse PDF text and headings
        parsed_pdf = self.pdf_parser.extract_text(pdf_path)
        
        # Extract page texts for metadata extraction
        page_texts = [page.text for page in parsed_pdf.pages]
        
        # Count headings for quality assessment
        heading_count = len(parsed_pdf.detected_headings)
        
        # Estimate average tree depth (approximation for now)
        avg_tree_depth = self._estimate_tree_depth(heading_count)
        
        # Extract document metadata
        document = self.metadata_extractor.extract(
            pdf_path=pdf_path,
            page_texts=page_texts,
            heading_count=heading_count,
            avg_tree_depth=avg_tree_depth,
        )
        
        logger.info(
            f"Processed PDF: {document.document_id} "
            f"({document.title}), "
            f"{heading_count} headings, "
            f"depth ~{avg_tree_depth:.2f}"
        )
        
        return document
    
    def process_directory(self, directory_path: str) -> List[Document]:
        """
        Process all PDF files in a directory.
        
        Args:
            directory_path: Path to directory containing PDFs.
            
        Returns:
            List of processed documents.
        """
        directory = Path(directory_path)
        if not directory.is_dir():
            raise ValueError(f"Directory not found: {directory_path}")
        
        documents = []
        pdf_files = list(directory.glob("**/*.pdf"))
        
        logger.info(f"Found {len(pdf_files)} PDF files in {directory_path}")
        
        for pdf_file in pdf_files:
            try:
                document = self.process_pdf(str(pdf_file))
                documents.append(document)
            except Exception as e:
                logger.error(f"Error processing {pdf_file}: {e}")
                # Continue with next file
                continue
        
        logger.info(f"Successfully processed {len(documents)} documents")
        return documents
    
    @staticmethod
    def _estimate_tree_depth(heading_count: int) -> float:
        """
        Estimate average tree depth based on heading count.
        
        Heuristic:
        - If < 5 headings: mostly page-level nodes (depth ~1-2)
        - If 5-20 headings: typical structure (depth ~2-3)
        - If > 20 headings: deep structure (depth ~3+)
        
        Args:
            heading_count: Number of headings detected.
            
        Returns:
            Estimated average tree depth.
        """
        if heading_count < 5:
            return 1.5
        elif heading_count < 20:
            return 2.5
        else:
            return 3.0
