"""Smoke test for structured logging (PROJECT.md §6.1/§7): proves the
actual mechanism per-stage observability (§6.3) depends on — structlog
configured, routed through stdlib `logging`, to stdout — produces a
parseable structured line carrying the fields every log call site
relies on, plus the request-correlation ID the middleware binds.
"""

import json

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger

import structlog


def test_json_logging_produces_structured_line_with_expected_fields(capsys):
    settings = get_settings()
    original_format = settings.logging.log_format
    settings.logging.log_format = "json"
    try:
        configure_logging(settings)
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id="test-request-id")

        get_logger("test_logging").info("chart_computed", duration_ms=12.3)

        captured = capsys.readouterr()
        line = next(l for l in captured.out.strip().splitlines() if l.strip())
        payload = json.loads(line)

        assert payload["event"] == "chart_computed"
        assert payload["duration_ms"] == 12.3
        assert payload["request_id"] == "test-request-id"
        assert payload["level"] == "info"
        assert payload["logger"] == "test_logging"
        assert "timestamp" in payload
    finally:
        structlog.contextvars.clear_contextvars()
        settings.logging.log_format = original_format
        configure_logging(settings)
