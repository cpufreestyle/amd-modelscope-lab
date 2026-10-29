import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from amd_lab.client import build_client, stream_chat
from amd_lab.config import Target


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):  # noqa: N802 - stdlib naming
        length = int(self.headers.get("Content-Length", "0"))
        self.rfile.read(length)
        if "/fail" in self.path:
            body = json.dumps(
                {"error": {"code": "upstream_timeout", "message": "busy"}}
            ).encode()
            self.send_response(429)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)
            return

        chunks = [
            {
                "id": "chatcmpl-test",
                "object": "chat.completion.chunk",
                "created": 1,
                "model": "test-model",
                "choices": [
                    {"index": 0, "delta": {"role": "assistant", "content": "Hello"}, "finish_reason": None}
                ],
            },
            {
                "id": "chatcmpl-test",
                "object": "chat.completion.chunk",
                "created": 1,
                "model": "test-model",
                "choices": [
                    {"index": 0, "delta": {"content": " world"}, "finish_reason": None}
                ],
            },
            {
                "id": "chatcmpl-test",
                "object": "chat.completion.chunk",
                "created": 1,
                "model": "test-model",
                "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                "usage": {"completion_tokens": 2, "total_tokens": 2},
            },
        ]
        body = "".join(f"data: {json.dumps(chunk)}\n\n" for chunk in chunks)
        body += "data: [DONE]\n\n"
        encoded = body.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, *args):  # noqa: D102 - silence test server
        return


def test_stream_chat_parses_sse_and_usage():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        target = Target(
            key="test",
            label="Test",
            base_url=f"http://127.0.0.1:{server.server_port}/v1",
            model="test-model",
            hardware="none",
        )
        client = build_client(target, "ms-test-token", timeout_s=5)
        result = stream_chat(
            client,
            target,
            [{"role": "user", "content": "hi"}],
            include_usage=True,
            token="ms-test-token",
        )
        assert result.error is None
        assert result.text == "Hello world"
        assert result.response_id == "chatcmpl-test"
        assert result.finish_reason == "stop"
        assert result.usage["completion_tokens"] == 2
        assert result.first_token is not None
    finally:
        server.shutdown()
        server.server_close()


def test_stream_chat_normalizes_429():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        target = Target(
            key="test",
            label="Test",
            base_url=f"http://127.0.0.1:{server.server_port}/v1/fail",
            model="test-model",
            hardware="none",
        )
        client = build_client(target, "ms-test-token", timeout_s=5)
        result = stream_chat(
            client,
            target,
            [{"role": "user", "content": "hi"}],
            token="ms-test-token",
        )
        assert result.error is not None
        assert result.error["status"] == 429
        assert result.error["code"] == "upstream_timeout"
    finally:
        server.shutdown()
        server.server_close()
