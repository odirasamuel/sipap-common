"""Structured logging module for SIPAP.

Provides JSON-formatted logging with ContextVar-based context propagation.
"""

from sipap_common.logging.redaction import install_phone_masking, mask_phone_numbers
from sipap_common.logging.structured_logger import (
    clear_log_context,
    get_logger,
    set_log_context,
)

__all__ = [
    "clear_log_context",
    "get_logger",
    "install_phone_masking",
    "mask_phone_numbers",
    "set_log_context",
]
