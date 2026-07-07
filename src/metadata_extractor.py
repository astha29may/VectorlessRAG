"""
Document metadata extraction module (Task D-4).

Extracts document title, category, language, doc_type, and tags from PDF path and content.
All operations are deterministic and require no external API calls.
"""

import re
from pathlib import Path
from typing import List, Optional
from src.models import Document, ExtractionMetadata
from datetime import datetime


class MetadataExtractor:
    """
    Extracts document metadata from file path and content.
    
    Metadata extraction is deterministic:
    - Title from filename or first heading
    - Category from folder name
    - Tags from folder structure and keywords
    - Language from file path or content analysis
    - Doc type inferred from category and content
    """
    
    # Known categories (from folder structure)
    CATEGORY_PATTERNS = {
        r"(?i)manual": "Manual",
        r"(?i)faq": "FAQ",
        r"(?i)guide": "Guide",
        r"(?i)product": "Product",
        r"(?i)drawing|diagram": "Drawing",
        r"(?i)spec|specification": "Specification",
        r"(?i)test|testing": "Testing",
    }
    
    # Known tags and keywords
    TAG_KEYWORDS = {
        "installation": ["install", "setup", "configure", "unpack"],
        "troubleshooting": ["troubleshoot", "error", "issue", "problem", "fix"],
        "safety": ["safety", "caution", "warning", "danger"],
        "maintenance": ["maintain", "service", "repair", "clean"],
        "specification": ["spec", "requirement", "technical", "feature"],
        "api": ["api", "interface", "function", "method", "library"],
    }
    
    def __init__(self):
        """Initialize metadata extractor."""
        pass
    
    def extract(
        self,
        pdf_path: str,
        page_texts: Optional[List[str]] = None,
        heading_count: int = 0,
        avg_tree_depth: float = 0.0,
    ) -> Document:
        """
        Extract metadata from PDF file and content.
        
        Args:
            pdf_path: Path to the PDF file.
            page_texts: List of page text contents (for keyword analysis).
            heading_count: Number of headings detected.
            avg_tree_depth: Average depth of tree constructed from PDF.
            
        Returns:
            Document: Metadata document entity.
        """
        pdf_file = Path(pdf_path)
        
        # Extract document ID from filename (without extension)
        document_id = pdf_file.stem.replace(" ", "-").replace("_", "-").lower()
        if not document_id:
            document_id = f"doc-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        # Extract title (from filename or first heading)
        title = self._extract_title(pdf_file, page_texts)
        
        # Extract category (from folder structure)
        category = self._extract_category(pdf_file)
        
        # Extract tags (from path and content)
        tags = self._extract_tags(pdf_file, page_texts)
        
        # Determine doc_type
        doc_type = self._infer_doc_type(category, tags)
        
        # Language (currently English-only for POC)
        language = "en"
        
        # Get file size
        file_size = pdf_file.stat().st_size if pdf_file.exists() else 0
        
        # Get timestamps
        now = datetime.utcnow().isoformat() + "Z"
        
        # Create extraction metadata
        extraction_metadata = ExtractionMetadata(
            extracted_at=now,
            parser_version="0.1.0",
            heading_count=heading_count,
            avg_tree_depth=avg_tree_depth,
        )
        
        # Create and return Document
        return Document(
            document_id=document_id,
            title=title,
            source_path=str(pdf_file),
            category=category,
            doc_type=doc_type,
            language=language,
            tags=tags,
            page_count=len(page_texts) if page_texts else 0,
            extraction_metadata=extraction_metadata,
        )
    
    def _extract_title(self, pdf_file: Path, page_texts: Optional[List[str]] = None) -> str:
        """
        Extract title from filename or first page content.
        
        Args:
            pdf_file: Path to PDF file.
            page_texts: Content of pages.
            
        Returns:
            Document title.
        """
        # Try filename first (most reliable)
        title = pdf_file.stem
        
        # Clean up filename
        title = re.sub(r"_", " ", title)
        title = re.sub(r"-", " ", title)
        title = " ".join(title.split())  # Normalize whitespace
        
        # If very short, try first page content
        if len(title) < 5 and page_texts and len(page_texts) > 0:
            first_page = page_texts[0]
            lines = first_page.split("\n")
            for line in lines:
                line = line.strip()
                if len(line) > 5 and len(line) < 100:
                    title = line
                    break
        
        return title or "Untitled Document"
    
    def _extract_category(self, pdf_file: Path) -> str:
        """
        Extract category from folder structure.
        
        Args:
            pdf_file: Path to PDF file.
            
        Returns:
            Document category.
        """
        # Look through parent folders
        for parent in pdf_file.parents:
            folder_name = parent.name
            
            # Check against category patterns
            for pattern, category in self.CATEGORY_PATTERNS.items():
                if re.search(pattern, folder_name):
                    return category
        
        # Default category
        return "Technical"
    
    def _extract_tags(self, pdf_file: Path, page_texts: Optional[List[str]] = None) -> List[str]:
        """
        Extract tags from file path and content.
        
        Args:
            pdf_file: Path to PDF file.
            page_texts: Content of pages.
            
        Returns:
            List of tags.
        """
        tags = []
        
        # Extract from filename
        filename_lower = pdf_file.stem.lower()
        if "hitachi" in filename_lower or "product" in filename_lower:
            tags.append("product-hitachi")
        
        # Extract from folder structure
        for parent in pdf_file.parents:
            folder_name = parent.name.lower()
            if "manual" in folder_name:
                tags.append("manual")
            elif "faq" in folder_name:
                tags.append("faq")
            elif "installation" in folder_name:
                tags.append("installation")
        
        # Extract from content keywords
        if page_texts:
            content_lower = " ".join(page_texts).lower()
            
            for tag, keywords in self.TAG_KEYWORDS.items():
                for keyword in keywords:
                    if keyword in content_lower:
                        if tag not in tags:
                            tags.append(tag)
                        break
        
        # Ensure uniqueness and return sorted
        return sorted(list(set(tags)))
    
    def _infer_doc_type(self, category: str, tags: List[str]) -> str:
        """
        Infer document type from category and tags.
        
        Args:
            category: Document category.
            tags: List of tags.
            
        Returns:
            Document type.
        """
        category_lower = category.lower()
        
        if "faq" in category_lower:
            return "faq"
        elif "manual" in category_lower:
            return "technical_manual"
        elif "specification" in category_lower or "spec" in tags:
            return "specification"
        elif "installation" in tags:
            return "installation_guide"
        else:
            return "technical_document"
