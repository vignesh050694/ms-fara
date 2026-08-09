import json
import logging
import sys
from contextvars import ContextVar

APP_LOGGER_NAME = "app"
STANDARD_RECORD_FIELDS = frozenset(logging.LogRecord("", 0, "", 0, "", None, None).__dict__)
RESERVED_RECORD_FIELDS = STANDARD_RECORD_FIELDS | {"message", "asctime"}
RESERVED_FIELD_PREFIX = "ctx_"

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)


class JsonFormatter(logging.Formatter):
    """Renders records as single-line JSON so downstream tooling can filter on `level`."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        request_id = request_id_var.get()
        if request_id:
            payload["request_id"] = request_id
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)

        payload.update(_extra_fields(record))
        return json.dumps(payload, default=str)


def _extra_fields(record: logging.LogRecord) -> dict[str, object]:
    return {
        key: value
        for key, value in record.__dict__.items()
        if key not in STANDARD_RECORD_FIELDS and not key.startswith("_")
    }


def configure_logging(level: str = "INFO") -> None:
    """Installs the JSON formatter on the root logger. Safe to call more than once.

    Errors and warnings go to stderr; everything else to stdout, so a collector can
    split the streams without parsing.
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(level.upper())
    for existing_handler in list(root_logger.handlers):
        root_logger.removeHandler(existing_handler)

    root_logger.addHandler(_build_handler(sys.stdout, max_level=logging.INFO))
    root_logger.addHandler(_build_handler(sys.stderr, min_level=logging.WARNING))


def _build_handler(
    stream, min_level: int = logging.NOTSET, max_level: int | None = None
) -> logging.Handler:
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    handler.setLevel(min_level)
    if max_level is not None:
        handler.addFilter(lambda record: record.levelno <= max_level)
    return handler


class _SafeExtraAdapter(logging.LoggerAdapter):
    """Prefixes `extra` keys that would otherwise collide with reserved LogRecord
    attributes (`name`, `module`, `args`, ...), which stdlib logging rejects at runtime.
    """

    def process(self, msg, kwargs):
        extra = kwargs.get("extra")
        if extra:
            kwargs["extra"] = {self._safe_key(key): value for key, value in extra.items()}
        return msg, kwargs

    @staticmethod
    def _safe_key(key: str) -> str:
        return f"{RESERVED_FIELD_PREFIX}{key}" if key in RESERVED_RECORD_FIELDS else key


def get_logger(name: str | None = None) -> logging.LoggerAdapter:
    return _SafeExtraAdapter(logging.getLogger(name or APP_LOGGER_NAME), {})
