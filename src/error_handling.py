"""
Error Handling Framework (Task O-3).

Defines error types, handling strategies, and fallback messages.
Ensures graceful degradation when failures occur in the pipeline.
"""

import logging
from typing import Optional, Any, Dict
from enum import Enum


class ErrorType(Enum):
    """Categorized error types."""
    PDF_PARSE_ERROR = "pdf_parse_error"
    LLM_TIMEOUT = "llm_timeout"
    MISSING_NODES = "missing_nodes"
    INVALID_INPUT = "invalid_input"
    SEARCH_FAILURE = "search_failure"
    UNKNOWN = "unknown"


class PipelineError(Exception):
    """Base exception for pipeline errors."""
    def __init__(
        self,
        error_type: ErrorType,
        message: str,
        context: Optional[Dict[str, Any]] = None,
    ):
        self.error_type = error_type
        self.message = message
        self.context = context or {}
        super().__init__(message)


class ErrorHandler:
    """
    Handles errors in the pipeline with fallbacks and graceful degradation.
    
    Strategy:
    - PDF parse failure → fallback to page-level nodes
    - LLM timeout → return partial answer with low confidence
    - Missing nodes → continue with fewer candidates
    - Always return structured response (never crash)
    """
    
    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize error handler.
        
        Args:
            logger: Optional logger instance for error logging
        """
        self.logger = logger or logging.getLogger(__name__)
    
    def handle_pdf_parse_error(
        self,
        pdf_path: str,
        error: Exception,
        fallback_strategy: str = "page_level",
    ) -> Dict[str, Any]:
        """
        Handle PDF parsing failures.
        
        Args:
            pdf_path: Path to PDF file that failed to parse
            error: The exception that occurred
            fallback_strategy: How to handle (e.g., 'page_level', 'skip')
            
        Returns:
            Dict with fallback result or error metadata
        """
        self.logger.error(
            f"PDF parse error for {pdf_path}: {str(error)}",
            extra={"error_type": ErrorType.PDF_PARSE_ERROR.value},
        )
        
        if fallback_strategy == "page_level":
            return {
                "status": "degraded",
                "fallback": "page_level_nodes",
                "message": f"Unable to extract hierarchical structure; using page-level nodes.",
            }
        else:
            return {
                "status": "error",
                "message": f"PDF parsing failed and no fallback available.",
            }
    
    def handle_llm_timeout(
        self,
        question: str,
        timeout_seconds: float,
        partial_result: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Handle LLM timeout during answer generation.
        
        Args:
            question: Original question
            timeout_seconds: Timeout threshold
            partial_result: Partial result if available
            
        Returns:
            Dict with fallback answer and confidence
        """
        self.logger.warning(
            f"LLM timeout after {timeout_seconds}s for question: {question[:100]}",
            extra={"error_type": ErrorType.LLM_TIMEOUT.value},
        )
        
        return {
            "status": "degraded",
            "confidence": 0.3,
            "message": "The system took too long to generate a complete answer. "
                      "Please try rephrasing your question.",
            "partial_result": partial_result,
        }
    
    def handle_missing_nodes(
        self,
        node_ids: list,
        missing: list,
        available_count: int,
    ) -> Dict[str, Any]:
        """
        Handle case where some retrieved nodes are missing from store.
        
        Args:
            node_ids: Requested node IDs
            missing: Node IDs that were not found
            available_count: Number of available nodes
            
        Returns:
            Dict indicating degraded operation and available nodes
        """
        self.logger.warning(
            f"Missing {len(missing)} nodes out of {len(node_ids)} requested. "
            f"Continuing with {available_count} available nodes.",
            extra={"error_type": ErrorType.MISSING_NODES.value},
        )
        
        return {
            "status": "degraded",
            "requested_count": len(node_ids),
            "available_count": available_count,
            "missing_count": len(missing),
            "message": f"Some evidence nodes were not found. "
                      f"Using {available_count} available nodes.",
        }
    
    def handle_invalid_input(self, field: str, value: Any, reason: str) -> Dict[str, Any]:
        """
        Handle invalid input validation failures.
        
        Args:
            field: Field name that failed validation
            value: Invalid value
            reason: Reason for validation failure
            
        Returns:
            Dict with error details
        """
        self.logger.error(
            f"Invalid input: {field}={value} ({reason})",
            extra={"error_type": ErrorType.INVALID_INPUT.value},
        )
        
        return {
            "status": "error",
            "field": field,
            "reason": reason,
            "message": f"Invalid input for {field}: {reason}",
        }
    
    def handle_search_failure(
        self,
        query: str,
        error: Exception,
        fallback_count: int = 0,
    ) -> Dict[str, Any]:
        """
        Handle tree search failures.
        
        Args:
            query: Search query that failed
            error: Exception that occurred
            fallback_count: Number of fallback results available
            
        Returns:
            Dict with error handling result
        """
        self.logger.error(
            f"Search failure for query '{query[:100]}': {str(error)}",
            extra={"error_type": ErrorType.SEARCH_FAILURE.value},
        )
        
        if fallback_count > 0:
            return {
                "status": "degraded",
                "fallback_count": fallback_count,
                "message": f"Primary search failed. Using {fallback_count} fallback results.",
            }
        else:
            return {
                "status": "error",
                "message": "Search failed and no fallback results available.",
            }
    
    def wrap_with_fallback(
        self,
        func,
        *args,
        fallback_result=None,
        error_type: Optional[ErrorType] = None,
        **kwargs
    ) -> Any:
        """
        Wrap a function call with error handling and fallback.
        
        Args:
            func: Function to call
            *args, **kwargs: Arguments to pass to function
            fallback_result: Value to return on error
            error_type: Optional error type for logging
            
        Returns:
            Result of function or fallback result on error
        """
        try:
            return func(*args, **kwargs)
        except Exception as e:
            self.logger.error(
                f"Error in {func.__name__}: {str(e)}",
                extra={"error_type": error_type.value if error_type else ErrorType.UNKNOWN.value},
            )
            return fallback_result


class FallbackMessages:
    """Standard fallback messages for degraded operation."""
    
    PARSE_FAILED = (
        "We couldn't parse the document structure completely. "
        "Results are based on available content."
    )
    
    LLM_TIMEOUT = (
        "The system took too long to generate an answer. "
        "Please try a simpler question or check your connection."
    )
    
    NO_RESULTS = (
        "No relevant information found. Please try different keywords."
    )
    
    PARTIAL_RESULTS = (
        "Limited information available. The answer is based on partial data."
    )
    
    RETRY_LATER = (
        "The system is temporarily unavailable. Please try again in a few moments."
    )
