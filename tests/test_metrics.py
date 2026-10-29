from amd_lab.metrics import estimate_tokens, percentile, summarize_stream


def test_percentile_edges():
    assert percentile([], 0.5) is None
    assert percentile([10], 0.9) == 10
    assert percentile([0, 10], 0.5) == 5
    assert percentile([0, 10, 20], 0.9) == 18


def test_estimate_tokens_mixed_text():
    assert estimate_tokens("") == 0
    assert estimate_tokens("AMD GPU") > 0
    assert estimate_tokens("显存 192 GB") >= 3


def test_summarize_stream_prefers_usage():
    summary = summarize_stream(
        started=10.0,
        first_token=10.2,
        finished=11.0,
        text="ignored",
        reasoning="",
        usage={"completion_tokens": 50},
    )
    assert summary.ttft_ms == 200.0
    assert summary.latency_ms == 1000.0
    assert summary.output_tokens == 50
    assert summary.token_source == "usage"
    assert summary.tokens_per_s == 62.5


def test_summarize_stream_estimates_without_usage():
    summary = summarize_stream(
        started=1.0,
        first_token=None,
        finished=2.0,
        text="hello world",
        reasoning="",
        usage=None,
    )
    assert summary.ttft_ms is None
    assert summary.tokens_per_s is None
    assert summary.token_source == "estimated"
    assert summary.output_tokens > 0
