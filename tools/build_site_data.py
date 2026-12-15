"""Export everything the in-browser runner needs into one JSON file.

The prompts are built by the same Python code the CLI uses, so a browser run asks the model
exactly the same question as `python -m agenteval run`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agenteval.agents import task_payload
from agenteval.providers import SYSTEM_PROMPT, build_user_prompt
from agenteval.sandbox import run_tests
from agenteval.tasks import load_tasks


def read_dir(d: Path) -> dict[str, str]:
    return {str(p.relative_to(d)): p.read_text() for p in sorted(d.rglob("*.py")) if "__pycache__" not in p.parts}


def main(out: str) -> None:
    tasks = []
    for t in load_tasks():
        ref = run_tests(t, t.reference_files())
        if not ref.solved:
            raise SystemExit(f"{t.id}: reference solution does not pass, refusing to publish")
        tasks.append({
            "id": t.id, "title": t.title, "category": t.category, "difficulty": t.difficulty,
            "editable": t.editable, "user_prompt": build_user_prompt(t),
            "src": read_dir(t.path / "src"), "tests": read_dir(t.path / "tests"),
            "reference": t.reference_files(), "test_count": ref.total,
            "agent_payload": task_payload(t),
        })
    Path(out).write_text(json.dumps({"system_prompt": SYSTEM_PROMPT, "tasks": tasks}))
    print(f"wrote {len(tasks)} tasks to {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "tasks.json")
