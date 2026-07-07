"""
Unit tests for Tree Search Engine (Task T-1).

Tests BFS traversal, candidate collection, scoring, and filtering.
"""

import pytest
from src.tree_search import TreeSearchEngine, TreeSearchQuery
from src.candidate_scorer import CandidateScorer


class MockTreeNode:
    """Mock TreeNode for testing."""
    def __init__(self, node_id, document_id, heading, level, parent_id=None, summary="", tags=None):
        self.node_id = node_id
        self.document_id = document_id
        self.heading = heading
        self.level = level
        self.parent_node_id = parent_id
        self.summary = summary
        self.tags = tags or []
        self.content_length = len(summary)
        self.page = 0
        self.offset = 0


class MockTreeStore:
    """Mock tree store that holds nodes in memory."""
    def __init__(self):
        self.nodes = {}  # node_id -> MockTreeNode
        self.trees = {}  # document_id -> list of root node_ids
        self.node_to_children = {}  # node_id -> list of child node_ids
    
    def add_node(self, node):
        """Add a node to the store."""
        self.nodes[node.node_id] = node
        if node.parent_node_id is None:
            # Root node
            if node.document_id not in self.trees:
                self.trees[node.document_id] = []
            self.trees[node.document_id].append(node.node_id)
        
        # Track parent-child relationship
        if node.parent_node_id and node.parent_node_id not in self.node_to_children:
            self.node_to_children[node.parent_node_id] = []
        if node.parent_node_id:
            self.node_to_children[node.parent_node_id].append(node.node_id)
    
    def get_node(self, node_id):
        """Get a node by ID."""
        return self.nodes.get(node_id)
    
    def get_children(self, node_id):
        """Get children of a node."""
        return [self.nodes[cid] for cid in self.node_to_children.get(node_id, [])]
    
    def get_root_nodes(self, document_id):
        """Get root nodes for a document."""
        root_ids = self.trees.get(document_id, [])
        return [self.nodes[rid] for rid in root_ids]
    
    def get_all_nodes_for_document(self, document_id):
        """Get all nodes in a document."""
        return [n for n in self.nodes.values() if n.document_id == document_id]


class TestTreeSearch:
    """Test suite for Tree Search Engine."""
    
    @pytest.fixture
    def tree_store(self):
        """Create a mock tree store with sample data."""
        store = MockTreeStore()
        
        # Build a sample tree:
        # doc-001
        #   ├─ node_0_0: "Product Manual" (root)
        #   ├─ node_1_0: "Chapter 1: Installation"
        #   │  ├─ node_2_0: "System Requirements"
        #   │  └─ node_2_1: "Step-by-step Install"
        #   ├─ node_1_1: "Chapter 2: Troubleshooting"
        #   │  ├─ node_2_2: "Common Issues"
        #   │  └─ node_2_3: "Network Problems"
        #   └─ node_1_2: "Chapter 3: Configuration"
        #      └─ node_2_4: "Advanced Settings"
        
        root = MockTreeNode(
            "doc-001:node_0_0", "doc-001", "Product Manual", 0,
            tags=["product-xyz", "manual"]
        )
        store.add_node(root)
        
        ch1 = MockTreeNode(
            "doc-001:node_1_0", "doc-001", "Chapter 1: Installation", 1, "doc-001:node_0_0",
            tags=["installation"]
        )
        store.add_node(ch1)
        
        ch2 = MockTreeNode(
            "doc-001:node_1_1", "doc-001", "Chapter 2: Troubleshooting", 1, "doc-001:node_0_0",
            tags=["troubleshooting"]
        )
        store.add_node(ch2)
        
        ch3 = MockTreeNode(
            "doc-001:node_1_2", "doc-001", "Chapter 3: Configuration", 1, "doc-001:node_0_0",
            tags=["configuration"]
        )
        store.add_node(ch3)
        
        sec1 = MockTreeNode(
            "doc-001:node_2_0", "doc-001", "System Requirements", 2, "doc-001:node_1_0",
            tags=["installation"]
        )
        store.add_node(sec1)
        
        sec2 = MockTreeNode(
            "doc-001:node_2_1", "doc-001", "Step-by-step Install", 2, "doc-001:node_1_0",
            tags=["installation"]
        )
        store.add_node(sec2)
        
        sec3 = MockTreeNode(
            "doc-001:node_2_2", "doc-001", "Common Issues", 2, "doc-001:node_1_1",
            tags=["troubleshooting"]
        )
        store.add_node(sec3)
        
        sec4 = MockTreeNode(
            "doc-001:node_2_3", "doc-001", "Network Problems", 2, "doc-001:node_1_1",
            tags=["troubleshooting"]
        )
        store.add_node(sec4)
        
        sec5 = MockTreeNode(
            "doc-001:node_2_4", "doc-001", "Advanced Settings", 2, "doc-001:node_1_2",
            tags=["configuration"]
        )
        store.add_node(sec5)
        
        return store
    
    @pytest.fixture
    def search_engine(self, tree_store):
        """Create a TreeSearchEngine with mock store."""
        return TreeSearchEngine(tree_store=tree_store)
    
    def test_bfs_traversal_basic(self, search_engine, tree_store):
        """Test basic BFS traversal from root."""
        root = tree_store.get_root_nodes("doc-001")[0]
        
        # BFS should visit all nodes in breadth-first order
        visited = list(search_engine._bfs_traverse(root, max_depth=3))
        node_ids = [n.node_id for n in visited]
        
        # Should include root and children
        assert "doc-001:node_0_0" in node_ids
        assert "doc-001:node_1_0" in node_ids
        assert "doc-001:node_1_1" in node_ids
        assert "doc-001:node_2_0" in node_ids

    def test_bfs_respects_max_depth(self, search_engine, tree_store):
        """Test that BFS respects max_depth limit."""
        root = tree_store.get_root_nodes("doc-001")[0]
        
        # Traverse with max_depth=1 (only root)
        visited_d1 = list(search_engine._bfs_traverse(root, max_depth=1))
        levels_d1 = [n.level for n in visited_d1]
        assert all(l <= 1 for l in levels_d1)
        
        # Traverse with max_depth=2 (root + children)
        visited_d2 = list(search_engine._bfs_traverse(root, max_depth=2))
        levels_d2 = [n.level for n in visited_d2]
        assert all(l <= 2 for l in levels_d2)
        
        # More nodes should be returned with higher depth
        assert len(visited_d2) > len(visited_d1)

    def test_search_by_keyword(self, search_engine, tree_store):
        """Test search by keyword returns relevant nodes."""
        query = TreeSearchQuery(
            query_id="q1",
            question="How do I install the product?",
            keywords=["install"],
            tag_filters=["installation"],
            max_depth=3,
            max_candidates=20,
        )
        
        result = search_engine.search(query)
        
        assert result is not None
        assert len(result.candidate_nodes) > 0
        # Installation-related nodes should be in results
        node_ids = [n.node_id for n in result.candidate_nodes]
        assert any("node_1_0" in nid or "node_2_0" in nid or "node_2_1" in nid for nid in node_ids)

    def test_search_respects_max_candidates(self, search_engine, tree_store):
        """Test that search respects max_candidates limit."""
        query = TreeSearchQuery(
            query_id="q1",
            question="What is in this manual?",
            keywords=["manual"],
            max_depth=3,
            max_candidates=2,
        )
        
        result = search_engine.search(query)
        
        assert len(result.candidate_nodes) <= 2

    def test_search_by_document_filter(self, search_engine, tree_store):
        """Test search with document_ids filter."""
        # Add another document
        root2 = MockTreeNode(
            "doc-002:node_0_0", "doc-002", "Other Manual", 0,
            tags=["other"]
        )
        tree_store.add_node(root2)
        
        query = TreeSearchQuery(
            query_id="q1",
            question="install",
            keywords=["install"],
            document_ids=["doc-001"],  # Only search doc-001
            max_depth=3,
        )
        
        result = search_engine.search(query)
        
        # All results should be from doc-001
        assert all(n.document_id == "doc-001" for n in result.candidate_nodes)

    def test_candidate_scoring_weights(self, search_engine):
        """Test that candidate scoring applies weights correctly."""
        scorer = CandidateScorer(
            heading_weight=0.4,
            tag_weight=0.3,
            lm_weight=0.3,
        )
        
        node = MockTreeNode(
            "test:node1", "test", "Install Product", 1,
            tags=["installation"]
        )
        
        # Score with all keywords matching
        score = scorer.score_candidate(
            node,
            keyword_matches={"install"},
            tag_matches={"installation"},
            lm_judgment=1.0,
        )
        
        # Score should be high
        assert 0.0 <= score <= 1.0
        assert score > 0.5  # Should be reasonably high

    def test_search_returns_ranked_results(self, search_engine):
        """Test that search results are ranked by relevance score."""
        query = TreeSearchQuery(
            query_id="q1",
            question="install",
            keywords=["install"],
            max_depth=3,
        )
        
        result = search_engine.search(query)
        
        # Results should be in descending order of rank
        if len(result.candidate_nodes) > 1:
            ranks = [n.rank for n in result.candidate_nodes]
            assert ranks == sorted(ranks)  # Should be sorted ascending

    def test_search_query_validation(self):
        """Test that invalid queries are rejected."""
        with pytest.raises(ValueError):
            TreeSearchQuery(
                query_id="",  # Empty ID
                question="test",
                keywords=["test"],
            )
        
        with pytest.raises(ValueError):
            TreeSearchQuery(
                query_id="q1",
                question="test",
                keywords=[],  # Empty keywords
            )

    def test_stability_of_tie_breaking(self, search_engine, tree_store):
        """Test that tie-breaking by node_id is stable."""
        query = TreeSearchQuery(
            query_id="q1",
            question="chapter",
            keywords=["chapter"],
            max_depth=2,
        )
        
        result1 = search_engine.search(query)
        result2 = search_engine.search(query)
        
        # Results should be identical (stable)
        ids1 = [n.node_id for n in result1.candidate_nodes]
        ids2 = [n.node_id for n in result2.candidate_nodes]
        assert ids1 == ids2

    def test_empty_search_results(self, search_engine, tree_store):
        """Test handling of searches with no matches."""
        query = TreeSearchQuery(
            query_id="q1",
            question="nonexistent keyword xyz",
            keywords=["xyz", "nonexistent"],
            max_depth=3,
        )
        
        result = search_engine.search(query)
        
        # Should still return a result, but with empty candidates or low scores
        assert result is not None
        # May have some results due to partial matches or default scoring
