"""A stand-in "agent" for CI that answers every task with its reference solution, with CORS enabled.

Used to prove the website's "Your own agent" option works end to end.
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agenteval.tasks import load_tasks

REF = {t.id: t.reference_files() for t in load_tasks()}


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "content-type, authorization")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_POST(self):
        task = json.loads(self.rfile.read(int(self.headers["content-length"])))
        body = json.dumps({"files": REF[task["task_id"]], "usage": {"input_tokens": 1, "output_tokens": 1}}).encode()
        self.send_response(200)
        self._cors()
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8799), Handler).serve_forever()
