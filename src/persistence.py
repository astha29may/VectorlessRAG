"""
Persistence layer module (Task D-6).

Persists TreeNode and Document entities to JSONL format and loads from disk.
Handles serialization/deserialization without data loss.
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Optional
from src.models import TreeNode, Document

logger = logging.getLogger(__name__)

# Default data directory
DEFAULT_DATA_DIR = Path("data")


class PersistenceLayer:
    """
    Persists and loads document trees and metadata.
    
    Storage format:
    - TreeNode JSONL: one JSON per line, file per document at data/trees/{document_id}.jsonl
    - Document metadata: all documents in data/documents.jsonl
    - Index: CSV index at data/index.csv
    """
    
    def __init__(self, data_dir: Optional[Path] = None):
        """
        Initialize persistence layer.
        
        Args:
            data_dir: Directory for storing data files. Defaults to ./data
        """
        self.data_dir = data_dir or DEFAULT_DATA_DIR
        self.data_dir = Path(self.data_dir)
        
        # Create subdirectories
        self.trees_dir = self.data_dir / "trees"
        self.trees_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Persistence layer initialized: {self.data_dir}")
    
    def save_nodes(self, document_id: str, nodes: List[TreeNode]) -> Path:
        """
        Save tree nodes for a document to JSONL file.
        
        Args:
            document_id: Document ID.
            nodes: List of TreeNode objects.
            
        Returns:
            Path to saved file.
        """
        output_file = self.trees_dir / f"{document_id}.jsonl"
        
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                for node in nodes:
                    json_line = json.dumps(node.to_dict())
                    f.write(json_line + "\n")
            
            logger.info(f"Saved {len(nodes)} nodes for {document_id} to {output_file}")
            return output_file
        
        except Exception as e:
            logger.error(f"Error saving nodes for {document_id}: {e}")
            raise
    
    def load_nodes(self, document_id: str) -> List[TreeNode]:
        """
        Load tree nodes for a document from JSONL file.
        
        Args:
            document_id: Document ID.
            
        Returns:
            List of TreeNode objects.
        """
        input_file = self.trees_dir / f"{document_id}.jsonl"
        
        if not input_file.exists():
            raise FileNotFoundError(f"Node file not found: {input_file}")
        
        nodes = []
        try:
            with open(input_file, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    if not line.strip():
                        continue
                    
                    try:
                        data = json.loads(line)
                        node = TreeNode.from_dict(data)
                        nodes.append(node)
                    except json.JSONDecodeError as e:
                        logger.error(f"Error parsing line {line_num}: {e}")
                        raise
            
            logger.info(f"Loaded {len(nodes)} nodes for {document_id}")
            return nodes
        
        except Exception as e:
            logger.error(f"Error loading nodes for {document_id}: {e}")
            raise
    
    def save_document(self, document: Document, append: bool = True) -> Path:
        """
        Save document metadata to JSONL file.
        
        Args:
            document: Document object.
            append: If True, append to existing file. If False, truncate.
            
        Returns:
            Path to file.
        """
        output_file = self.data_dir / "documents.jsonl"
        
        try:
            mode = "a" if append and output_file.exists() else "w"
            
            with open(output_file, mode, encoding="utf-8") as f:
                json_line = json.dumps(document.to_dict())
                f.write(json_line + "\n")
            
            logger.info(f"Saved document {document.document_id}")
            return output_file
        
        except Exception as e:
            logger.error(f"Error saving document {document.document_id}: {e}")
            raise
    
    def load_all_documents(self) -> List[Document]:
        """
        Load all documents from JSONL file.
        
        Returns:
            List of Document objects.
        """
        input_file = self.data_dir / "documents.jsonl"
        
        if not input_file.exists():
            logger.warning(f"Documents file not found: {input_file}")
            return []
        
        documents = []
        try:
            with open(input_file, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    if not line.strip():
                        continue
                    
                    try:
                        data = json.loads(line)
                        document = Document.from_dict(data)
                        documents.append(document)
                    except json.JSONDecodeError as e:
                        logger.error(f"Error parsing document line {line_num}: {e}")
                        continue
            
            logger.info(f"Loaded {len(documents)} documents")
            return documents
        
        except Exception as e:
            logger.error(f"Error loading documents: {e}")
            raise
    
    def load_document_by_id(self, document_id: str) -> Optional[Document]:
        """
        Load a specific document by ID.
        
        Args:
            document_id: Document ID to find.
            
        Returns:
            Document object or None if not found.
        """
        documents = self.load_all_documents()
        for doc in documents:
            if doc.document_id == document_id:
                return doc
        return None
