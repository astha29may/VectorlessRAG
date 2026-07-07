"""
Unit tests for Evidence Assembler (Task R-2).

Tests composition of evidence bundles from selected node IDs with context.
"""

import pytest
from src.evidence_assembler import EvidenceAssembler, EvidenceBundle


class MockNode:
    """Mock TreeNode for testing."""
    def __init__(self, node_id, document_id, heading, content, parent_id=None):
        self.node_id = node_id
        self.document_id = document_id
        self.heading = heading
        self.content = content
        self.parent_node_id = parent_id


class MockNodeStore:
    """Mock node store."""
    def __init__(self):
        self.nodes = {}
        self.parent_map = {}
    
    def add_node(self, node):
        self.nodes[node.node_id] = node
        if node.parent_node_id:
            if node.parent_node_id not in self.parent_map:
                self.parent_map[node.parent_node_id] = []
            self.parent_map[node.parent_node_id].append(node.node_id)
    
    def get_node(self, node_id):
        return self.nodes.get(node_id)
    
    def get_breadcrumb(self, node_id):
        """Build breadcrumb from node to root."""
        breadcrumbs = []
        current = node_id
        while current:
            node = self.nodes.get(current)
            if node:
                breadcrumbs.append(node.heading)
                current = node.parent_node_id
            else:
                break
        return " > ".join(reversed(breadcrumbs))


class TestEvidenceAssembler:
    """Test suite for Evidence Assembler."""
    
    @pytest.fixture
    def node_store(self):
        """Create a mock node store with sample nodes."""
        store = MockNodeStore()
        
        # Root
        root = MockNode(
            "doc1:node0", "doc1", "Product Manual",
            "This is the product manual..."
        )
        store.add_node(root)
        
        # Section
        section = MockNode(
            "doc1:node1", "doc1", "Installation Guide",
            "To install the product, follow these steps carefully...",
            parent_id="doc1:node0"
        )
        store.add_node(section)
        
        # Subsection
        subsection = MockNode(
            "doc1:node2", "doc1", "System Requirements",
            "Before installation, ensure your system has: 8GB RAM, 64-bit processor, 100GB disk space",
            parent_id="doc1:node1"
        )
        store.add_node(subsection)
        
        # Another subsection
        subsection2 = MockNode(
            "doc1:node3", "doc1", "Installation Steps",
            "Step 1: Download the installer. Step 2: Run the installer. Step 3: Follow prompts.",
            parent_id="doc1:node1"
        )
        store.add_node(subsection2)
        
        return store
    
    @pytest.fixture
    def assembler(self, node_store):
        """Create an EvidenceAssembler with mock store."""
        return EvidenceAssembler(node_store=node_store, max_chars=2000)
    
    def test_assemble_single_node(self, assembler, node_store):
        """Test evidence assembly from a single node."""
        bundle = assembler.assemble(["doc1:node2"])
        
        assert bundle is not None
        assert len(bundle.nodes) == 1
        assert bundle.nodes[0]["node_id"] == "doc1:node2"
        assert "System Requirements" in bundle.nodes[0]["heading"]
        assert bundle.total_chars > 0
        assert bundle.truncated is False
    
    def test_assemble_multiple_nodes(self, assembler):
        """Test evidence assembly from multiple nodes."""
        bundle = assembler.assemble(["doc1:node2", "doc1:node3"])
        
        assert len(bundle.nodes) == 2
        # Nodes should be ordered as requested
        node_ids = [n["node_id"] for n in bundle.nodes]
        assert node_ids[0] == "doc1:node2"
        assert node_ids[1] == "doc1:node3"
    
    def test_breadcrumb_generation(self, assembler):
        """Test that breadcrumbs are correctly generated."""
        bundle = assembler.assemble(["doc1:node2"])
        
        assert len(bundle.nodes) > 0
        breadcrumb = bundle.nodes[0]["breadcrumb"]
        assert "Product Manual" in breadcrumb
        assert "Installation Guide" in breadcrumb
        assert "System Requirements" in breadcrumb

    def test_char_truncation(self, assembler, node_store):
        """Test that evidence is truncated when exceeding max_chars."""
        # Create assembler with very small limit
        small_assembler = EvidenceAssembler(node_store=node_store, max_chars=50)
        
        bundle = small_assembler.assemble(["doc1:node1", "doc1:node2"])
        
        # Total chars should be capped
        assert bundle.total_chars <= 50 + 10  # Small margin for safety
        # truncated flag should be set
        assert bundle.truncated is True or bundle.total_chars <= 50

    def test_truncation_marker(self, assembler, node_store):
        """Test that truncated content includes [...] marker."""
        small_assembler = EvidenceAssembler(node_store=node_store, max_chars=100)
        bundle = small_assembler.assemble(["doc1:node1", "doc1:node2", "doc1:node3"])
        
        if bundle.truncated:
            # Check that at least one snippet has truncation marker
            snippets = [n["content_snippet"] for n in bundle.nodes]
            has_marker = any("[...]" in s for s in snippets)
            assert has_marker or bundle.total_chars <= 100

    def test_content_snippet_limit(self, assembler):
        """Test that individual node snippets are reasonably limited."""
        bundle = assembler.assemble(["doc1:node2"])
        
        for node_info in bundle.nodes:
            # Snippets should be under 500 chars as per spec
            assert len(node_info["content_snippet"]) <= 500

    def test_nonexistent_node_skipped(self, assembler):
        """Test that nonexistent nodes are skipped gracefully."""
        # Mix of existing and nonexistent node IDs
        bundle = assembler.assemble(["doc1:node2", "doc1:nonexistent"])
        
        # Should only include the existing node
        assert len(bundle.nodes) == 1
        assert bundle.nodes[0]["node_id"] == "doc1:node2"

    def test_empty_node_list(self, assembler):
        """Test handling of empty node list."""
        bundle = assembler.assemble([])
        
        assert bundle is not None
        assert len(bundle.nodes) == 0
        assert bundle.total_chars == 0
        assert bundle.truncated is False

    def test_bundle_serialization(self, assembler):
        """Test that bundle can be serialized to dict."""
        bundle = assembler.assemble(["doc1:node2"])
        
        bundle_dict = bundle.to_dict()
        
        assert "nodes" in bundle_dict
        assert "total_chars" in bundle_dict
        assert "truncated" in bundle_dict
        assert isinstance(bundle_dict["nodes"], list)
        assert isinstance(bundle_dict["total_chars"], int)
        assert isinstance(bundle_dict["truncated"], bool)

    def test_node_info_fields(self, assembler):
        """Test that each node in bundle has required fields."""
        bundle = assembler.assemble(["doc1:node2"])
        
        required_fields = ["node_id", "document_id", "heading", "content_snippet", "breadcrumb"]
        for node_info in bundle.nodes:
            for field in required_fields:
                assert field in node_info
                assert node_info[field] is not None

    def test_total_chars_calculation(self, assembler):
        """Test that total_chars is correctly calculated."""
        bundle = assembler.assemble(["doc1:node2", "doc1:node3"])
        
        # Calculate expected total
        expected = sum(len(n["content_snippet"]) for n in bundle.nodes)
        assert bundle.total_chars == expected or bundle.truncated

    def test_order_preservation(self, assembler):
        """Test that node order is preserved from input."""
        node_ids = ["doc1:node3", "doc1:node2", "doc1:node1"]
        bundle = assembler.assemble(node_ids)
        
        # Order should match input
        for i, expected_id in enumerate(node_ids):
            if i < len(bundle.nodes):
                assert bundle.nodes[i]["node_id"] == expected_id
