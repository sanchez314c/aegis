"""Ollama HTTP client for LLM generation."""

from __future__ import annotations

import httpx


class LLMUnavailableError(Exception):
    """Raised when the Ollama server is unreachable or times out."""


class OllamaClient:
    """Async client for the Ollama REST API."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "qwen3:8b",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def generate(
        self,
        prompt: str,
        system: str = "",
        max_tokens: int = 2048,
        temperature: float = 0.7,
    ) -> str:
        """Send a generation request to Ollama. Returns the response text.

        Raises LLMUnavailableError on connection or timeout failures.
        """
        payload: dict = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": max_tokens,
                "temperature": temperature,
            },
        }
        if system:
            payload["system"] = system

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()
                return data.get("response", "")
        except (httpx.ConnectError, httpx.TimeoutException, httpx.ConnectTimeout) as exc:
            raise LLMUnavailableError(
                f"Ollama at {self.base_url} is unreachable: {exc}"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise LLMUnavailableError(
                f"Ollama returned HTTP {exc.response.status_code}: {exc}"
            ) from exc

    async def is_available(self) -> bool:
        """Check if the Ollama server is reachable (GET /api/tags)."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except (httpx.ConnectError, httpx.TimeoutException, httpx.ConnectTimeout):
            return False

    async def check_model_loaded(self) -> bool:
        """Check if self.model is currently loaded in Ollama (GET /api/ps)."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/ps")
                if resp.status_code != 200:
                    return False
                data = resp.json()
                models = data.get("models", [])
                return any(m.get("name", "") == self.model for m in models)
        except (httpx.ConnectError, httpx.TimeoutException, httpx.ConnectTimeout):
            return False
