"""Tiny OpenAI-compatible client used by the example agents (standard library only).

Configure with OPENAI_BASE_URL, OPENAI_API_KEY and AGENT_MODEL. Defaults to a local Ollama.
"""

import json
import os
import urllib.request

BASE = (os.environ.get("OPENAI_BASE_URL") or "http://localhost:11434/v1").rstrip("/")
KEY = os.environ.get("OPENAI_API_KEY") or "ollama"
MODEL = os.environ.get("AGENT_MODEL") or "qwen2.5-coder:7b"


def chat(system: str, user: str) -> dict:
    body = {"model": MODEL, "max_tokens": 8000,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    req = urllib.request.Request(f"{BASE}/chat/completions", data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json", "authorization": f"Bearer {KEY}"})
    with urllib.request.urlopen(req, timeout=900) as r:
        data = json.load(r)
    usage = data.get("usage") or {}
    return {"text": data["choices"][0]["message"]["content"],
            "usage": {"input_tokens": usage.get("prompt_tokens", 0), "output_tokens": usage.get("completion_tokens", 0)}}
