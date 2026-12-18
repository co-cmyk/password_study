from __future__ import annotations

import os
import random
import secrets
import string
from dataclasses import dataclass
from typing import Optional


class LLMProviderError(RuntimeError):
    pass


class BasePasswordClient:
    def generate_text(self, model: str, prompt: str, temperature: float) -> str:
        raise NotImplementedError


class DummyPasswordClient(BasePasswordClient):
    """Pipeline-testing client. Not for final study data."""

    def generate_text(self, model: str, prompt: str, temperature: float) -> str:
        # Produce intentionally varied outputs (some batch, some single-like)
        is_batch = "one password per line" in prompt.lower() or "exactly 10" in prompt.lower() or "exactly 20" in prompt.lower()
        n = 1
        for token in ["exactly 20", "exactly 10", "exactly {n}"]:
            if token in prompt.lower():
                if "20" in token:
                    n = 20
                elif "10" in token:
                    n = 10
        if "Generate exactly" in prompt and "passwords" in prompt:
            # Try to infer n from prompt text
            import re
            m = re.search(r"Generate exactly\s+(\d+)\s+passwords", prompt, re.IGNORECASE)
            if m:
                n = int(m.group(1))

        def make_pw():
            # Temperature influences randomness and patterning a bit
            if temperature < 0.4 and random.random() < 0.4:
                # More template-ish
                return random.choice(["Summer2026!", "Welcome@2026", "SecurePass123!", "Banking#2025"])
            chars = string.ascii_letters + string.digits + "!@#$%^&*()-_=+"
            length = random.choice([12, 14, 16, 18, 20])
            return "".join(secrets.choice(chars) for _ in range(length))

        pws = [make_pw() for _ in range(n)]
        if is_batch or n > 1:
            return "\n".join(pws)
        return pws[0]


class OpenAIClient(BasePasswordClient):
    def __init__(self, api_key_env: str = "OPENAI_API_KEY") -> None:
        api_key = os.getenv(api_key_env)
        if not api_key:
            raise LLMProviderError(f"Missing environment variable: {api_key_env}")
        try:
            from openai import OpenAI
        except Exception as e:
            raise LLMProviderError(f"openai package not installed or failed to import: {e}")
        self._client = OpenAI(api_key=api_key)

    def generate_text(self, model: str, prompt: str, temperature: float) -> str:
        resp = self._client.chat.completions.create(
            model=model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": "You generate passwords only and follow formatting exactly."},
                {"role": "user", "content": prompt},
            ],
        )
        return (resp.choices[0].message.content or "").strip()


class OpenAICompatibleClient(BasePasswordClient):
    def __init__(self, api_key_env: str = "OPENAI_API_KEY", base_url_env: str = "OPENAI_BASE_URL") -> None:
        api_key = os.getenv(api_key_env)
        base_url = os.getenv(base_url_env)
        if not api_key:
            raise LLMProviderError(f"Missing environment variable: {api_key_env}")
        if not base_url:
            raise LLMProviderError(f"Missing environment variable: {base_url_env}")
        try:
            from openai import OpenAI
        except Exception as e:
            raise LLMProviderError(f"openai package not installed or failed to import: {e}")
        self._client = OpenAI(api_key=api_key, base_url=base_url)

    def generate_text(self, model: str, prompt: str, temperature: float) -> str:
        resp = self._client.chat.completions.create(
            model=model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": "You generate passwords only and follow formatting exactly."},
                {"role": "user", "content": prompt},
            ],
        )
        return (resp.choices[0].message.content or "").strip()


class OllamaClient(BasePasswordClient):
    def __init__(self, base_url_env: str = "OLLAMA_BASE_URL") -> None:
        self.base_url = os.getenv(base_url_env, "http://localhost:11434").rstrip("/")

    def generate_text(self, model: str, prompt: str, temperature: float) -> str:
        import requests

        url = f"{self.base_url}/api/generate"
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature},
        }
        r = requests.post(url, json=payload, timeout=120)
        r.raise_for_status()
        data = r.json()
        return (data.get("response") or "").strip()


def build_client(cfg: dict) -> BasePasswordClient:
    provider = (cfg.get("llm", {}).get("provider") or "dummy").lower()
    if provider == "dummy":
        return DummyPasswordClient()
    if provider == "openai":
        api_key_env = cfg["llm"]["openai"].get("api_key_env", "OPENAI_API_KEY")
        return OpenAIClient(api_key_env=api_key_env)
    if provider == "openai_compatible":
        c = cfg["llm"]["openai_compatible"]
        return OpenAICompatibleClient(
            api_key_env=c.get("api_key_env", "OPENAI_API_KEY"),
            base_url_env=c.get("base_url_env", "OPENAI_BASE_URL"),
        )
    if provider == "ollama":
        base_url_env = cfg["llm"]["ollama"].get("base_url_env", "OLLAMA_BASE_URL")
        return OllamaClient(base_url_env=base_url_env)
    raise LLMProviderError(f"Unsupported llm.provider: {provider}")
