"""Minimal OpenAI-compatible chat client (stdlib only).

Most providers speak the OpenAI chat-completions protocol, so one client covers them all:

| provider  | base_url                                                   | key_env           |
| --------- | ---------------------------------------------------------- | ----------------- |
| openai    | https://api.openai.com/v1 (default)                        | OPENAI_API_KEY    |
| google    | https://generativelanguage.googleapis.com/v1beta/openai    | GEMINI_API_KEY    |
| anthropic | https://api.anthropic.com/v1                               | ANTHROPIC_API_KEY |
| others    | any OpenAI-compatible endpoint (vLLM, OpenRouter, ...)     | your choice       |

A model is configured in `hee.json` either as a plain name (OpenAI) or as
`{"name": "gemini-2.5-pro", "base_url": "...", "key_env": "GEMINI_API_KEY"}`.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
import time
from typing import Any, Dict, Optional, Union
import urllib.error
import urllib.request

DEFAULT_BASE = "https://api.openai.com/v1"
DEFAULT_KEY_ENV = "OPENAI_API_KEY"


class LLMUnavailable(RuntimeError):
    pass


@dataclass
class ModelSpec:
    name: str
    base_url: str = ""
    key_env: str = DEFAULT_KEY_ENV

    @classmethod
    def parse(cls, spec: Union[str, Dict[str, Any]]) -> "ModelSpec":
        if isinstance(spec, str):
            return cls(name=spec)
        return cls(name=str(spec["name"]), base_url=str(spec.get("base_url", "")), key_env=str(spec.get("key_env", DEFAULT_KEY_ENV)))

    @property
    def key(self) -> str:
        return os.environ.get(self.key_env, "")

    @property
    def url(self) -> str:
        base = self.base_url or (os.environ.get("OPENAI_BASE_URL", DEFAULT_BASE) if self.key_env == DEFAULT_KEY_ENV else DEFAULT_BASE)
        return base.rstrip("/") + "/chat/completions"


def available(spec: Optional[Union[str, Dict[str, Any], ModelSpec]] = None) -> bool:
    if spec is None:
        return bool(os.environ.get(DEFAULT_KEY_ENV))
    model = spec if isinstance(spec, ModelSpec) else ModelSpec.parse(spec)
    return bool(model.key)


def chat_json(model: Union[str, Dict[str, Any], ModelSpec], system: str, user: str,
              timeout_s: int = 600, retries: int = 2) -> Dict[str, Any]:
    """Ask for a JSON object and return it parsed."""
    spec = model if isinstance(model, ModelSpec) else ModelSpec.parse(model)
    if not spec.key:
        raise LLMUnavailable(f"{spec.key_env} is not set.")
    body = json.dumps({
        "model": spec.name,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }).encode("utf-8")
    last: Optional[Exception] = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(
            spec.url, data=body, headers={"Authorization": f"Bearer {spec.key}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            content = data["choices"][0]["message"]["content"]
            content = content.strip()
            if content.startswith("```"):
                content = content.strip("`").split("\n", 1)[-1]
            return json.loads(content)
        except (urllib.error.URLError, KeyError, ValueError, TimeoutError) as exc:
            last = exc
            time.sleep(3 * (attempt + 1))
    raise LLMUnavailable(f"LLM call to {spec.name} failed: {last}")
