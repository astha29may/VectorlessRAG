"""
Observability & logging infrastructure for Vectorless RAG POC.
Structured logging with correlation IDs and no secrets/PII.
"""

import logging
import sys
import os
from typing import Optional
from datetime import datetime
import uuid


class CorrelationIdFilter(logging.Filter):
    """Logging filter that injects correlation ID into all log records."""
    
    def __init__(self, correlation_id: Optional[str] = None):
        """Initialize with optional correlation ID."""
        super().__init__()
        self.correlation_id = correlation_id or str(uuid.uuid4())[:8]

    def filter(self, record: logging.LogRecord) -> bool:
        """Add correlation_id to log record."""
        record.correlation_id = self.correlation_id
        return True


def setup_logging(
    name: str,
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    correlation_id: Optional[str] = None,
) -> logging.Logger:
    """
    Set up structured logging for a module.
    
    Args:
        name: Logger name (typically __name__)
        log_level: Log level (DEBUG, INFO, WARNING, ERROR)
        log_file: Optional file path for file logging
        correlation_id: Optional correlation ID (auto-generated if not provided)
    
    Returns:
        Configured logger instance.
    """
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level.upper()))

    # Remove existing handlers
    logger.handlers = []

    # Console handler with structured format
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level.upper()))

    # Format: timestamp | level | correlation_id | module | message
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(correlation_id)s | %(name)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_handler.setFormatter(formatter)

    # Add correlation ID filter
    corr_filter = CorrelationIdFilter(correlation_id)
    console_handler.addFilter(corr_filter)
    logger.addFilter(corr_filter)

    logger.addHandler(console_handler)

    # File handler (if requested)
    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        file_handler = logging.FileHandler(log_file, mode="a")
        file_handler.setLevel(getattr(logging, log_level.upper()))
        file_handler.setFormatter(formatter)
        file_handler.addFilter(corr_filter)
        logger.addHandler(file_handler)

    return logger


def create_trace_logger(
    trace_log_file: str,
) -> logging.Logger:
    """
    Create a dedicated logger for structured trace logging (JSONL format).
    Used for recording question/answer/trace events.
    
    Args:
        trace_log_file: Path to trace log file (JSONL format)
    
    Returns:
        Configured logger for trace events.
    """
    os.makedirs(os.path.dirname(trace_log_file), exist_ok=True)
    
    logger = logging.getLogger("trace_logger")
    logger.setLevel(logging.INFO)
    logger.handlers = []
    
    handler = logging.FileHandler(trace_log_file, mode="a")
    handler.setLevel(logging.INFO)
    
    # JSONL format (one JSON object per line)
    # We'll use a simple format here; actual JSON is handled by callers
    formatter = logging.Formatter("%(message)s")
    handler.setFormatter(formatter)
    
    logger.addHandler(handler)
    return logger
