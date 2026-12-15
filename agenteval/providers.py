"""Model providers.

Every provider takes a task and returns the files it wants to change, plus usage
numbers (tokens, latency, cost). Two offline providers exist so the benchmark
itself can be validated without any API key:

* ``reference`` returns the known-good solution  -> every task must pass
* ``noop``      returns the starting code as is   -> every task must fail

Real models: ``anthropic:<model>`` and ``openai:<model>`` (any OpenAI-compatible
endpoint via OPENAI_BASE_URL, e.g. a local vLLM or OpenRouter).
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass

import httpx

from .tasks import Task

SYSTEM_PROMPT = """You are a senior software engineer working in an existing Python codebase.
You will get a task and the current contents of the files you may edit.
Hidden tests will check your work. Keep the public API (function names, signatures) unchanged unless the task says otherwise.

Reply with the COMPLETE new contents of every file you change, each in its own block exactly like this:

<file path="relative/path.py">
...full file contents...
</file>

Do not include files you did not change. Do not use markdown fences inside the blocks."""

# USD per 1M tokens (input, output). Edit to match current list prices.
PRICES: dict[str, tuple[float, float]] = {}


@dataclass
class Completion:
    files: dict[str, str]
    input_tokens: int = 0
    output_tokens: int = 0
    latency_s: float = 0.0
    cost_usd: float | None = None
    raw: str = ""


def build_user_prompt(task: Task) -> str:
    parts = [f"TASK ({task.id}): {task.title}\n\n{task.prompt}\n\nEditable files:"]
    for name, content in task.source_files().items():
        parts.append(f'<file path="{name}">\n{content}</file>')
    return "\n\n".join(parts)


FILE_RE = re.compile(r'<file path="([^"]+)">\n?(.*?)</file>', re.DOTALL)


def parse_files(text: str) -> dict[str, str]:
    files = {}
    for path, body in FILE_RE.findall(text):
        body = re.sub(r"^```[a-zA-Z]*\n", "", body)
        body = re.sub(r"\n```\s*$", "\n", body)
        files[path.strip()] = body if body.endswith("\n") else body + "\n"
    return files


def _cost(model: str, tin: int, tout: int) -> float | None:
    price = PRICES.get(model)
    if not price:
        return None
    return round(tin / 1e6 * price[0] + tout / 1e6 * price[1], 6)


class Provider:
    name: str

    def solve(self, task: Task) -> Completion:  # pragma: no cover - interface
        raise NotImplementedError


class ReferenceProvider(Provider):
    name = "reference"

    def solve(self, task: Task) -> Completion:
        return Completion(files=task.reference_files())


class NoopProvider(Provider):
    name = "noop"

    def solve(self, task: Task) -> Completion:
        return Completion(files=task.source_files())


class AnthropicProvider(Provider):
    def __init__(self, model: str, max_tokens: int = 8000):
        self.model = model
        self.name = f"anthropic:{model}"
        self.max_tokens = max_tokens
        self.key = os.environ.get("ANTHROPIC_API_KEY")
        if not self.key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set")

    def solve(self, task: Task) -> Completion:
        body = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": build_user_prompt(task)}],
        }
        headers = {"x-api-key": self.key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
        start = time.monotonic()
        r = _post_with_retry("https://api.anthropic.com/v1/messages", headers, body)
        latency = time.monotonic() - start
        data = r.json()
        text = "".join(b.get("text", "") for b in data.get("content", []))
        usage = data.get("usage", {})
        tin, tout = usage.get("input_tokens", 0), usage.get("output_tokens", 0)
        return Completion(parse_files(text), tin, tout, round(latency, 2), _cost(self.model, tin, tout), text)


# Gemini models are served through Google's OpenAI-compatible endpoint.
GEMINI_OPENAI_URL = "https://generativelanguage.googleapis.com/v1beta/openai"


class OpenAIProvider(Provider):
    def __init__(self, model: str, max_tokens: int = 8000):
        self.model = model
        self.name = f"openai:{model}"
        self.max_tokens = max_tokens
        self.key = os.environ.get("OPENAI_API_KEY")
        self.timeout = 300.0
        default = GEMINI_OPENAI_URL if model.startswith("gemini") else "https://api.openai.com/v1"
        self.base = (os.environ.get("OPENAI_BASE_URL") or default).strip().rstrip("/")
        if not self.key:
            raise RuntimeError("OPENAI_API_KEY is not set")

    def solve(self, task: Task) -> Completion:
        body = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(task)},
            ],
        }
        headers = {"authorization": f"Bearer {self.key}", "content-type": "application/json"}
        start = time.monotonic()
        r = _post_with_retry(f"{self.base}/chat/completions", headers, body, timeout=self.timeout)
        latency = time.monotonic() - start
        data = r.json()
        text = data["choices"][0]["message"].get("content") or ""
        usage = data.get("usage", {})
        tin, tout = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
        return Completion(parse_files(text), tin, tout, round(latency, 2), _cost(self.model, tin, tout), text)


def _post_with_retry(url: str, headers: dict, body: dict, attempts: int = 7, timeout: float = 300) -> httpx.Response:
    """POST with patient retries: free API tiers often answer 429/503 under load."""
    delay = 5.0
    for i in range(attempts):
        try:
            r = httpx.post(url, headers=headers, content=json.dumps(body), timeout=timeout)
            if r.status_code in (429, 500, 502, 503, 529) and i < attempts - 1:
                wait = delay
                retry_after = r.headers.get("retry-after", "")
                if retry_after.replace(".", "", 1).isdigit():
                    wait = max(wait, float(retry_after))
                time.sleep(min(wait, 90))
                delay = min(delay * 2, 90)
                continue
            r.raise_for_status()
            return r
        except httpx.TransportError:
            if i == attempts - 1:
                raise
            time.sleep(delay)
            delay = min(delay * 2, 90)
    raise RuntimeError("unreachable")


class OllamaProvider(OpenAIProvider):
    """Open-weight model served locally by Ollama (OpenAI-compatible API). Costs nothing per token."""

    def __init__(self, model: str, max_tokens: int = 8000):
        os.environ.setdefault("OPENAI_API_KEY", "ollama")
        super().__init__(model, max_tokens)
        self.name = f"ollama:{model}"
        self.base = (os.environ.get("OLLAMA_BASE_URL") or "http://localhost:11434/v1").rstrip("/")
        self.timeout = 1500.0  # CPU-only machines are slow

    def solve(self, task: Task) -> Completion:
        comp = super().solve(task)
        comp.cost_usd = 0.0
        return comp


def get_provider(spec: str) -> Provider:
    if spec == "reference":
        return ReferenceProvider()
    if spec == "noop":
        return NoopProvider()
    kind, _, model = spec.partition(":")
    if kind == "anthropic" and model:
        return AnthropicProvider(model)
    if kind == "openai" and model:
        return OpenAIProvider(model)
    if kind == "ollama" and model:
        return OllamaProvider(model)
    if kind in ("agent", "cmd") and model:
        from .agents import CommandAgentProvider, HttpAgentProvider
        return HttpAgentProvider(model) if kind == "agent" else CommandAgentProvider(model)
    raise ValueError(f"Unknown provider '{spec}'. Use reference, noop, anthropic:<model>, openai:<model>, ollama:<model>, agent:<url> or cmd:<command>.")
