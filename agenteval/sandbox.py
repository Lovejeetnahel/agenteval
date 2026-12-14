"""Run a candidate solution against a task's hidden tests in an isolated temp folder."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from .tasks import Task


@dataclass
class TestOutcome:
    passed: int
    failed: int
    errors: int
    duration_s: float
    timed_out: bool
    log_tail: str

    @property
    def total(self) -> int:
        return self.passed + self.failed + self.errors

    @property
    def pass_rate(self) -> float:
        return self.passed / self.total if self.total else 0.0

    @property
    def solved(self) -> bool:
        return self.total > 0 and self.failed == 0 and self.errors == 0 and not self.timed_out


def _safe_rel(name: str) -> bool:
    p = Path(name)
    return not p.is_absolute() and ".." not in p.parts


def run_tests(task: Task, files: dict[str, str], timeout_s: int = 60) -> TestOutcome:
    """Copy the task, overwrite editable files with ``files``, run pytest on hidden tests.

    Only files the task marks as editable are written; anything else the model
    returns is ignored, so a model cannot "pass" by editing the tests.
    """
    with tempfile.TemporaryDirectory(prefix=f"agenteval-{task.id}-") as tmp:
        work = Path(tmp)
        shutil.copytree(task.src_dir, work / "src")
        shutil.copytree(task.tests_dir, work / "tests")
        for name, content in files.items():
            if name in task.editable and _safe_rel(name):
                target = work / "src" / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content)

        cmd = [
            sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider",
            "-o", "addopts=", f"--junitxml={work / 'junit.xml'}",
        ]
        env = {**os.environ, "PYTHONPATH": str(work / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
        start = time.monotonic()
        try:
            proc = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=timeout_s, check=False)
            timed_out = False
            output = proc.stdout + proc.stderr
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            output = (exc.stdout or b"").decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        duration = time.monotonic() - start

        passed, failed, errors = _parse_junit(work / "junit.xml")
        if timed_out and passed + failed + errors == 0:
            errors = 1
        return TestOutcome(passed, failed, errors, round(duration, 3), timed_out, output[-2000:])


def _parse_junit(path: Path) -> tuple[int, int, int]:
    if not path.exists():
        return 0, 0, 1
    import xml.etree.ElementTree as ET

    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    tests = failures = errors = skipped = 0
    for s in suites:
        tests += int(s.get("tests", 0))
        failures += int(s.get("failures", 0))
        errors += int(s.get("errors", 0))
        skipped += int(s.get("skipped", 0))
    return tests - failures - errors - skipped, failures, errors


def outcome_to_dict(o: TestOutcome) -> dict:
    return {
        "passed": o.passed, "failed": o.failed, "errors": o.errors, "total": o.total,
        "pass_rate": round(o.pass_rate, 4), "solved": o.solved,
        "duration_s": o.duration_s, "timed_out": o.timed_out,
    }


