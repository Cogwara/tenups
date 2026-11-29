"""
Provider-independent AI adapters for TENUPS AI Editorial Assistant.
Supports Google Gemini, Groq, and local Ollama via clean HTTP interfaces.
API keys are loaded strictly from environment variables and never exposed to clients.
"""

import json
import os
import time
from dataclasses import dataclass
from typing import Any

import httpx
from django.conf import settings


class AIProviderError(Exception):
    def __init__(self, message: str, status_code: int = 500, rate_limited: bool = False):
        super().__init__(message)
        self.status_code = status_code
        self.rate_limited = rate_limited


@dataclass
class AIResponse:
    content: str
    provider_slug: str
    model_name: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: int = 0
    used_template_fallback: bool = False


class BaseAIProvider:
    slug: str = ""

    def __init__(self, model_name: str, base_url: str = "", api_key_env_var: str = "", max_tokens: int = 4096, temperature: float = 0.7):
        self.model_name = model_name
        self.base_url = base_url.rstrip("/")
        self.api_key_env_var = api_key_env_var
        self.max_tokens = max_tokens
        self.temperature = temperature

    def get_api_key(self) -> str:
        if not self.api_key_env_var:
            return ""
        return os.getenv(self.api_key_env_var, "").strip()

    def is_configured(self) -> bool:
        return bool(self.get_api_key())

    def generate_json(self, system_prompt: str, user_prompt: str) -> AIResponse:
        raise NotImplementedError


class GeminiProvider(BaseAIProvider):
    slug = "gemini"

    def generate_json(self, system_prompt: str, user_prompt: str) -> AIResponse:
        api_key = self.get_api_key() or settings.AI_CONFIG.get("GEMINI_API_KEY", "")
        if not api_key:
            raise AIProviderError("GEMINI_API_KEY is not configured in environment.", status_code=503)

        base = self.base_url or "https://generativelanguage.googleapis.com/v1beta"
        url = f"{base}/models/{self.model_name}:generateContent?key={api_key}"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": self.temperature,
                "maxOutputTokens": self.max_tokens,
                "responseMimeType": "application/json",
            },
        }
        start = time.monotonic()
        try:
            with httpx.Client(timeout=45.0) as client:
                resp = client.post(url, json=payload)
        except httpx.HTTPError as exc:
            raise AIProviderError(f"Gemini network error: {exc}", status_code=502) from exc

        latency = int((time.monotonic() - start) * 1000)
        if resp.status_code == 429:
            raise AIProviderError("Gemini rate limit exceeded.", status_code=429, rate_limited=True)
        if resp.status_code >= 400:
            raise AIProviderError(f"Gemini API error ({resp.status_code}): {resp.text[:250]}", status_code=resp.status_code)

        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        usage = data.get("usageMetadata", {})
        return AIResponse(
            content=text,
            provider_slug=self.slug,
            model_name=self.model_name,
            prompt_tokens=usage.get("promptTokenCount", 0),
            completion_tokens=usage.get("candidatesTokenCount", 0),
            total_tokens=usage.get("totalTokenCount", 0),
            latency_ms=latency,
        )


class GroqProvider(BaseAIProvider):
    slug = "groq"

    def generate_json(self, system_prompt: str, user_prompt: str) -> AIResponse:
        api_key = self.get_api_key() or settings.AI_CONFIG.get("GROQ_API_KEY", "")
        if not api_key:
            raise AIProviderError("GROQ_API_KEY is not configured in environment.", status_code=503)

        base = self.base_url or "https://api.groq.com/openai/v1"
        url = f"{base}/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "model": self.model_name,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        start = time.monotonic()
        try:
            with httpx.Client(timeout=45.0) as client:
                resp = client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise AIProviderError(f"Groq network error: {exc}", status_code=502) from exc

        latency = int((time.monotonic() - start) * 1000)
        if resp.status_code == 429:
            raise AIProviderError("Groq rate limit exceeded.", status_code=429, rate_limited=True)
        if resp.status_code >= 400:
            raise AIProviderError(f"Groq API error ({resp.status_code}): {resp.text[:250]}", status_code=resp.status_code)

        data = resp.json()
        text = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        return AIResponse(
            content=text,
            provider_slug=self.slug,
            model_name=self.model_name,
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
            total_tokens=usage.get("total_tokens", 0),
            latency_ms=latency,
        )


class OllamaProvider(BaseAIProvider):
    slug = "ollama"

    def is_configured(self) -> bool:
        return bool(self.base_url or settings.AI_CONFIG.get("OLLAMA_BASE_URL"))

    def generate_json(self, system_prompt: str, user_prompt: str) -> AIResponse:
        base = self.base_url or settings.AI_CONFIG.get("OLLAMA_BASE_URL", "http://localhost:11434")
        url = f"{base.rstrip('/')}/api/chat"
        payload = {
            "model": self.model_name,
            "stream": False,
            "format": "json",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "options": {"temperature": self.temperature},
        }
        start = time.monotonic()
        try:
            with httpx.Client(timeout=60.0) as client:
                resp = client.post(url, json=payload)
        except httpx.HTTPError as exc:
            raise AIProviderError(f"Ollama connection error: {exc}", status_code=503) from exc

        latency = int((time.monotonic() - start) * 1000)
        if resp.status_code >= 400:
            raise AIProviderError(f"Ollama API error ({resp.status_code}): {resp.text[:250]}", status_code=resp.status_code)

        data = resp.json()
        text = data.get("message", {}).get("content", "{}")
        p_tok = data.get("prompt_eval_count", 0)
        c_tok = data.get("eval_count", 0)
        return AIResponse(
            content=text,
            provider_slug=self.slug,
            model_name=self.model_name,
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            total_tokens=p_tok + c_tok,
            latency_ms=latency,
        )


PROVIDER_REGISTRY: dict[str, type[BaseAIProvider]] = {
    "gemini": GeminiProvider,
    "groq": GroqProvider,
    "ollama": OllamaProvider,
}


def parse_json_payload(raw_text: str) -> Any:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        if cleaned.endswith("```"):
            cleaned = cleaned.rsplit("```", 1)[0]
    return json.loads(cleaned.strip())
