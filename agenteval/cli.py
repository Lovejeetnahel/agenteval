"""Command line: ``python -m agenteval run --provider anthropic:<model>``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .providers import get_provider
from .runner import evaluate, rebuild_index, save
from .tasks import load_tasks

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="agenteval", description="Benchmark coding agents on real-world bug-fix and feature tasks.")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run tasks with one or more providers")
    r.add_argument("--provider", action="append", required=True,
                   help="reference | noop | anthropic:<model> | openai:<model> (repeatable)")
    r.add_argument("--task", action="append", help="only run these task ids (repeatable)")
    r.add_argument("--out", default=str(ROOT / "results"), help="where to write results JSON")
    r.add_argument("--no-save", action="store_true")

    sub.add_parser("list", help="list tasks")
    v = sub.add_parser("validate", help="check every task: reference passes, starting code fails")
    v.add_argument("--task", action="append")
    sub.add_parser("index", help="rebuild results/index.json")

    args = p.parse_args(argv)

    if args.cmd == "list":
        for t in load_tasks():
            print(f"{t.id:<4} [{t.category:<12}] [{t.difficulty:<6}] {t.title}")
        return 0

    if args.cmd == "index":
        print(rebuild_index(ROOT / "results"))
        return 0

    if args.cmd == "validate":
        tasks = load_tasks(only=args.task)
        ok = True
        for spec, must in (("reference", True), ("noop", False)):
            print(f"\n== {spec} (every task must {'PASS' if must else 'FAIL'})")
            run = evaluate(get_provider(spec), tasks)
            for row in run["results"]:
                if row["solved"] != must:
                    ok = False
                    print(f"  !! {row['task']} broken: {spec} solved={row['solved']}")
        print("\nAll tasks valid." if ok else "\nSome tasks are broken.")
        return 0 if ok else 1

    tasks = load_tasks(only=args.task)
    if not tasks:
        print("No tasks matched.", file=sys.stderr)
        return 2
    status = 0
    for spec in args.provider:
        provider = get_provider(spec)
        print(f"\n== {provider.name}  ({len(tasks)} tasks)")
        run = evaluate(provider, tasks)
        s = run["summary"]
        print(f"   solved {s['solved']}/{s['tasks']}  ({s['solve_rate']:.0%})  "
              f"mean test pass {s['mean_test_pass_rate']:.0%}  latency {s['mean_latency_s']}s")
        errors = [r["error"] for r in run["results"] if r.get("error")]
        if errors and len(errors) == len(run["results"]):
            # Every call failed (bad key, URL or model name): don't publish a fake 0% score.
            print(f"   ERROR: every task failed to call the model, not saving. First error: {errors[0]}",
                  file=sys.stderr)
            status = 1
            continue
        if not args.no_save:
            print("   saved", save(run, Path(args.out)))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
