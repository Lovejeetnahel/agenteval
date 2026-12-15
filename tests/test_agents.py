"""Bring-your-own-agent providers: a local command and an HTTP endpoint."""

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from agenteval.agents import CommandAgentProvider, HttpAgentProvider, read_agent_reply, task_payload
from agenteval.runner import evaluate
from agenteval.tasks import load_tasks

T01 = load_tasks(only=["T01"])


def test_payload_has_no_tests_or_answers():
    p = json.dumps(task_payload(T01[0]))
    assert "def test_" not in p
    assert set(task_payload(T01[0])["files"]) == set(T01[0].editable)


def test_reply_formats():
    assert read_agent_reply({"files": {"a.py": "x"}})[0] == {"a.py": "x"}
    assert read_agent_reply({"text": '<file path="a.py">\nx\n</file>'})[0] == {"a.py": "x\n"}


def test_command_agent_works_in_a_folder_without_tests(tmp_path):
    ref = T01[0].reference_files()
    script = tmp_path / "agent.py"
    script.write_text(
        "import json, os, pathlib\n"
        "w = pathlib.Path(os.environ['AGENTEVAL_WORKDIR'])\n"
        "assert not (w / 'tests').exists(), 'hidden tests leaked into the agent folder'\n"
        "assert (w / 'TASK.md').exists()\n"
        f"for name, body in json.loads({json.dumps(json.dumps(ref))}).items():\n"
        "    (w / name).write_text(body)\n"
    )
    run = evaluate(CommandAgentProvider(f'"{sys.executable}" "{script}"'), T01, log=lambda *_: None)
    assert run["summary"]["solved"] == 1


def test_http_agent():
    ref = T01[0].reference_files()

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            task = json.loads(self.rfile.read(int(self.headers["content-length"])))
            body = json.dumps({"files": ref if task["task_id"] == "T01" else {}}).encode()
            self.send_response(200)
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        run = evaluate(HttpAgentProvider(f"http://127.0.0.1:{srv.server_port}"), T01, log=lambda *_: None)
    finally:
        srv.shutdown()
    assert run["summary"]["solved"] == 1
