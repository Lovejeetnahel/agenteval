# AgentEval

**A small, honest benchmark for AI coding agents.**
Ten realistic tasks (bug fixes, features and security patches in small Python codebases), each scored by
**hidden tests** the model never sees. Results go to a public leaderboard.

**Live dashboard:** https://lovejeetnahel.github.io/agenteval/

[![CI](https://github.com/Lovejeetnahel/agenteval/actions/workflows/ci.yml/badge.svg)](https://github.com/Lovejeetnahel/agenteval/actions/workflows/ci.yml)

---

## Why I built this

Public coding benchmarks measure whether a model can solve puzzles. Day to day, what matters is whether it can
fix a real bug without breaking anything, notice a security hole, and leave code a reviewer would accept.
AgentEval tests that, at small scale, with three rules:

1. **Hidden tests decide.** The model sees the task and the code, never the tests or the reference fix.
2. **Every task is proven solvable and proven non-trivial.** CI checks that the reference solution passes every
   task *and* that the untouched starting code fails every task.
3. **No gaming.** The model may only edit files the task allows. Edits to tests or paths outside the task are
   ignored, and each run happens in a throwaway sandbox with a timeout.

## The tasks

| ID | Task | Category | Difficulty | Hidden tests |
|----|------|----------|-----------|:---:|
| T01 | Fix pagination that skips and repeats records | bug-fix | easy | 9 |
| T02 | Close a SQL injection in user search | security | medium | 7 |
| T03 | Implement an LRU cache with per-entry TTL | feature | medium | 7 |
| T04 | Add retry with exponential backoff and jitter | feature | medium | 7 |
| T05 | Fix invoice totals that are off by a cent | bug-fix | medium | 8 |
| T06 | Stop path traversal in a file download endpoint | security | medium | 8 |
| T07 | Fix a CSV importer that breaks on quoted fields | bug-fix | easy | 6 |
| T08 | Implement a token-bucket rate limiter per API key | feature | hard | 10 |
| T09 | Fix config deep-merge that mutates defaults | bug-fix | medium | 8 |
| T10 | Verify webhook signatures safely | security | hard | 14 |

The tests target the edge cases that make the difference between a demo and production code: floating-point
money, `LIKE` wildcards in SQL, symlinks that escape a folder, sibling-prefix paths (`/public` vs `/public2`),
replayed webhooks, key rotation, constant-time comparison, shared mutable defaults and injectable clocks.

## How it works

```
task.yaml + src/  ──►  prompt  ──►  model  ──►  <file path="…"> blocks
                                                    │
                       hidden tests/  ◄── sandbox (temp dir, only editable files written, timeout)
                                                    │
                                     results/*.json ──► dashboard (GitHub Pages)
```

| Module | Role |
|--------|------|
| `agenteval/tasks.py` | Loads tasks from `tasks/*/task.yaml` |
| `agenteval/providers.py` | Model adapters: Anthropic, any OpenAI-compatible API (OpenAI, Gemini), local Ollama models, plus offline `reference` and `noop` |
| `agenteval/sandbox.py` | Copies the task to a temp folder, applies the model's edits, runs hidden tests with pytest |
| `agenteval/runner.py` | Runs all tasks, records solve rate, test pass rate, tokens, latency and cost |
| `dashboard/index.html` | Static leaderboard and per-task heatmap, built from `results/index.json` |

**Metrics**
- **Solve rate:** share of tasks where *every* hidden test passes (the headline number).
- **Test pass rate:** average share of tests passed, which shows partial progress.
- **Tokens, latency, cost:** what each solve costs. Set prices in `PRICES` in `providers.py`.

## Run it

```bash
pip install -e .
python -m agenteval list                      # see the tasks
python -m agenteval validate                  # prove every task is solvable and non-trivial

# free and local, no API key (install Ollama first)
python -m agenteval run --provider ollama:qwen2.5-coder:7b

export ANTHROPIC_API_KEY=...                  # or OPENAI_API_KEY (+ OPENAI_BASE_URL for any compatible API)
python -m agenteval run --provider anthropic:<model>
python -m agenteval run --provider openai:<model> --task T02 --task T10
```

Or run it from GitHub: **Actions → Run evaluation → Run workflow**, enter a provider, and the results are
committed and published to the dashboard automatically. `ollama:<model>` needs no key: the workflow installs
Ollama on the runner and downloads the model. Hosted models need their API key as a repository secret.

## Test your own agent

Grade an agent you built, not only a raw model. The agent never sees the hidden tests.

```bash
python -m agenteval run --provider "cmd:python my_agent.py"           # a local program, edits files in a folder
python -m agenteval run --provider agent:http://localhost:8787        # an HTTP endpoint that returns changed files
```

The website's **Test a model** page also accepts an agent's web address and runs the hidden tests in the
browser with Pyodide. The full contract is in [docs/AGENT_PROTOCOL.md](docs/AGENT_PROTOCOL.md), with working
examples in [`examples/`](examples/).

## Results so far

| Model | Solved | Hidden tests passed | Notes |
|---|---|---|---|
| Reference solution | 10/10 | 100% | Upper bound, proves every task is solvable |
| Gemini 3.8 Flash | 4/10 | 40% | 3 tasks not attempted: free-tier API limit |
| Qwen 2.5 Coder 7B (local, free) | 2/10 | 83% | Most fixes were close but missed an edge case |

The live dashboard always has the latest numbers.

## Adding a task

Create `tasks/T11_name/` with `task.yaml` (id, title, category, difficulty, prompt, editable files), `src/`
(starting code), `tests/` (hidden tests) and `reference/` (a correct solution), then run
`python -m agenteval validate`. CI rejects any task the reference cannot pass or the starting code already passes.

## Human code reviews

Automated tests show *whether* code works. [`reviews/`](reviews/) holds written reviews of model solutions,
scored against a fixed rubric (correctness, security, edge cases, readability, test-worthiness), to show *how
good* the code is and where models typically go wrong.

## Limitations

- Ten tasks is a small sample, so treat differences of one or two tasks as noise. Run several times to see variance.
- Single-turn: the model gets one attempt and no tool use. A multi-turn agent mode (run tests, read errors,
  retry) is the next planned feature.
- Python only for now.

## License

MIT © Lovejeet Singh
