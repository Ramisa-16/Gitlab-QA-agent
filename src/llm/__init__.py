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
    def chat(self, system: str, user: str, max_tokens: int = 8000) -> dict:
        """
        Send a chat request and return a dict with content and token usage.
        Returns: {"content": str, "input_tokens": int, "output_tokens": int}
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

    def _anthropic_chat(self, system: str, user: str, max_tokens: int) -> dict:
        response = self._client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return {
            "content": response.content[0].text,
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
        }

    def _openai_chat(self, system: str, user: str, max_tokens: int) -> dict:
        response = self._client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return {
            "content": response.choices[0].message.content,
            "input_tokens": response.usage.prompt_tokens,
            "output_tokens": response.usage.completion_tokens,
        }

    def _gemini_chat(self, system: str, user: str, max_tokens: int) -> dict:
        full_prompt = f"{system}\n\n{user}"
        response = self._client.generate_content(
            full_prompt,
            generation_config={"max_output_tokens": max_tokens},
        )
        # Gemini doesn't always expose token counts, estimate based on text length
        input_tokens = len(full_prompt) // 4  # rough estimate: 1 token ≈ 4 chars
        output_tokens = len(response.text) // 4
        
        return {
            "content": response.text,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
        }
