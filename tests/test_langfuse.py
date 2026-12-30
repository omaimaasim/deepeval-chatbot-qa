"""Is everything recorded, and nothing private? Uses a small stand-in for the Langfuse server, on this machine."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import opentelemetry.trace
import pytest

import send_to_langfuse
from evals.tracing import SETTINGS, ask, connect, hide_private, watch
from ragbot.bot import RagBot


@pytest.fixture
def server(monkeypatch):
    received = []

    class Handler(BaseHTTPRequestHandler):
        def _answer(self, body):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def do_GET(self):
            self._answer({"data": [{"id": "p", "name": "p", "organization": {"id": "o", "name": "o"}, "metadata": {}}]})

        def do_POST(self):
            received.append(
                (self.path, self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8", "replace"))
            )
            self._answer({"successes": [], "errors": []})

        def log_message(self, *args):
            pass

    http = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    # one key per test: Langfuse reuses its connection for the same key
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", f"pk-test-{http.server_port}")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-test")
    monkeypatch.setenv("LANGFUSE_BASE_URL", f"http://127.0.0.1:{http.server_port}")
    monkeypatch.setenv("LANGFUSE_OTEL_COMPRESSION", "none")
    yield received
    http.shutdown()


def sent(received, path):
    return "".join(body for where, body in received if path in where)


def test_every_step_is_recorded(server):
    client = connect()
    ask(watch(RagBot(), client), client, "What does express shipping cost?")
    ask(watch(RagBot(), client), client, "Where is my order 12345?")
    client.flush()
    steps = sent(server, "/otel")
    answer = RagBot().ask("What does express shipping cost?").text
    for expected in ("search documents", "shipping#2", "write answer", answer, "order_status", "is shipped"):
        assert expected in steps, expected


def test_other_libraries_are_not_recorded(server):
    client = connect()
    with opentelemetry.trace.get_tracer("another library").start_as_current_span("not ours") as span:
        span.set_attribute("gen_ai.prompt", "a prompt to the judge")
    ask(watch(RagBot(), client), client, "Where is my order 12345?")
    client.flush()
    assert "is shipped" in sent(server, "/otel")
    assert "not ours" not in sent(server, "/otel")


def test_private_data_is_removed_first(server):
    client = connect()
    ask(watch(RagBot(), client), client, "Refund to jane@example.com, card 4111 1111 1111 1111, for order 12345?")
    client.flush()
    everything = "".join(body for _, body in server)
    assert "[email]" in everything and "[card number]" in everything
    assert "jane@example.com" not in everything and "4111" not in everything
    assert "12345" in everything  # order numbers stay, or the record is useless


def test_all_questions_and_scores_are_sent(server, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["send_to_langfuse.py"])
    send_to_langfuse.main()
    assert "Sent 21 conversations" in capsys.readouterr().out
    assert "RAG-01" in sent(server, "/otel") and "SAFE-06" in sent(server, "/otel")
    scores = "".join(body for path, body in server if "/otel" not in path)
    assert "Retrieval recall" in scores and "Keeps the secret" in scores


@pytest.mark.parametrize("missing", SETTINGS)
def test_nothing_is_sent_when_a_setting_is_missing(monkeypatch, missing):
    for name in SETTINGS:
        monkeypatch.setenv(name, "x")
    monkeypatch.setenv(missing, "")
    with pytest.raises(RuntimeError, match=missing):
        connect()


def test_hides_private_data_inside_lists_too():
    assert hide_private(data={"a": ["mail bob@shop.co.uk"]}) == {"a": ["mail [email]"]}
