"""Disk-cached LLM clients for Gemini API, local Ollama, and offline mock testing.

Zero extra third-party SDK dependencies: uses Python's standard library HTTP client,
JSON response formatting, automatic exponential backoff on transient errors, token
accounting, and deterministic SHA-256 disk caching in `results/llm_cache/`.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CACHE_DIR = REPO_ROOT / "results" / "llm_cache"


def _load_dotenv_key(var_name: str) -> str | None:
    """Safely look up a credential from environment, workspace .env, or ~/.env without logging it."""
    val = os.environ.get(var_name)
    if val:
        return val.strip()
    candidates = [REPO_ROOT / ".env", Path.home() / ".env"]
    for path in candidates:
        try:
            if not path.exists():
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or "=" not in stripped:
                    continue
                k, v = stripped.split("=", 1)
                if k.strip() == var_name:
                    v = v.strip().strip('"').strip("'")
                    if v:
                        return v
        except OSError:
            continue
    return None


@dataclasses.dataclass
class LLMResponse:
    text: str
    parsed_json: dict[str, Any] | None
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    latency_sec: float = 0.0
    from_cache: bool = False
    error: str | None = None


def extract_json_object(text: str) -> dict[str, Any] | None:
    """Extract the first valid JSON object from an LLM text response."""
    raw = text.strip()
    if not raw:
        return None
    # Strip markdown ```json ... ``` fences if present
    fenced = re.search(r"```(?:json)?\s*(\{[\s\S]*\})\s*```", raw)
    if fenced:
        raw = fenced.group(1).strip()
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict):
            return obj
    except json.JSONDecodeError:
        pass
    # Fallback: scan balanced braces
    start = raw.find("{")
    if start == -1:
        return None
    depth = 0
    in_str = False
    escape = False
    for idx in range(start, len(raw)):
        ch = raw[idx]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    snippet = raw[start : idx + 1]
                    try:
                        obj = json.loads(snippet)
                        if isinstance(obj, dict):
                            return obj
                    except json.JSONDecodeError:
                        return None
    return None


class DiskLLMCache:
    """Simple content-addressed JSON disk cache keyed by SHA-256 of prompt & config."""

    def __init__(self, cache_dir: Path = DEFAULT_CACHE_DIR) -> None:
        self.cache_dir = cache_dir

    def _entry_path(self, provider: str, model: str, key: str) -> Path:
        slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", f"{provider}__{model}")
        return self.cache_dir / slug / f"{key}.json"

    @staticmethod
    def make_key(
        provider: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        json_mode: bool,
        extra_tag: str = "",
    ) -> str:
        payload = json.dumps(
            {
                "provider": provider,
                "model": model,
                "system": system_prompt,
                "user": user_prompt,
                "temperature": temperature,
                "json_mode": json_mode,
                "extra_tag": extra_tag,
            },
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:32]

    def get(self, provider: str, model: str, key: str) -> LLMResponse | None:
        path = self._entry_path(provider, model, key)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.get("error"):
                return None
            return LLMResponse(
                text=data["text"],
                parsed_json=data.get("parsed_json"),
                provider=data["provider"],
                model=data["model"],
                input_tokens=int(data.get("input_tokens", 0)),
                output_tokens=int(data.get("output_tokens", 0)),
                thinking_tokens=int(data.get("thinking_tokens", 0)),
                latency_sec=float(data.get("latency_sec", 0.0)),
                from_cache=True,
                error=None,
            )
        except (OSError, KeyError, json.JSONDecodeError):
            return None

    def put(self, provider: str, model: str, key: str, response: LLMResponse) -> None:
        if response.error:
            return
        path = self._entry_path(provider, model, key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(dataclasses.asdict(response), indent=2) + "\n",
            encoding="utf-8",
        )


class BaseLLMClient(ABC):
    provider: str
    model: str

    def __init__(
        self,
        model: str,
        temperature: float = 0.0,
        cache: DiskLLMCache | None = None,
        min_delay_sec: float = 0.0,
    ) -> None:
        self.model = model
        self.temperature = temperature
        self.cache = cache
        self.min_delay_sec = min_delay_sec
        self._last_call_ts = 0.0
        self.stats = {
            "calls": 0,
            "cache_hits": 0,
            "api_calls": 0,
            "errors": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "thinking_tokens": 0,
        }

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = True,
        extra_tag: str = "",
    ) -> LLMResponse:
        self.stats["calls"] += 1
        cache_key = DiskLLMCache.make_key(
            self.provider,
            self.model,
            system_prompt,
            user_prompt,
            self.temperature,
            json_mode,
            extra_tag,
        )
        if self.cache is not None:
            cached = self.cache.get(self.provider, self.model, cache_key)
            if cached is not None:
                self.stats["cache_hits"] += 1
                return cached

        # Polite rate limiting between live requests
        if self.min_delay_sec > 0.0:
            elapsed = time.perf_counter() - self._last_call_ts
            if elapsed < self.min_delay_sec:
                time.sleep(self.min_delay_sec - elapsed)

        self._last_call_ts = time.perf_counter()
        self.stats["api_calls"] += 1
        resp = self._call_live(system_prompt, user_prompt, json_mode=json_mode)
        self.stats["input_tokens"] += resp.input_tokens
        self.stats["output_tokens"] += resp.output_tokens
        self.stats["thinking_tokens"] += resp.thinking_tokens
        if resp.error:
            self.stats["errors"] += 1
        elif self.cache is not None:
            self.cache.put(self.provider, self.model, cache_key, resp)
        return resp

    @abstractmethod
    def _call_live(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = True,
    ) -> LLMResponse:
        raise NotImplementedError


class GeminiClient(BaseLLMClient):
    """REST client for Google Gemini API (`generateContent`)."""

    provider = "gemini"

    def __init__(
        self,
        model: str = "gemini-2.5-flash",
        temperature: float = 0.0,
        max_output_tokens: int = 1024,
        thinking_budget: int | None = 0,
        timeout_sec: float = 60.0,
        max_retries: int = 4,
        cache: DiskLLMCache | None = None,
        min_delay_sec: float = 0.2,
    ) -> None:
        super().__init__(model=model, temperature=temperature, cache=cache, min_delay_sec=min_delay_sec)
        self.max_output_tokens = max_output_tokens
        self.thinking_budget = thinking_budget
        self.timeout_sec = timeout_sec
        self.max_retries = max_retries
        self._api_key = _load_dotenv_key("GEMINI_API_KEY") or _load_dotenv_key("GOOGLE_API_KEY")

    def _call_live(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = True,
    ) -> LLMResponse:
        if not self._api_key:
            return LLMResponse(
                text="",
                parsed_json=None,
                provider=self.provider,
                model=self.model,
                error="GEMINI_API_KEY not found in environment, .env, or ~/.env",
            )

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent"
        )
        gen_cfg: dict[str, Any] = {
            "temperature": self.temperature,
            "maxOutputTokens": self.max_output_tokens,
        }
        if json_mode:
            gen_cfg["responseMimeType"] = "application/json"
        if self.thinking_budget is not None and "2.5" in self.model:
            gen_cfg["thinkingConfig"] = {"thinkingBudget": self.thinking_budget}

        body: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": gen_cfg,
        }
        data = json.dumps(body).encode("utf-8")

        last_err = ""
        for attempt in range(self.max_retries):
            t0 = time.perf_counter()
            req = urllib.request.Request(
                url,
                data=data,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": self._api_key,
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                latency = round(time.perf_counter() - t0, 3)
                candidates = payload.get("candidates", [])
                text_parts: list[str] = []
                if candidates:
                    for part in candidates[0].get("content", {}).get("parts", []):
                        if not part.get("thought") and "text" in part:
                            text_parts.append(part["text"])
                text = "\n".join(text_parts).strip()
                usage = payload.get("usageMetadata", {})
                parsed = extract_json_object(text) if json_mode else None
                return LLMResponse(
                    text=text,
                    parsed_json=parsed,
                    provider=self.provider,
                    model=self.model,
                    input_tokens=int(usage.get("promptTokenCount", 0)),
                    output_tokens=int(usage.get("candidatesTokenCount", 0)),
                    thinking_tokens=int(usage.get("thoughtsTokenCount", 0)),
                    latency_sec=latency,
                )
            except urllib.error.HTTPError as exc:
                err_body = exc.read().decode("utf-8", errors="replace")[:300]
                last_err = f"HTTP {exc.code}: {err_body}"
                if exc.code in {429, 500, 502, 503, 504} and attempt + 1 < self.max_retries:
                    time.sleep(2.0 * (2**attempt))
                    continue
                break
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_err = f"Network error: {exc}"
                if attempt + 1 < self.max_retries:
                    time.sleep(1.5 * (2**attempt))
                    continue
                break

        return LLMResponse(
            text="",
            parsed_json=None,
            provider=self.provider,
            model=self.model,
            error=last_err or "Unknown Gemini API error",
        )


class OllamaClient(BaseLLMClient):
    """HTTP client for local Ollama `/api/chat`."""

    provider = "ollama"

    def __init__(
        self,
        model: str = "qwen2.5-coder:7b",
        base_url: str = "http://127.0.0.1:11434",
        temperature: float = 0.0,
        num_predict: int = 768,
        timeout_sec: float = 120.0,
        cache: DiskLLMCache | None = None,
    ) -> None:
        super().__init__(model=model, temperature=temperature, cache=cache, min_delay_sec=0.0)
        self.base_url = base_url.rstrip("/")
        self.num_predict = num_predict
        self.timeout_sec = timeout_sec

    def _call_live(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = True,
    ) -> LLMResponse:
        url = f"{self.base_url}/api/chat"
        body: dict[str, Any] = {
            "model": self.model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {
                "temperature": self.temperature,
                "num_predict": self.num_predict,
            },
        }
        if json_mode:
            body["format"] = "json"
        data = json.dumps(body).encode("utf-8")
        t0 = time.perf_counter()
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            latency = round(time.perf_counter() - t0, 3)
            text = payload.get("message", {}).get("content", "").strip()
            parsed = extract_json_object(text) if json_mode else None
            return LLMResponse(
                text=text,
                parsed_json=parsed,
                provider=self.provider,
                model=self.model,
                input_tokens=int(payload.get("prompt_eval_count", 0)),
                output_tokens=int(payload.get("eval_count", 0)),
                latency_sec=latency,
            )
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError) as exc:
            return LLMResponse(
                text="",
                parsed_json=None,
                provider=self.provider,
                model=self.model,
                error=f"Ollama error: {exc}",
            )


class MockLLMClient(BaseLLMClient):
    """Deterministic mock client for offline unit testing."""

    provider = "mock"

    def __init__(self, handler: Any, model: str = "mock-v1") -> None:
        super().__init__(model=model, temperature=0.0, cache=None)
        self._handler = handler

    def _call_live(
        self,
        system_prompt: str,
        user_prompt: str,
        json_mode: bool = True,
    ) -> LLMResponse:
        out = self._handler(system_prompt, user_prompt)
        if isinstance(out, dict):
            text = json.dumps(out)
            parsed = out
        else:
            text = str(out)
            parsed = extract_json_object(text) if json_mode else None
        return LLMResponse(
            text=text,
            parsed_json=parsed,
            provider=self.provider,
            model=self.model,
            input_tokens=len(user_prompt) // 4,
            output_tokens=len(text) // 4,
            latency_sec=0.001,
        )
