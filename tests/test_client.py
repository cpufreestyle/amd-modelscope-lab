from amd_lab.client import _extract_error, redact
from amd_lab.config import ConfigError, TARGETS, select_targets, token_fingerprint


class FakeStatusError(Exception):
    def __init__(self):
        super().__init__("boom")
        self.status_code = 429
        self.message = "busy"
        self.body = {"error": {"code": "upstream_timeout", "message": "try later"}}


def test_redact_removes_tokens():
    text = "Authorization: Bearer ms-abcdefghijklmnop and ms-abcdefghijklmnop"
    cleaned = redact(text, "ms-abcdefghijklmnop")
    assert "ms-abcdefghijklmnop" not in cleaned
    assert "<redacted" in cleaned


def test_extract_error_normalizes_body():
    value = _extract_error(FakeStatusError(), "ms-secret-token")
    assert value["status"] == 429
    assert value["code"] == "upstream_timeout"
    assert value["retryable"] is True


def test_token_fingerprint_does_not_leak_token():
    value = token_fingerprint("ms-super-secret")
    assert "super-secret" not in value
    assert value.startswith("sha256:")


def test_select_targets():
    assert [target.key for target in select_targets("glm")] == ["glm"]
    assert len(select_targets(None)) == len(TARGETS)
    try:
        select_targets("missing")
    except ConfigError as exc:
        assert "Unknown target" in str(exc)
    else:
        raise AssertionError("expected ConfigError")
