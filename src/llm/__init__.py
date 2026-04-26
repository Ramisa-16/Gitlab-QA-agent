"""
Unified LLM client — wraps Anthropic, OpenAI, and Google Gemini behind one interface.
"""

from __future__ import annotations

import time
from typing import Optional

from tenacity import retry, stop_after_attempt, wait_exponential
from rich.console import Console

console = Console()


class LLMClient:
    """Single interface for all supported LLM providers."""

    def __init__(self, provider: str, api_key: str, model: str):
        self.provider = provider.lower()
        self.api_key = api_key
        self.model = model
        self._client = self._build_client()

    # ── factory ───────────────────────────────────────────────────────

    def _build_client(self):
        if self.provider == "anthropic":
            import anthropic
            return anthropic.Anthropic(api_key=self.api_key)

        elif self.provider == "openai":
            import openai
            return openai.OpenAI(api_key=self.api_key)

        elif self.provider == "gemini":
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            return genai.GenerativeModel(self.model)

        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    # ── public API ─────────────────────────────────────────────────────

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=4, max=30),
        reraise=True,
    )
    def chat(self, system: str, user: str, max_tokens: int = 8000) -> str:
        """
        Send a chat request and return the assistant's text reply.
        Retries up to 3 times on transient errors.
        """
        try:
            if self.provider == "anthropic":
                return self._anthropic_chat(system, user, max_tokens)
            elif self.provider == "openai":
                return self._openai_chat(system, user, max_tokens)
            elif self.provider == "gemini":
                return self._gemini_chat(system, user, max_tokens)
        except Exception as exc:
            console.print(f"[yellow]LLM error (will retry): {exc}[/]")
            raise

    # ── provider implementations ───────────────────────────────────────

    def _anthropic_chat(self, system: str, user: str, max_tokens: int) -> str:
        response = self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return response.content[0].text

    def _openai_chat(self, system: str, user: str, max_tokens: int) -> str:
        response = self._client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return response.choices[0].message.content

    def _gemini_chat(self, system: str, user: str, max_tokens: int) -> str:
        full_prompt = f"{system}\n\n{user}"
        response = self._client.generate_content(
            full_prompt,
            generation_config={"max_output_tokens": max_tokens},
        )
        return response.text
