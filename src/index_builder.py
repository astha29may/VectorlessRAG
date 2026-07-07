"""
Index builder module (Task D-6).

Builds CSV index from persisted TreeNode JSONL files for fast lookup.
Enables O(log n) lookup by node_id using in-memory dict or CSV scan.
"""

import csv
import logging
from pathlib import Path
from typing import List, Dict, Optional
from src.models import TreeNode

logger = logging.getLogger(__name__)


class IndexBuilder:
    """
    Builds and manages indexes for fast node lookup.
    
    Index format (CSV):
    node_id,document_id,level,heading,source_file
    
    Can be:
    - Persisted to disk as CSV
    - Loaded into memory as dict for O(1) lookup
    """
    
    def __init__(self, data_dir: Optional[Path] = None):
        """
        Initialize index builder.
        
        Args:
            data_dir: Directory containing data files.
        """
        self.data_dir = Path(data_dir) if data_dir else Path("data")
        self.index_file = self.data_dir / "index.csv"
        self.index = {}  # In-memory index: node_id -> {document_id, level, heading}
    
    def build_index_from_nodes(self, all_nodes: List[TreeNode], save: bool = True) -> Dict[str, Dict]:
        """
        Build index from list of TreeNode objects.
        
        Args:
            all_nodes: List of all TreeNode objects across all documents.
            save: If True, persist index to CSV.
            
        Returns:
            In-memory index dict.
        """
        logger.info(f"Building index from {len(all_nodes)} nodes")
        
        index = {}
        for node in all_nodes:
            index[node.node_id] = {
                "document_id": node.document_id,
                "level": node.level,
                "heading": node.heading,
                "parent_node_id": node.parent_node_id,
            }
        
        self.index = index
        
        if save:
            self.save_index(index)
        
        logger.info(f"Built index with {len(index)} entries")
        return index
    
    def save_index(self, index: Dict[str, Dict]) -> Path:
        """
        Save index to CSV file.
        
        Args:
            index: Index dict.
            
        Returns:
            Path to saved index file.
        """
        try:
            with open(self.index_file, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=["node_id", "document_id", "level", "heading", "parent_node_id"]
                )
                writer.writeheader()
                
                for node_id, entry in index.items():
                    writer.writerow({
                        "node_id": node_id,
                        "document_id": entry["document_id"],
                        "level": entry["level"],
                        "heading": entry["heading"],
                        "parent_node_id": entry.get("parent_node_id", ""),
                    })
            
            logger.info(f"Saved index to {self.index_file} ({len(index)} entries)")
            return self.index_file
        
        except Exception as e:
            logger.error(f"Error saving index: {e}")
            raise
    
    def load_index(self) -> Dict[str, Dict]:
        """
        Load index from CSV file.
        
        Returns:
            In-memory index dict.
        """
        if not self.index_file.exists():
            logger.warning(f"Index file not found: {self.index_file}")
            return {}
        
        try:
            index = {}
            with open(self.index_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    node_id = row["node_id"]
                    index[node_id] = {
                        "document_id": row["document_id"],
                        "level": int(row["level"]),
                        "heading": row["heading"],
                        "parent_node_id": row.get("parent_node_id") or None,
                    }
            
            self.index = index
            logger.info(f"Loaded index from {self.index_file} ({len(index)} entries)")
            return index
        
        except Exception as e:
            logger.error(f"Error loading index: {e}")
            raise
    
    def lookup_by_node_id(self, node_id: str) -> Optional[Dict]:
        """
        Look up node info by node_id in memory.
        
        Args:
            node_id: Node ID to find.
            
        Returns:
            Node info dict or None if not found.
        """
        return self.index.get(node_id)
    
    def lookup_by_document_id(self, document_id: str) -> List[str]:
        """
        Look up all node_ids for a document.
        
        Args:
            document_id: Document ID to find.
            
        Returns:
            List of node_ids in that document.
        """
        result = []
        for node_id, info in self.index.items():
            if info["document_id"] == document_id:
                result.append(node_id)
        return sorted(result)
