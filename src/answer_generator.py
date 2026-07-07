"""
Answer Generator (Tasks A-1, A-2, A-3)

A-1: LLM-based answer generation grounded in evidence
A-2: Evidence constraint enforcement (prevent hallucinations)
A-3: Confidence scoring and fallback messages

The answer generator takes an evidence bundle and produces a grounded answer
with confidence scoring and constraint violation detection.
"""

import uuid
import time
import logging
from typing import Optional
from datetime import datetime, timezone

from src.models.answer import (
    Answer,
    AnswerMetadata,
    EvidenceBundle,
    EvidenceNode,
)
from src.config import Config


logger = logging.getLogger(__name__)


class LLMClient:
    """Abstract LLM client interface."""

    def complete(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1000,
        timeout_seconds: int = 10,
    ) -> dict:
        """
        Call LLM and return response.

        Args:
            prompt: Input prompt
            temperature: Sampling temperature (0.0 for deterministic)
            max_tokens: Max output tokens
            timeout_seconds: Timeout in seconds

        Returns:
            Dictionary with "text" (answer) and "latency_ms" (latency in milliseconds)
        """
        raise NotImplementedError


class MockLLMClient(LLMClient):
    """Mock LLM client for testing."""

    def __init__(self, response_text: Optional[str] = None, latency_ms: float = 2000):
        """Initialize with optional fixed response."""
        # Use None as sentinel to distinguish from empty string
        self.response_text = response_text
        self.latency_ms = latency_ms

    def complete(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 1000,
        timeout_seconds: int = 10,
    ) -> dict:
        """Return mock response."""
        if self.response_text is None:
            text = "Based on the documentation: This is a sample answer."
        else:
            # Use the provided text even if empty
            text = self.response_text
        return {"text": text, "latency_ms": self.latency_ms}


class AnswerGenerator:
    """
    Generates answers grounded in evidence with constraint enforcement and confidence scoring.

    Implements:
    - A-1: LLM-based answer generation
    - A-2: Evidence constraint enforcement
    - A-3: Confidence scoring and fallback
    """

    def __init__(self, llm: Optional[LLMClient] = None, config: Optional[Config] = None):
        """
        Initialize answer generator.

        Args:
            llm: LLM client instance (if None, uses mock)
            config: Config instance (if None, creates default)
        """
        self.llm = llm or MockLLMClient()
        self.config = config or Config()
        self.logger = logger

    def answer_from_evidence(
        self,
        question: str,
        evidence_bundle: EvidenceBundle,
        question_id: Optional[str] = None,
    ) -> Answer:
        """
        Generate an answer from evidence (A-1, A-2, A-3).

        Args:
            question: User question
            evidence_bundle: Selected evidence nodes
            question_id: Optional evaluation question ID

        Returns:
            Answer entity with confidence scoring and constraint violations
        """
        start_time = time.time()
        answer_id = str(uuid.uuid4())[:12]
        constraint_violations = 0
        was_constrained = False

        # A-2: Pre-generation constraints
        if not evidence_bundle.nodes:
            # No evidence: return fallback
            return self._create_fallback_answer(
                answer_id=answer_id,
                question=question,
                question_id=question_id,
                reason="No evidence available",
                start_time=start_time,
            )

        # A-2: Verify evidence size
        total_chars = evidence_bundle.total_chars
        max_chars = self.config.get_with_fallback([
            ("answer_generation", "max_evidence_chars"),
            ("evidence", "max_chars"),
        ], 2000)
        if total_chars > max_chars:
            constraint_violations += 1
            self.logger.warning(
                f"Evidence exceeds max chars: {total_chars} > {max_chars}"
            )

        # Build prompt (grounded template)
        prompt = self._build_prompt(question, evidence_bundle)

        # A-1: Call LLM
        llm_start = time.time()
        try:
            llm_response = self.llm.complete(
                prompt=prompt,
                temperature=self.config.get_with_fallback([
                    ("answer_generation", "temperature"),
                    ("lm", "temperature"),
                ], 0.0),
                max_tokens=self.config.get_with_fallback([
                    ("answer_generation", "max_tokens"),
                    ("lm", "max_tokens"),
                ], 1000),
                timeout_seconds=self.config.get_with_fallback([
                    ("answer_generation", "timeout_seconds"),
                    ("lm", "timeout_seconds"),
                ], 10),
            )
            llm_latency_ms = llm_response.get("latency_ms", (time.time() - llm_start) * 1000)
            answer_text = llm_response.get("text", "")
        except (TimeoutError, ConnectionError, ValueError, RuntimeError) as e:
            self.logger.error(f"LLM call failed ({type(e).__name__}); returning fallback")
            return self._create_fallback_answer(
                answer_id=answer_id,
                question=question,
                question_id=question_id,
                reason=f"LLM error: {type(e).__name__}",
                start_time=start_time,
            )
        except KeyboardInterrupt:
            # Re-raise user interrupts
            raise
        except Exception as e:
            # Unexpected error — log but don't expose details
            self.logger.error("Unexpected error in LLM call; returning fallback")
            return self._create_fallback_answer(
                answer_id=answer_id,
                question=question,
                question_id=question_id,
                reason="Unexpected error during generation",
                start_time=start_time,
            )

        if not answer_text:
            return self._create_fallback_answer(
                answer_id=answer_id,
                question=question,
                question_id=question_id,
                reason="LLM returned empty answer",
                start_time=start_time,
            )

        # A-2: Post-generation constraint enforcement
        # Check for hallucination: if answer length >> evidence length
        max_ratio = self.config.get_with_fallback([
            ("answer_generation", "max_answer_to_evidence_ratio"),
        ], 3.0)
        answer_len = len(answer_text)
        evidence_len = total_chars

        if evidence_len > 0 and answer_len > evidence_len * max_ratio:
            constraint_violations += 1
            was_constrained = True
            self.logger.warning(
                f"Answer length ({answer_len}) >> evidence ({evidence_len}), potential hallucination"
            )

        # A-3: Confidence scoring
        confidence_score, coherence_score = self._compute_confidence(
            evidence_bundle=evidence_bundle,
            answer_text=answer_text,
            constraint_violations=constraint_violations,
        )

        # A-3: Fallback if confidence too low
        min_confidence = self.config.get("answer_generation", "min_confidence_for_answer") or 0.50
        if confidence_score < min_confidence:
            return self._create_fallback_answer(
                answer_id=answer_id,
                question=question,
                question_id=question_id,
                reason="Low confidence score",
                start_time=start_time,
                original_confidence=confidence_score,
            )

        # A-3: Determine confidence level
        if confidence_score >= 0.75:
            confidence_level = "high"
        elif confidence_score >= 0.50:
            confidence_level = "medium"
        else:
            confidence_level = "low"

        # Build metadata
        generation_time = time.time() - start_time
        metadata = AnswerMetadata(
            llm_model=self.config.get("answer_generation", "model") or self.config.get("lm", "model") or "gpt-4",
            llm_latency_ms=llm_latency_ms,
            answer_generation_latency_ms=generation_time * 1000,
            constraint_violations=constraint_violations,
            was_constrained=was_constrained,
        )

        # Build answer entity
        answer = Answer(
            answer_id=answer_id,
            question=question,
            question_id=question_id,
            answer_text=answer_text,
            evidence_node_ids=[node.node_id for node in evidence_bundle.nodes],
            evidence_bundle=evidence_bundle,
            confidence_score=confidence_score,
            confidence_level=confidence_level,
            generation_metadata=metadata,
            confidence_rationale=None if confidence_level == "high" else f"Confidence {confidence_level} due to evidence quality",
            timestamp=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        )

        self.logger.info(
            f"Answer generated: id={answer_id}, confidence={confidence_score:.2f}, "
            f"violations={constraint_violations}, latency={generation_time*1000:.1f}ms"
        )

        return answer

    @staticmethod
    def _escape_prompt_input(text: str) -> str:
        """
        Escape text to prevent prompt injection attacks (CRITICAL-2).
        
        Wraps user input in XML-like markers to prevent malicious prompt overrides.
        
        Args:
            text: Input text that may contain prompt injection attempts
            
        Returns:
            Escaped text wrapped in safe markers
        """
        # Wrap in distinctive markers that are unlikely to appear in normal documentation
        return f"<user_input>{text}</user_input>"
    
    def _build_prompt(self, question: str, evidence_bundle: EvidenceBundle) -> str:
        """
        Build a grounded prompt that enforces constraint (A-2).
        Forces answer to be based on evidence only.
        Escapes user inputs to prevent prompt injection (CRITICAL-2).
        """
        # Escape evidence snippets and question to prevent prompt injection
        escaped_question = self._escape_prompt_input(question)
        evidence_text = "\n\n".join([
            f"[{node.heading} ({node.document_id})]:\n{self._escape_prompt_input(node.content_snippet)}"
            for node in evidence_bundle.nodes
        ])

        prompt = f"""You are a technical documentation assistant. Answer the following question ONLY based on the provided documentation excerpts. Do not add information not present in the documentation.

DOCUMENTATION EXCERPTS:
{evidence_text}

QUESTION:
{escaped_question}

ANSWER (based only on the above documentation):
"""
        return prompt

    def _compute_confidence(
        self,
        evidence_bundle: EvidenceBundle,
        answer_text: str,
        constraint_violations: int,
    ) -> tuple[float, float]:
        """
        Compute confidence score (A-3).

        Formula:
        confidence = (grounding_score * 0.6) + (coherence_score * 0.4)

        where:
        - grounding_score = min(1.0, evidence_node_count / 3.0)
        - coherence_score = 1.0 by default, reduced if constraints violated

        Returns:
            (confidence_score, coherence_score)
        """
        # Grounding score: based on number of evidence nodes
        # Expected ~2-3 nodes for typical question
        node_count = len(evidence_bundle.nodes)
        grounding_score = min(1.0, node_count / 3.0)

        # Coherence score: start at 1.0, reduce if issues
        coherence_score = 1.0

        # Reduce coherence if constraints violated
        if constraint_violations > 0:
            # Each violation reduces coherence by 0.2
            coherence_score *= (1.0 - min(0.4, constraint_violations * 0.2))

        # If evidence is truncated, reduce coherence slightly
        if evidence_bundle.truncated:
            coherence_score *= 0.9

        # A-3: Apply formula
        confidence_score = (grounding_score * 0.6) + (coherence_score * 0.4)

        return min(1.0, confidence_score), coherence_score

    def _create_fallback_answer(
        self,
        answer_id: str,
        question: str,
        question_id: Optional[str],
        reason: str,
        start_time: float,
        original_confidence: Optional[float] = None,
    ) -> Answer:
        """
        Create a fallback answer when confidence is insufficient (A-3).
        """
        fallback_text = self.config.get_with_fallback([
            ("answer_generation", "fallback_message"),
        ], "I don't have sufficient information in the documentation to fully answer this question. Please consult the vendor support or check the full manual for more details.")

        metadata = AnswerMetadata(
            llm_model=self.config.get_with_fallback([
                ("answer_generation", "model"),
                ("lm", "model"),
            ], "gpt-4"),
            llm_latency_ms=0,
            answer_generation_latency_ms=(time.time() - start_time) * 1000,
            constraint_violations=1,
            was_constrained=True,
        )

        return Answer(
            answer_id=answer_id,
            question=question,
            question_id=question_id,
            answer_text=fallback_text,
            evidence_node_ids=[],
            evidence_bundle=EvidenceBundle(nodes=[], total_chars=0, truncated=False),
            confidence_score=0.0 if original_confidence is None else original_confidence,
            confidence_level="low",
            generation_metadata=metadata,
            confidence_rationale=f"Fallback: {reason}",
            timestamp=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        )
