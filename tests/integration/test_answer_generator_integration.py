"""
Integration tests for answer_generator.py
Tests end-to-end workflows with realistic scenarios (A-1, A-2, A-3).
"""

import pytest
from unittest.mock import Mock, patch
import json

from src.answer_generator import AnswerGenerator, MockLLMClient
from src.models.answer import EvidenceBundle, EvidenceNode, Answer
from src.config import Config


class TestAnswerGeneratorIntegration:
    """Integration tests for answer generator with realistic scenarios."""

    @pytest.fixture
    def realistic_evidence(self):
        """Create realistic evidence for integration testing."""
        return EvidenceBundle(
            nodes=[
                EvidenceNode(
                    node_id="hitachi-ref:node_1_0",
                    document_id="hitachi-ref",
                    heading="Installation Overview",
                    content_snippet="The Hitachi equipment installation process consists of several critical steps: first, prepare the physical space with appropriate power supply (220V, 30A minimum) and cooling capacity. Then, unpack the unit carefully from its protective casing and inspect for any shipping damage.",
                    breadcrumb="Product Reference Manual > Chapter 1: Installation Overview",
                ),
                EvidenceNode(
                    node_id="hitachi-ref:node_2_1",
                    document_id="hitachi-ref",
                    heading="System Requirements",
                    content_snippet="Minimum system requirements: 64-bit processor (Intel i7/AMD Ryzen 7 or equivalent), 32GB RAM minimum (64GB recommended for production), SSD storage with at least 500GB free space (1TB recommended), and a stable internet connection with at least 10Mbps bandwidth.",
                    breadcrumb="Product Reference Manual > Chapter 2: Installation > System Requirements",
                ),
                EvidenceNode(
                    node_id="hitachi-ref:node_2_2",
                    document_id="hitachi-ref",
                    heading="Pre-Installation Checklist",
                    content_snippet="Before installation begins, verify: (1) Power supply is available and grounded; (2) Room temperature is between 15-25°C; (3) All required cables and adapters are present; (4) Backup of existing configuration is complete; (5) Network connectivity has been tested.",
                    breadcrumb="Product Reference Manual > Chapter 2: Installation > Pre-Installation Checklist",
                ),
            ],
            total_chars=1200,
            truncated=False,
        )

    def test_end_to_end_answer_generation_with_good_evidence(self, realistic_evidence):
        """Integration: Generate answer from realistic evidence."""
        llm = MockLLMClient(
            response_text="Based on the documentation, to install the Hitachi equipment: 1) Prepare your physical space with adequate power (220V, 30A) and cooling. 2) Check system requirements: 64-bit processor, 32GB RAM minimum (64GB recommended), and 500GB SSD. 3) Complete the pre-installation checklist including power verification, temperature check, cable inspection, and network testing. 4) Unpack the unit carefully and inspect for any damage. 5) Proceed with the installation steps detailed in the manual."
        )
        gen = AnswerGenerator(llm=llm)

        question = "What are the steps to install the Hitachi equipment?"
        answer = gen.answer_from_evidence(
            question=question,
            evidence_bundle=realistic_evidence,
            question_id="eval-installation-001",
        )

        # Verify answer structure and quality
        assert answer.answer_id is not None
        assert answer.question == question
        assert answer.answer_text is not None
        assert len(answer.answer_text) > 0
        assert len(answer.evidence_node_ids) == 3
        assert answer.confidence_score >= 0.70  # Should be high with 3 nodes
        assert answer.confidence_level == "high"
        assert answer.generation_metadata.constraint_violations == 0
        assert not answer.generation_metadata.was_constrained

    def test_end_to_end_with_hallucination_detection(self):
        """Integration: Detect and flag hallucination in answer."""
        evidence = EvidenceBundle(
            nodes=[
                EvidenceNode(
                    node_id="doc:node_1",
                    document_id="doc",
                    heading="Brief Info",
                    content_snippet="This is a short snippet.",
                    breadcrumb="Manual > Brief",
                )
            ],
            total_chars=50,
            truncated=False,
        )

        # LLM returns very long answer from minimal evidence
        llm = MockLLMClient(
            response_text="This is a very detailed answer " * 100 + "that provides extensive information not present in the documentation."
        )
        gen = AnswerGenerator(llm=llm)

        answer = gen.answer_from_evidence(
            question="Tell me everything about this?",
            evidence_bundle=evidence,
        )

        # Should detect hallucination
        assert answer.generation_metadata.constraint_violations > 0
        # Confidence should be lower due to constraint violation
        assert answer.confidence_score < 0.75

    def test_end_to_end_with_empty_evidence(self):
        """Integration: Gracefully handle empty evidence with fallback."""
        empty_evidence = EvidenceBundle(nodes=[], total_chars=0, truncated=False)
        llm = MockLLMClient()
        gen = AnswerGenerator(llm=llm)

        answer = gen.answer_from_evidence(
            question="How do I use this product?",
            evidence_bundle=empty_evidence,
        )

        # Should return fallback
        assert answer.confidence_score < 0.50
        assert answer.confidence_level == "low"
        assert answer.evidence_node_ids == []
        assert "sufficient information" in answer.answer_text.lower()

    def test_end_to_end_confidence_score_formula_validation(self):
        """Integration: Verify confidence scoring formula with different node counts."""
        # Test with 1 node
        evidence_1 = EvidenceBundle(
            nodes=[
                EvidenceNode(
                    node_id="doc:n1",
                    document_id="doc",
                    heading="H1",
                    content_snippet="Content",
                    breadcrumb="M > H1",
                )
            ],
            total_chars=100,
        )
        gen = AnswerGenerator(llm=MockLLMClient())
        answer1 = gen.answer_from_evidence("Q?", evidence_1)
        
        # Expected grounding: min(1.0, 1/3) = 0.333
        # Expected confidence: 0.333 * 0.6 + 1.0 * 0.4 = 0.2 + 0.4 = 0.6
        assert 0.55 <= answer1.confidence_score <= 0.65

        # Test with 3 nodes
        evidence_3 = EvidenceBundle(
            nodes=[
                EvidenceNode(node_id=f"doc:n{i}", document_id="doc", heading=f"H{i}", 
                            content_snippet=f"Content {i}", breadcrumb=f"M > H{i}")
                for i in range(3)
            ],
            total_chars=300,
        )
        answer3 = gen.answer_from_evidence("Q?", evidence_3)
        
        # Expected grounding: min(1.0, 3/3) = 1.0
        # Expected confidence: 1.0 * 0.6 + 1.0 * 0.4 = 1.0
        assert answer3.confidence_score >= 0.95

    def test_end_to_end_json_serialization(self, realistic_evidence):
        """Integration: Answer can be serialized and deserialized."""
        llm = MockLLMClient()
        gen = AnswerGenerator(llm=llm)

        answer1 = gen.answer_from_evidence(
            question="How do I install?",
            evidence_bundle=realistic_evidence,
            question_id="eval-001",
        )

        # Serialize to JSON
        json_str = answer1.to_json()
        assert isinstance(json_str, str)
        assert len(json_str) > 0

        # Deserialize back
        answer2 = Answer.from_json(json_str)

        # Verify all fields match
        assert answer2.answer_id == answer1.answer_id
        assert answer2.question == answer1.question
        assert answer2.answer_text == answer1.answer_text
        assert answer2.confidence_score == answer1.confidence_score
        assert answer2.confidence_level == answer1.confidence_level
        assert len(answer2.evidence_node_ids) == len(answer1.evidence_node_ids)

    def test_end_to_end_latency_measurement(self, realistic_evidence):
        """Integration: Latency is properly measured and recorded."""
        llm = MockLLMClient(latency_ms=2500)
        gen = AnswerGenerator(llm=llm)

        answer = gen.answer_from_evidence(
            question="Install?",
            evidence_bundle=realistic_evidence,
        )

        # Verify latencies are recorded
        assert answer.generation_metadata.llm_latency_ms > 0
        assert answer.generation_metadata.answer_generation_latency_ms > 0
        # LLM latency should be close to mocked value
        assert answer.generation_metadata.llm_latency_ms >= 2500

    def test_configuration_loading(self):
        """Integration: Config is loaded and applied correctly."""
        config = Config()

        # Verify key config values exist
        assert config.get("lm", "temperature") == 0.0
        assert config.get("lm", "max_tokens") == 500

    def test_end_to_end_with_truncated_evidence(self):
        """Integration: Truncated evidence is handled with adjusted confidence."""
        truncated_evidence = EvidenceBundle(
            nodes=[
                EvidenceNode(
                    node_id="doc:n1",
                    document_id="doc",
                    heading="H1",
                    content_snippet="Content snippet [...]",
                    breadcrumb="M > H1",
                ),
            ],
            total_chars=500,
            truncated=True,  # Evidence was truncated
        )

        llm = MockLLMClient()
        gen = AnswerGenerator(llm=llm)

        answer = gen.answer_from_evidence("Q?", truncated_evidence)

        # Confidence should be lower due to truncation
        # Coherence reduced by 0.9 due to truncation
        # Expected: min(1.0, 1/3)*0.6 + (1.0*0.9)*0.4 = 0.2 + 0.36 = 0.56
        assert answer.confidence_score < 0.65


class TestAnswerGeneratorErrorHandling:
    """Tests for error handling and edge cases."""

    def test_llm_failure_returns_fallback(self):
        """Handle LLM call failure gracefully."""
        # Create a mock that raises an exception
        bad_llm = Mock()
        bad_llm.complete.side_effect = RuntimeError("LLM endpoint unreachable")

        gen = AnswerGenerator(llm=bad_llm)

        evidence = EvidenceBundle(
            nodes=[
                EvidenceNode(
                    node_id="doc:n1",
                    document_id="doc",
                    heading="H1",
                    content_snippet="Content",
                    breadcrumb="M > H1",
                )
            ],
            total_chars=100,
        )

        answer = gen.answer_from_evidence("Q?", evidence)

        # Should return fallback with low confidence
        assert answer.confidence_level == "low"
        assert "sufficient information" in answer.answer_text.lower()

    def test_empty_llm_response(self):
        """Handle empty LLM response."""
        llm = MockLLMClient(response_text="")
        gen = AnswerGenerator(llm=llm)

        evidence = EvidenceBundle(
            nodes=[
                EvidenceNode(
                    node_id="doc:n1",
                    document_id="doc",
                    heading="H1",
                    content_snippet="Content",
                    breadcrumb="M > H1",
                )
            ],
            total_chars=100,
        )

        answer = gen.answer_from_evidence("Q?", evidence)

        # Should return fallback for empty response
        assert answer.confidence_level == "low"
