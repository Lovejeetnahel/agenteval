"""Example agent behind an HTTP endpoint, for `agent:<url>` and the website's "Your own agent" option.

    python examples/agent_server.py              # listens on http://localhost:8787
    python -m agenteval run --provider agent:http://localhost:8787

Replace `solve()` with your own agent: planning, tools, retries, several model calls, anything.
AgentEval only cares about the reply: {"files": {"name.py": "full contents"}} (or {"text": ...}).
"""

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(__file__))
from llm import chat

ALLOWED_ORIGIN = os.environ.get("AGENT_ALLOWED_ORIGIN", "https://lovejeetnahel.github.io")


def solve(task: dict) -> dict:
    # Simplest possible agent: forward the ready-made prompt to a model.
    return chat(task["system_prompt"], task["user_prompt"])


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", ALLOWED_ORIGIN)
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "content-type, authorization")
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self):  # browser preflight
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_POST(self):
        task = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))))
        try:
            reply, status = solve(task), 200
        except Exception as e:  # noqa: BLE001 - report any agent failure to the caller
            reply, status = {"error": str(e)}, 500
        body = json.dumps(reply).encode()
        self.send_response(status)
        self._cors()
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8787"))
    print(f"agent listening on http://localhost:{port} (browser access allowed from {ALLOWED_ORIGIN})")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
