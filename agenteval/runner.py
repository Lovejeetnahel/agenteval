"""Run every task for every provider and write one results JSON per run."""

from __future__ import annotations

import datetime as dt
import json
import os
import platform
import time
from pathlib import Path

from .providers import Provider
from .sandbox import outcome_to_dict, run_tests
from .tasks import Task


def evaluate(provider: Provider, tasks: list[Task], log=print) -> dict:
    rows = []
    # Optional pause between tasks to stay under free-tier rate limits.
    pause = float(os.environ.get("AGENTEVAL_TASK_DELAY") or 0)
    for n, task in enumerate(tasks):
        if pause and n:
            time.sleep(pause)
        try:
            comp = provider.solve(task)
            changed = sorted(n for n in comp.files if n in task.editable)
            outcome = run_tests(task, comp.files)
            row = {
                "task": task.id, "title": task.title, "category": task.category,
                "difficulty": task.difficulty, **outcome_to_dict(outcome),
                "files_changed": changed,
                "input_tokens": comp.input_tokens, "output_tokens": comp.output_tokens,
                "latency_s": comp.latency_s, "cost_usd": comp.cost_usd, "error": None,
            }
        except Exception as exc:  # noqa: BLE001 - a provider failure counts as unsolved, not a crash
            row = {
                "task": task.id, "title": task.title, "category": task.category,
                "difficulty": task.difficulty, "passed": 0, "failed": 0, "errors": 1,
                "total": 0, "pass_rate": 0.0, "solved": False, "duration_s": 0,
                "timed_out": False, "files_changed": [], "input_tokens": 0,
                "output_tokens": 0, "latency_s": 0, "cost_usd": None,
                "error": f"{type(exc).__name__}: {exc}"[:300],
            }
        mark = "PASS" if row["solved"] else "FAIL"
        log(f"  {mark}  {task.id:<4} {task.title}  ({row['passed']}/{row['total']} tests)")
        rows.append(row)
    return summarize(provider.name, rows)


def summarize(provider_name: str, rows: list[dict]) -> dict:
    n = len(rows)
    solved = sum(r["solved"] for r in rows)
    costs = [r["cost_usd"] for r in rows if r["cost_usd"] is not None]
    by_cat: dict[str, list[bool]] = {}
    for r in rows:
        by_cat.setdefault(r["category"], []).append(r["solved"])
    return {
        "provider": provider_name,
        "run_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "summary": {
            "tasks": n,
            "solved": solved,
            "solve_rate": round(solved / n, 4) if n else 0,
            "mean_test_pass_rate": round(sum(r["pass_rate"] for r in rows) / n, 4) if n else 0,
            "total_input_tokens": sum(r["input_tokens"] for r in rows),
            "total_output_tokens": sum(r["output_tokens"] for r in rows),
            "total_cost_usd": round(sum(costs), 4) if costs else None,
            "mean_latency_s": round(sum(r["latency_s"] for r in rows) / n, 2) if n else 0,
            "by_category": {k: f"{sum(v)}/{len(v)}" for k, v in sorted(by_cat.items())},
            # Tasks the model never answered because the API failed (rate limit, outage).
            "api_errors": sum(1 for r in rows if r.get("error")),
        },
        "results": rows,
    }


def save(run: dict, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    safe = run["provider"].replace(":", "_").replace("/", "_")
    stamp = run["run_at"].replace(":", "").replace("-", "")[:15]
    path = out_dir / f"{stamp}_{safe}.json"
    path.write_text(json.dumps(run, indent=2))
    rebuild_index(out_dir)
    return path


def rebuild_index(out_dir: Path) -> Path:
    """Keep the latest run per provider in index.json for the dashboard."""
    latest: dict[str, dict] = {}
    for f in sorted(out_dir.glob("*.json")):
        if f.name == "index.json":
            continue
        run = json.loads(f.read_text())
        if run["provider"] in ("noop",):
            continue
        run["summary"].setdefault("api_errors", sum(1 for r in run["results"] if r.get("error")))
        prev = latest.get(run["provider"])
        # Prefer the most complete run (fewest API errors), then the newest.
        key = (-run["summary"]["api_errors"], run["run_at"])
        if prev is None or key > (-prev["summary"]["api_errors"], prev["run_at"]):
            latest[run["provider"]] = run
    index = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
             "runs": sorted(latest.values(), key=lambda r: -r["summary"]["solve_rate"])}
    path = out_dir / "index.json"
    path.write_text(json.dumps(index, indent=2))
    return path
