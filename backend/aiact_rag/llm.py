"""Small, dependency-free clients for the LLM providers we support.

* ``ollama``    – local models, free (default). https://ollama.com
* ``openai``    – any OpenAI-compatible API (OpenAI, Groq, OpenRouter, LM Studio…)
* ``anthropic`` – Claude models via the Messages API
* ``none``      – no LLM: returns the best passages verbatim (extractive mode)

All clients use plain HTTP via httpx, so switching provider is a config change.
"""

from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass

import httpx

THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)


@dataclass
class LLMResult:
    text: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: float = 0.0


class LLMError(RuntimeError):
    pass


class BaseLLM:
    provider = "base"
    model = ""

    def complete(self, system: str, user: str, max_tokens: int = 600) -> LLMResult:  # pragma: no cover
        raise NotImplementedError

    def describe(self) -> dict:
        return {"provider": self.provider, "model": self.model}


class OllamaLLM(BaseLLM):
    provider = "ollama"

    def __init__(self, model: str, host: str = "http://localhost:11434", timeout: float = 180):
        self.model, self.host, self.timeout = model, host.rstrip("/"), timeout

    def complete(self, system: str, user: str, max_tokens: int = 600) -> LLMResult:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "stream": False,
            "options": {"temperature": 0, "num_predict": max_tokens},
        }
        t0 = time.perf_counter()
        try:
            r = httpx.post(f"{self.host}/api/chat", json=payload, timeout=self.timeout)
        except httpx.ConnectError as e:
            raise LLMError(
                f"Cannot reach Ollama at {self.host}. Install it from https://ollama.com, "
                f"then run: ollama pull {self.model}"
            ) from e
        if r.status_code == 404:
            raise LLMError(f"Ollama model '{self.model}' not found. Run: ollama pull {self.model}")
        r.raise_for_status()
        data = r.json()
        text = THINK_BLOCK.sub("", data["message"]["content"]).strip()
        return LLMResult(
            text=text,
            model=self.model,
            input_tokens=data.get("prompt_eval_count"),
            output_tokens=data.get("eval_count"),
            latency_ms=(time.perf_counter() - t0) * 1000,
        )


class OpenAICompatibleLLM(BaseLLM):
    provider = "openai"

    def __init__(self, model: str, api_key: str, base_url: str = "https://api.openai.com/v1", timeout: float = 120):
        self.model, self.api_key, self.base_url, self.timeout = model, api_key, base_url.rstrip("/"), timeout

    def complete(self, system: str, user: str, max_tokens: int = 600) -> LLMResult:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0,
            "max_tokens": max_tokens,
        }
        t0 = time.perf_counter()
        r = httpx.post(
            f"{self.base_url}/chat/completions",
            json=payload,
            headers={"Authorization": f"Bearer {self.api_key}"},
            timeout=self.timeout,
        )
        if r.status_code >= 400:
            raise LLMError(f"OpenAI-compatible API error {r.status_code}: {r.text[:300]}")
        data = r.json()
        usage = data.get("usage") or {}
        return LLMResult(
            text=THINK_BLOCK.sub("", data["choices"][0]["message"]["content"] or "").strip(),
            model=data.get("model", self.model),
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
            latency_ms=(time.perf_counter() - t0) * 1000,
        )


class AnthropicLLM(BaseLLM):
    provider = "anthropic"

    def __init__(self, model: str, api_key: str, timeout: float = 120):
        self.model, self.api_key, self.timeout = model, api_key, timeout

    def complete(self, system: str, user: str, max_tokens: int = 600) -> LLMResult:
        payload = {
            "model": self.model,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "max_tokens": max_tokens,
            "temperature": 0,
        }
        headers = {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"}
        t0 = time.perf_counter()
        r = httpx.post("https://api.anthropic.com/v1/messages", json=payload, headers=headers, timeout=self.timeout)
        if r.status_code >= 400:
            raise LLMError(f"Anthropic API error {r.status_code}: {r.text[:300]}")
        data = r.json()
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        usage = data.get("usage") or {}
        return LLMResult(
            text=text.strip(),
            model=data.get("model", self.model),
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
            latency_ms=(time.perf_counter() - t0) * 1000,
        )


class NoLLM(BaseLLM):
    """Extractive mode: the pipeline returns passages instead of a generated answer."""

    provider = "none"
    model = "extractive"


def make_llm(provider: str | None = None, model: str | None = None) -> BaseLLM:
    """Build a client from arguments or environment variables (see .env.example)."""
    provider = (provider or os.getenv("LLM_PROVIDER") or "none").lower()
    model = model or os.getenv("LLM_MODEL")
    if provider == "none":
        return NoLLM()
    if provider == "ollama":
        return OllamaLLM(model or "llama3.2:3b", host=os.getenv("OLLAMA_HOST", "http://localhost:11434"))
    if provider == "openai":
        key = os.getenv("OPENAI_API_KEY")
        if not key or not model:
            raise LLMError("Set OPENAI_API_KEY and LLM_MODEL to use the 'openai' provider.")
        return OpenAICompatibleLLM(model, key, os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    if provider == "anthropic":
        key = os.getenv("ANTHROPIC_API_KEY")
        if not key or not model:
            raise LLMError("Set ANTHROPIC_API_KEY and LLM_MODEL to use the 'anthropic' provider.")
        return AnthropicLLM(model, key)
    raise LLMError(f"Unknown LLM provider '{provider}'. Use ollama, openai, anthropic or none.")
