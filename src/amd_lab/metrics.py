"""Latency and throughput helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable


def percentile(values: Iterable[float], q: float) -> float | None:
    """Linear-interpolated percentile; returns None for an empty sample."""
    data = sorted(float(value) for value in values)
    if not data:
        return None
    if len(data) == 1:
        return data[0]
    q = min(max(q, 0.0), 1.0)
    position = (len(data) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(data) - 1)
    fraction = position - lower
    return data[lower] + (data[upper] - data[lower]) * fraction


def estimate_tokens(text: str) -> int:
    """Rough mixed Chinese/English token estimate used only when usage is absent."""
    if not text:
        return 0
    cjk = len(re.findall(r"[\u3400-\u9fff]", text))
    without_cjk = re.sub(r"[\u3400-\u9fff]", " ", text)
    words = len(re.findall(r"[A-Za-z0-9_]+", without_cjk))
    punctuation = len(re.findall(r"[^\w\s]", without_cjk))
    return max(1, cjk + round(words * 1.3 + punctuation * 0.3))


@dataclass(frozen=True)
class StreamSummary:
    latency_ms: float | None
    ttft_ms: float | None
    output_tokens: int
    tokens_per_s: float | None
    token_source: str


def summarize_stream(
    *,
    started: float,
    first_token: float | None,
    finished: float,
    text: str,
    reasoning: str,
    usage: dict[str, Any] | None,
) -> StreamSummary:
    latency_ms = max(0.0, (finished - started) * 1000.0)
    ttft_ms = None if first_token is None else max(0.0, (first_token - started) * 1000.0)

    usage = usage or {}
    usage_tokens = usage.get("completion_tokens") if isinstance(usage, dict) else None
    if isinstance(usage_tokens, int) and usage_tokens > 0:
        output_tokens = usage_tokens
        token_source = "usage"
    else:
        output_tokens = estimate_tokens(text) + estimate_tokens(reasoning)
        token_source = "estimated"

    decode_seconds = None
    if first_token is not None:
        decode_seconds = max(0.0, finished - first_token)
    tokens_per_s = None
    if decode_seconds and decode_seconds > 0 and output_tokens > 0:
        tokens_per_s = output_tokens / decode_seconds

    return StreamSummary(
        latency_ms=round(latency_ms, 1),
        ttft_ms=None if ttft_ms is None else round(ttft_ms, 1),
        output_tokens=output_tokens,
        tokens_per_s=None if tokens_per_s is None else round(tokens_per_s, 2),
        token_source=token_source,
    )
