import json
import logging

from app.core.logging import JsonFormatter, get_logger, request_id_var


def _format_record(record: logging.LogRecord) -> dict:
    return json.loads(JsonFormatter().format(record))


def test_formatter_emits_json_with_level_and_message(caplog) -> None:
    logger = get_logger("app.test")
    with caplog.at_level(logging.INFO, logger="app.test"):
        logger.info("hello", extra={"duration_ms": 1.5})

    payload = _format_record(caplog.records[0])
    assert payload["level"] == "INFO"
    assert payload["message"] == "hello"
    assert payload["duration_ms"] == 1.5


def test_reserved_extra_keys_are_prefixed_instead_of_raising(caplog) -> None:
    logger = get_logger("app.test")
    with caplog.at_level(logging.WARNING, logger="app.test"):
        logger.warning("collision", extra={"name": "widget", "module": "items"})

    payload = _format_record(caplog.records[0])
    assert payload["ctx_name"] == "widget"
    assert payload["ctx_module"] == "items"


def test_request_id_is_attached_when_set(caplog) -> None:
    token = request_id_var.set("req-123")
    try:
        logger = get_logger("app.test")
        with caplog.at_level(logging.INFO, logger="app.test"):
            logger.info("with context")
        payload = _format_record(caplog.records[0])
    finally:
        request_id_var.reset(token)

    assert payload["request_id"] == "req-123"
