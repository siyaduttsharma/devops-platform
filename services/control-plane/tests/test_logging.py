import json
import logging

import pytest

from app.config import Settings
from app.logging import JsonFormatter, request_id_ctx


def make_record(**extra: object) -> logging.LogRecord:
    record = logging.LogRecord(
        name="app.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="hello %s",
        args=("world",),
        exc_info=None,
    )
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def test_formatter_emits_single_line_json_with_context() -> None:
    fmt = JsonFormatter(service="cp", environment="dev")
    token = request_id_ctx.set("rid-1")
    try:
        line = fmt.format(make_record(deployment_id="d1"))
    finally:
        request_id_ctx.reset(token)

    assert "\n" not in line
    payload = json.loads(line)
    assert payload["message"] == "hello world"
    assert payload["level"] == "INFO"
    assert payload["service"] == "cp"
    assert payload["environment"] == "dev"
    assert payload["request_id"] == "rid-1"
    assert payload["deployment_id"] == "d1"
    assert payload["timestamp"].endswith("+00:00")


def test_formatter_omits_request_id_outside_requests() -> None:
    payload = json.loads(JsonFormatter("cp", "dev").format(make_record()))
    assert "request_id" not in payload


def test_formatter_includes_exception_text() -> None:
    try:
        raise ValueError("bad")
    except ValueError:
        import sys

        record = make_record()
        record.exc_info = sys.exc_info()
    payload = json.loads(JsonFormatter("cp", "dev").format(record))
    assert "ValueError: bad" in payload["exception"]


def test_settings_read_prefixed_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CP_ENVIRONMENT", "staging")
    monkeypatch.setenv("CP_API_TOKEN_HASHES", '{"ci": "abc"}')
    settings = Settings()
    assert settings.environment == "staging"
    assert settings.api_token_hashes == {"ci": "abc"}


def test_settings_reject_unknown_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CP_ENVIRONMENT", "qa")
    with pytest.raises(ValueError, match="environment"):
        Settings()
