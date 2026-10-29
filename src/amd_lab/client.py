"""OpenAI-compatible client wrapper with streaming timings and safe errors."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

import openai
from openai import OpenAI

from .config import Target


class APIError(RuntimeError):
    """Normalized API failure with no credential material."""

    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        code: str | None = None,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.retryable = retryable


def redact(text: str, token: str = "") -> str:
    """Remove obvious credentials from text before it reaches a report."""
    if not text:
        return ""
    if token:
        text = text.replace(token, "<redacted-token>")
    text = re.sub(
        r"(?i)(authorization[\"'\s:]+bearer\s+)[^\s\"']+",
        r"\1<redacted>",
        text,
    )
    text = re.sub(r"\bms-[A-Za-z0-9_-]{8,}\b", "<redacted-token>", text)
    return text[:1200]


def build_client(target: Target, token: str, timeout_s: float = 600.0) -> OpenAI:
    headers: dict[str, str] = {}
    if target.identity_header:
        # The public gateway consumes Authorization; this copy reaches the app
        # so usage can be attributed to the same ModelScope account.
        headers["X-ModelScope-Access-Token"] = token
    return OpenAI(
        base_url=target.base_url,
        api_key=token,
        default_headers=headers or None,
        timeout=timeout_s,
        max_retries=0,
    )


@dataclass
class StreamResult:
    text: str = ""
    reasoning: str = ""
    response_id: str | None = None
    finish_reason: str | None = None
    usage: dict[str, Any] | None = None
    started: float = field(default_factory=time.perf_counter)
    first_token: float | None = None
    finished: float = 0.0
    chunk_count: int = 0
    error: dict[str, Any] | None = None


def _usage_dict(usage: Any) -> dict[str, Any] | None:
    if usage is None:
        return None
    if isinstance(usage, dict):
        return usage
    if hasattr(usage, "model_dump"):
        return usage.model_dump()
    return None


def _extract_error(exc: Exception, token: str) -> dict[str, Any]:
    status = getattr(exc, "status_code", None)
    message = getattr(exc, "message", None) or str(exc)
    code: str | None = None
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        detail = body.get("error", body)
        if isinstance(detail, dict):
            code = detail.get("code") or detail.get("type")
            message = detail.get("message") or message
    retryable = status in {408, 409, 429} or (isinstance(status, int) and status >= 500)
    return {
        "status": status,
        "code": code,
        "message": redact(str(message), token),
        "retryable": retryable,
    }


def stream_chat(
    client: OpenAI,
    target: Target,
    messages: list[dict[str, Any]],
    *,
    max_tokens: int = 512,
    temperature: float = 0.2,
    include_usage: bool = False,
    token: str = "",
) -> StreamResult:
    """Run one streaming chat completion and record TTFT and finish time."""
    result = StreamResult(started=time.perf_counter())
    kwargs: dict[str, Any] = {
        "model": target.model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
    }
    if include_usage:
        kwargs["stream_options"] = {"include_usage": True}

    try:
        stream = client.chat.completions.create(**kwargs)
        for chunk in stream:
            result.chunk_count += 1
            chunk_id = getattr(chunk, "id", None)
            if chunk_id and not result.response_id:
                result.response_id = str(chunk_id)
            usage = _usage_dict(getattr(chunk, "usage", None))
            if usage:
                result.usage = usage
            choices = getattr(chunk, "choices", None) or []
            if not choices:
                continue
            choice = choices[0]
            delta = getattr(choice, "delta", None)
            if delta is None:
                continue
            reasoning = getattr(delta, "reasoning_content", None) or getattr(
                delta, "reasoning", None
            )
            content = getattr(delta, "content", None)
            if reasoning:
                result.reasoning += str(reasoning)
                if result.first_token is None:
                    result.first_token = time.perf_counter()
            if content:
                result.text += str(content)
                if result.first_token is None:
                    result.first_token = time.perf_counter()
            finish_reason = getattr(choice, "finish_reason", None)
            if finish_reason:
                result.finish_reason = str(finish_reason)
        result.finished = time.perf_counter()
    except openai.APIStatusError as exc:
        result.finished = time.perf_counter()
        result.error = _extract_error(exc, token)
    except openai.APITimeoutError as exc:
        result.finished = time.perf_counter()
        result.error = {
            "status": None,
            "code": "client_timeout",
            "message": redact(str(exc), token),
            "retryable": True,
        }
    except openai.APIConnectionError as exc:
        result.finished = time.perf_counter()
        result.error = {
            "status": None,
            "code": "connection_error",
            "message": redact(str(exc), token),
            "retryable": True,
        }
    except Exception as exc:  # noqa: BLE001 - normalize everything for the report
        result.finished = time.perf_counter()
        result.error = {
            "status": None,
            "code": exc.__class__.__name__,
            "message": redact(str(exc), token),
            "retryable": False,
        }
    return result


def list_models(target: Target, token: str, timeout_s: float = 30.0) -> tuple[int, Any]:
    """Call GET /v1/models without consuming inference quota."""
    import httpx

    headers = {"Authorization": f"Bearer {token}"}
    if target.identity_header:
        headers["X-ModelScope-Access-Token"] = token
    response = httpx.get(
        f"{target.base_url.rstrip('/')}/models",
        headers=headers,
        timeout=timeout_s,
    )
    try:
        payload: Any = response.json()
    except ValueError:
        payload = response.text[:500]
    return response.status_code, payload
