"""Plug in your own coding agent instead of a raw model.

Two ways, both keep the agent's code and keys on your side:

* ``cmd:<command>``  runs your agent as a local program. AgentEval creates a temporary folder
  holding only the files the task allows to change, plus TASK.md (the ticket) and task.json.
  Your command edits those files in place; AgentEval reads them back and grades them.
  The hidden tests are never in that folder.

* ``agent:<url>``  sends the task as JSON to your agent's HTTP endpoint and expects the changed
  files back. See docs/AGENT_PROTOCOL.md and examples/agent_server.py.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import httpx

from .providers import SYSTEM_PROMPT, Completion, Provider, build_user_prompt, parse_files
from .tasks import Task

PROTOCOL_VERSION = 1


def task_payload(task: Task) -> dict:
    """The task as your agent receives it. The same JSON is sent by the CLI and the website."""
    return {
        "protocol": PROTOCOL_VERSION,
        "task_id": task.id,
        "title": task.title,
        "category": task.category,
        "ticket": task.prompt,
        "editable": list(task.editable),
        "files": task.source_files(),
        # Ready-made prompt for agents that just forward to an LLM.
        "system_prompt": SYSTEM_PROMPT,
        "user_prompt": build_user_prompt(task),
    }


def read_agent_reply(data: dict) -> tuple[dict[str, str], int, int]:
    """Accept {"files": {...}} or {"text": "<file ...> blocks"}, plus optional usage counts."""
    if isinstance(data.get("files"), dict):
        files = {str(k): str(v) for k, v in data["files"].items()}
    elif isinstance(data.get("text"), str):
        files = parse_files(data["text"])
    else:
        raise TypeError('agent reply must contain "files" (an object) or "text" (a string)')
    usage = data.get("usage") or {}
    return files, int(usage.get("input_tokens") or 0), int(usage.get("output_tokens") or 0)


class HttpAgentProvider(Provider):
    def __init__(self, url: str, timeout: float = 900):
        if not url.startswith(("http://", "https://")):
            raise ValueError("agent:<url> needs a full http:// or https:// address")
        self.url = url
        self.name = f"agent:{url}"
        self.timeout = timeout
        token = os.environ.get("AGENTEVAL_AGENT_TOKEN")
        self.headers = {"content-type": "application/json", **({"authorization": f"Bearer {token}"} if token else {})}

    def solve(self, task: Task) -> Completion:
        t0 = time.time()
        r = httpx.post(self.url, headers=self.headers, content=json.dumps(task_payload(task)), timeout=self.timeout)
        r.raise_for_status()
        files, tin, tout = read_agent_reply(r.json())
        return Completion(files, tin, tout, round(time.time() - t0, 2), None, r.text)


class CommandAgentProvider(Provider):
    def __init__(self, command: str, timeout: float | None = None):
        self.command = command
        self.name = f"cmd:{command}"
        self.timeout = timeout or float(os.environ.get("AGENTEVAL_AGENT_TIMEOUT") or 900)

    def solve(self, task: Task) -> Completion:
        start = task.source_files()
        with tempfile.TemporaryDirectory(prefix=f"agenteval-{task.id}-") as tmp:
            work = Path(tmp)
            for name, body in start.items():
                (work / name).parent.mkdir(parents=True, exist_ok=True)
                (work / name).write_text(body)
            (work / "TASK.md").write_text(f"# {task.title}\n\n{task.prompt}\n\nYou may change: {', '.join(task.editable)}\n")
            (work / "task.json").write_text(json.dumps(task_payload(task), indent=2))
            env = {**os.environ, "AGENTEVAL_WORKDIR": str(work), "AGENTEVAL_TASK_FILE": str(work / "task.json")}
            t0 = time.time()
            # The command is the user's own agent, run on their own machine, as they typed it.
            proc = subprocess.run(self.command, shell=True, cwd=work, env=env, capture_output=True,
                                  text=True, timeout=self.timeout, check=False)
            latency = round(time.time() - t0, 2)
            if proc.returncode != 0:
                raise RuntimeError(f"agent command exited with {proc.returncode}: {(proc.stderr or proc.stdout)[-400:]}")
            files = {}
            for name in task.editable:
                p = work / name
                if p.exists() and p.read_text() != start.get(name):
                    files[name] = p.read_text()
        return Completion(files, 0, 0, latency, None, proc.stdout[-4000:])
