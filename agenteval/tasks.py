"""Loading benchmark tasks from disk.

A task is a folder under ``tasks/`` containing:

    task.yaml       id, title, category, difficulty, prompt, editable files
    src/            the starting code the agent sees and may edit
    tests/          hidden tests that decide pass/fail (never shown to the agent)
    reference/      a known-good solution, used only to validate the task itself
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    category: str
    difficulty: str
    prompt: str
    editable: list[str]
    path: Path
    tags: list[str] = field(default_factory=list)

    @property
    def src_dir(self) -> Path:
        return self.path / "src"

    @property
    def tests_dir(self) -> Path:
        return self.path / "tests"

    @property
    def reference_dir(self) -> Path:
        return self.path / "reference"

    def source_files(self) -> dict[str, str]:
        """Starting contents of every editable file, keyed by relative path."""
        return {name: (self.src_dir / name).read_text() for name in self.editable}

    def reference_files(self) -> dict[str, str]:
        return {name: (self.reference_dir / name).read_text() for name in self.editable}


def load_task(path: Path) -> Task:
    meta = yaml.safe_load((path / "task.yaml").read_text())
    required = {"id", "title", "category", "difficulty", "prompt", "editable"}
    missing = required - meta.keys()
    if missing:
        raise ValueError(f"{path.name}: task.yaml is missing {sorted(missing)}")
    return Task(
        id=meta["id"],
        title=meta["title"],
        category=meta["category"],
        difficulty=meta["difficulty"],
        prompt=meta["prompt"].strip(),
        editable=list(meta["editable"]),
        tags=list(meta.get("tags", [])),
        path=path,
    )


def load_tasks(root: Path = TASKS_DIR, only: list[str] | None = None) -> list[Task]:
    tasks = [load_task(p) for p in sorted(root.iterdir()) if (p / "task.yaml").exists()]
    if only:
        wanted = set(only)
        tasks = [t for t in tasks if t.id in wanted]
    return tasks
