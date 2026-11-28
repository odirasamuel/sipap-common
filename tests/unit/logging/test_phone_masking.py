"""Phone numbers in logs are cut to their last four digits (owner decision 2026-11-28)."""

import io
import json
import logging

import pytest

from sipap_common.logging import (
    clear_log_context,
    get_logger,
    install_phone_masking,
    mask_phone_numbers,
    set_log_context,
)
from sipap_common.logging.redaction import MaskingFormatter


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Flow trigger sent to +2348012345678", "Flow trigger sent to +…5678"),
        ("To: whatsapp:+447911123456 ok", "To: whatsapp:+…3456 ok"),
        ("From=whatsapp%3A%2B2348012345678&Body=hi", "From=whatsapp%3A+…5678&Body=hi"),
        ("lower case %2b15550001111", "lower case +…1111"),
        ("two: +2348012345678, +14155551234.", "two: +…5678, +…1234."),
        ("+12345678", "+…5678"),
    ],
)
def test_numbers_are_masked(text: str, expected: str) -> None:
    assert mask_phone_numbers(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Fixture 1635728 evaluated",
        "2026-11-28T13:22:00+00:00",
        "odds @1.85 (71%), total 2760.29 NGN",
        "user uuid-123 at +1234567 (too short to be a phone)",
        "Message 3ca86ed8-c6e0-46a2-a11b-c2ad0c3435bd processed",
        "",
    ],
)
def test_other_numbers_are_left_alone(text: str) -> None:
    assert mask_phone_numbers(text) == text


def _capture(formatter: logging.Formatter) -> tuple[logging.Logger, io.StringIO]:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(formatter)
    logger = logging.getLogger(f"test.masking.{id(stream)}")
    logger.handlers = [handler]
    logger.propagate = False
    logger.setLevel(logging.INFO)
    return logger, stream


def test_formatted_output_is_masked_including_arguments_and_tracebacks() -> None:
    logger, stream = _capture(MaskingFormatter(logging.Formatter("%(message)s")))
    logger.info("sent to %s", "+2348012345678")
    try:
        raise ValueError("no user +2348099990000")
    except ValueError:
        logger.exception("failed for +2348011112222")
    out = stream.getvalue()
    assert "2348012345678" not in out and "2348099990000" not in out and "2348011112222" not in out
    assert "+…5678" in out and "+…0000" in out and "+…2222" in out


def test_json_lines_are_masked_in_message_extra_and_context() -> None:
    logger = get_logger("test.masking.json")
    stream = io.StringIO()
    logger.handlers[0].stream = stream  # the JSON handler get_logger attached
    set_log_context(user_id="+2348012345678")
    try:
        logger.info("prediction for +2348012345678", extra={"phone": "+447911123456"})
    finally:
        clear_log_context()
    line = json.loads(stream.getvalue().strip().splitlines()[-1])
    assert line["message"] == "prediction for +…5678"
    assert line["user_id"] == "+…5678"
    assert line["phone"] == "+…3456"


def test_install_wraps_the_root_handlers_once() -> None:
    root = logging.getLogger()
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(name)s %(message)s"))
    root.addHandler(handler)
    try:
        install_phone_masking()
        install_phone_masking()  # second call must not wrap twice
        assert isinstance(handler.formatter, MaskingFormatter)
        assert not isinstance(handler.formatter.inner, MaskingFormatter)
        logging.getLogger("some.child.module").warning("user %s blocked", "+2348012345678")
        assert "user +…5678 blocked" in stream.getvalue()
        assert "2348012345678" not in stream.getvalue()
    finally:
        root.removeHandler(handler)
