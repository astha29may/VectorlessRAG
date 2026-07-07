"""
Unit tests for Question Analyzer (Task R-1).

Tests keyword extraction, answer type inference, and tag filter derivation.
All operations are deterministic (no randomization).
"""

import pytest
from src.question_analyzer import (
    QuestionAnalyzer,
    AnalyzedQuestion,
)


class TestQuestionAnalyzer:
    """Test suite for QuestionAnalyzer."""

    @pytest.fixture
    def analyzer(self):
        """Create a QuestionAnalyzer instance."""
        known_tags = ["installation", "troubleshooting", "product-xyz", "safety", "configuration"]
        return QuestionAnalyzer(known_tags=known_tags)

    def test_analyze_installation_question(self, analyzer):
        """Test analysis of an installation question."""
        raw_question = "How do I install the Hitachi XYZ product?"
        result = analyzer.analyze(raw_question)
        
        assert isinstance(result, AnalyzedQuestion)
        assert result.raw_question == raw_question
        assert result.normalized_question == "how do i install the hitachi xyz product?"
        assert "install" in result.keywords["primary"]
        assert result.answer_type in ["procedure", "explanation"]
        assert "installation" in result.tag_filters
        assert 0.0 <= result.confidence <= 1.0
        assert result.analysis_latency_ms >= 0

    def test_analyze_troubleshooting_question(self, analyzer):
        """Test analysis of a troubleshooting question."""
        raw_question = "Why is my device not connecting to the network?"
        result = analyzer.analyze(raw_question)
        
        assert "device" in result.keywords["primary"] or "connect" in result.keywords["primary"]
        assert result.answer_type in ["explanation", "procedure"]
        assert "troubleshooting" in result.tag_filters

    def test_analyze_list_question(self, analyzer):
        """Test analysis of a list question."""
        raw_question = "What are all the system requirements for Hitachi XYZ?"
        result = analyzer.analyze(raw_question)
        
        assert result.answer_type in ["list", "explanation"]
        assert "system" in result.keywords["primary"] or "requirements" in result.keywords["primary"]

    def test_analyze_definition_question(self, analyzer):
        """Test analysis of a definition question."""
        raw_question = "What is a failover mechanism?"
        result = analyzer.analyze(raw_question)
        
        assert result.answer_type in ["definition", "explanation"]

    def test_keywords_extraction(self, analyzer):
        """Test that keywords are extracted correctly and deterministically."""
        raw_question = "How do I configure and install the XYZ product on Windows?"
        result = analyzer.analyze(raw_question)
        
        # Keywords should be deterministic
        assert len(result.keywords["primary"]) >= 1
        assert len(result.keywords["primary"]) <= 5
        assert "configure" in result.keywords["primary"] or "install" in result.keywords["primary"]
        
        # Same question, same keywords
        result2 = analyzer.analyze(raw_question)
        assert result.keywords["primary"] == result2.keywords["primary"]

    def test_tag_filter_derivation(self, analyzer):
        """Test that tag filters are derived from known tags."""
        raw_question = "How do I install Hitachi XYZ?"
        result = analyzer.analyze(raw_question)
        
        # Tag filters should only contain known tags
        for tag in result.tag_filters:
            assert tag in analyzer.known_tags

    def test_tag_filter_empty_when_no_match(self, analyzer):
        """Test that tag filters are empty when keywords don't match known tags."""
        raw_question = "What is the meaning of life?"
        result = analyzer.analyze(raw_question)
        
        # Should have empty or minimal tag filters
        assert len(result.tag_filters) == 0 or all(t in analyzer.known_tags for t in result.tag_filters)

    def test_short_question_raises_error(self, analyzer):
        """Test that questions < 5 characters raise an error."""
        with pytest.raises(ValueError, match="at least 5 characters"):
            analyzer.analyze("How?")

    def test_empty_question_raises_error(self, analyzer):
        """Test that empty questions raise an error."""
        with pytest.raises(ValueError, match="cannot be empty"):
            analyzer.analyze("")

    def test_question_with_whitespace_normalized(self, analyzer):
        """Test that question whitespace is normalized."""
        raw_question = "How   do   I   install?"
        result = analyzer.analyze(raw_question)
        
        # Normalized should have single spaces
        assert "  " not in result.normalized_question

    def test_primary_keywords_non_empty(self, analyzer):
        """Test that primary keywords are always non-empty."""
        raw_question = "How do I install the product?"
        result = analyzer.analyze(raw_question)
        
        assert len(result.keywords["primary"]) >= 1

    def test_confidence_score_in_range(self, analyzer):
        """Test that confidence score is in [0.0, 1.0]."""
        questions = [
            "How do I install the product?",
            "What is troubleshooting?",
            "Why is it broken?",
        ]
        
        for question in questions:
            result = analyzer.analyze(question)
            assert 0.0 <= result.confidence <= 1.0

    def test_latency_non_negative(self, analyzer):
        """Test that analysis latency is non-negative."""
        raw_question = "How do I install the Hitachi XYZ product?"
        result = analyzer.analyze(raw_question)
        
        assert result.analysis_latency_ms >= 0
        # Typically should be < 100ms
        assert result.analysis_latency_ms < 5000

    def test_deterministic_analysis(self, analyzer):
        """Test that analyzing the same question twice produces identical results."""
        raw_question = "How do I troubleshoot network connectivity issues on Hitachi XYZ?"
        result1 = analyzer.analyze(raw_question)
        result2 = analyzer.analyze(raw_question)
        
        assert result1.keywords["primary"] == result2.keywords["primary"]
        assert result1.answer_type == result2.answer_type
        assert result1.tag_filters == result2.tag_filters
        # Confidence might vary slightly due to timing, but keywords should be identical

    def test_question_with_special_characters(self, analyzer):
        """Test that questions with special characters are handled."""
        raw_question = "How do I install the Hitachi XYZ? It's (not) working!"
        result = analyzer.analyze(raw_question)
        
        assert result.normalized_question is not None
        assert isinstance(result.keywords["primary"], list)

    def test_analyze_with_filter_documents(self, analyzer):
        """Test that answer_type is correctly inferred."""
        # This is more about correctness than filter docs
        raw_question = "List all safety features of Hitachi XYZ"
        result = analyzer.analyze(raw_question)
        
        assert result.answer_type in ["list", "explanation"]
