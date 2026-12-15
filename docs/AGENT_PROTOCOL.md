# Testing your own agent

AgentEval can grade an agent you built, not only a raw model. Your agent gets each task, returns the
files it changed, and AgentEval runs the hidden tests. The agent never sees the tests.

There are two ways to connect it.

## 1. As a local command (everything stays on your machine)

```bash
python -m agenteval run --provider "cmd:python my_agent.py"
```

For each task AgentEval creates a temporary folder that holds:

| File | What it is |
|---|---|
| `TASK.md` | The ticket in plain English |
| `task.json` | The same task as JSON (format below) |
| the editable files | The starting code your agent may change |

Your command runs inside that folder (`AGENTEVAL_WORKDIR` and `AGENTEVAL_TASK_FILE` are also set),
edits the files in place and exits with code 0. AgentEval then reads the allowed files back.
Any agent CLI works this way. The limit per task is 900 seconds (`AGENTEVAL_AGENT_TIMEOUT`).
Example: [`examples/command_agent.py`](../examples/command_agent.py).

## 2. As a web endpoint (also works from the website)

```bash
python -m agenteval run --provider agent:http://localhost:8787
```

Or open the website's **Test a model** page and choose **Your own agent**.

AgentEval sends one `POST` per task with this JSON body:

```json
{
  "protocol": 1,
  "task_id": "T02",
  "title": "Close a SQL injection in user search",
  "category": "security",
  "ticket": "The plain-English task…",
  "editable": ["users.py"],
  "files": {"users.py": "current contents…"},
  "system_prompt": "Ready-made instructions, if you just forward to a model",
  "user_prompt": "Ready-made prompt with the ticket and files"
}
```

Your agent answers with the full new contents of each file it changed:

```json
{"files": {"users.py": "new contents…"}, "usage": {"input_tokens": 1200, "output_tokens": 300}}
```

`usage` is optional. Instead of `files` you may send `{"text": "..."}` with
`<file path="users.py">…</file>` blocks. Files outside `editable` are ignored.

If your agent needs a token, set `AGENTEVAL_AGENT_TOKEN` (CLI) or fill in **Access token** (website);
it is sent as `Authorization: Bearer <token>`.

To be reachable from the website, the endpoint must allow requests from
`https://lovejeetnahel.github.io` (CORS). A complete, 60-line example server that does this is
[`examples/agent_server.py`](../examples/agent_server.py).
