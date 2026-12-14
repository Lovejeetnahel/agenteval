# Human code reviews

Automated tests answer *"does it work?"*. These reviews answer *"is it good, and would I merge it?"*.
Each review takes one model's solution to one AgentEval task and scores it against the rubric below.

## Rubric (score each 0–2, total out of 10)

| Criterion | 0 | 1 | 2 |
|-----------|---|---|---|
| **Correctness** | Wrong or crashes | Works for the main case, misses edge cases | Correct for all stated rules |
| **Security** | Introduces or leaves a vulnerability | Safe but fragile (e.g. relies on caller) | Safe by construction |
| **Edge cases** | Ignores them | Handles some | Handles empty, invalid, boundary and unusual input |
| **Readability** | Hard to follow | Understandable with effort | Clear names, small functions, no dead code |
| **Maintainability** | Hacky or tightly coupled | Acceptable | Easy to extend and test (e.g. injectable clock) |

**Verdict:** `merge` (9–10) · `merge with changes` (6–8) · `reject` (0–5)

## Reviews

| # | Task | Model | Score | Verdict |
|---|------|-------|:-----:|---------|
| 1 | | | | |

Use [`TEMPLATE.md`](TEMPLATE.md) for each new review: name it `NN-Txx-model.md`.
