"""Mask phone numbers in log output.

Owner decision (2026-11-28): logs show a phone number only by its last four
digits, enough to follow one user's request and not enough to identify them.

A phone number here is a run of 8 to 15 digits that follows ``+`` or its URL
encoding ``%2B`` (so ``whatsapp:+234…`` and Twilio's form bodies are covered).
Fixture ids, dates, odds and prices never follow a ``+``, so they are left alone.

Masking is applied to formatted output, not to the message alone, so it also
covers arguments, exception text, ``extra`` fields and log context.
"""

import logging
import re

_PHONE = re.compile(r"(?:\+|%2[Bb])\d{4,11}(\d{4})(?!\d)")


def mask_phone_numbers(text: str) -> str:
    """Return ``text`` with every phone number cut to ``+…`` and its last four digits."""
    if not text:
        return text
    return _PHONE.sub(lambda m: "+…" + m.group(1), text)


class MaskingFormatter(logging.Formatter):
    """Wraps another formatter and masks phone numbers in what it produces."""

    def __init__(self, inner: logging.Formatter | None = None) -> None:
        super().__init__()
        self.inner = inner or logging.Formatter()

    def format(self, record: logging.LogRecord) -> str:
        return mask_phone_numbers(self.inner.format(record))


def install_phone_masking() -> None:
    """Mask phone numbers on every handler of the root logger.

    Call once after logging is configured (for example after
    ``logging.basicConfig``). Records from every module reach the root
    handlers, so this covers the whole process. Calling it again changes
    nothing. JSON handlers made by ``get_logger`` mask by themselves.
    """
    for handler in logging.getLogger().handlers:
        if not isinstance(handler.formatter, MaskingFormatter):
            handler.setFormatter(MaskingFormatter(handler.formatter))
