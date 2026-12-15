"""Example agent run as a local command, for `cmd:<command>`.

    python -m agenteval run --provider "cmd:python /path/to/agenteval/examples/command_agent.py"

AgentEval starts it inside a temporary folder that holds TASK.md, task.json and the files the task
allows to change. Edit those files in place and exit 0. Any agent CLI works the same way.
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from llm import chat

work = Path(os.environ["AGENTEVAL_WORKDIR"])
task = json.loads(Path(os.environ["AGENTEVAL_TASK_FILE"]).read_text())
reply = chat(task["system_prompt"], task["user_prompt"])

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from agenteval.providers import parse_files

for name, body in parse_files(reply["text"]).items():
    if name in task["editable"]:
        (work / name).write_text(body)
print(json.dumps(reply["usage"]))
