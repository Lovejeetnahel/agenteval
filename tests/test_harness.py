from agenteval.providers import NoopProvider, ReferenceProvider, build_user_prompt, parse_files
from agenteval.runner import evaluate
from agenteval.sandbox import run_tests
from agenteval.tasks import load_tasks

TASKS = load_tasks()


def test_ten_tasks_loaded_with_unique_ids():
    assert len(TASKS) == 10
    assert len({t.id for t in TASKS}) == 10


def test_prompt_never_leaks_hidden_tests_or_reference():
    for t in TASKS:
        prompt = build_user_prompt(t)
        for test_file in t.tests_dir.glob("*.py"):
            assert test_file.read_text()[:200] not in prompt
        assert all(body not in prompt for body in t.reference_files().values())


def test_parse_files_handles_multiple_blocks_and_fences():
    text = 'ok\n<file path="a.py">\n```python\nx = 1\n```\n</file>\n<file path="b/c.py">y = 2</file>'
    assert parse_files(text) == {"a.py": "x = 1\n", "b/c.py": "y = 2\n"}


def test_model_cannot_pass_by_editing_tests():
    t = next(x for x in TASKS if x.id == "T01")
    cheat = {**t.source_files(), "../tests/test_paginate.py": "def test_ok(): pass\n",
             "tests/test_paginate.py": "def test_ok(): pass\n"}
    assert not run_tests(t, cheat).solved


def test_reference_solves_everything_and_noop_nothing():
    assert evaluate(ReferenceProvider(), TASKS, log=lambda *_: None)["summary"]["solved"] == 10
    assert evaluate(NoopProvider(), TASKS, log=lambda *_: None)["summary"]["solved"] == 0
