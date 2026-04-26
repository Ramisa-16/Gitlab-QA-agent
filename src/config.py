"""
Configuration loader — reads .env, persists LLM choice, prompts user if no key found.
"""

import os
import sys
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv, set_key
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.panel import Panel

console = Console()

ENV_PATH = Path(__file__).parent.parent / ".env"

PROVIDERS = {
    "anthropic": {
        "key_env": "ANTHROPIC_API_KEY",
        "model_env": "ANTHROPIC_MODEL",
        "default_model": "claude-haiku-4-5",
        "label": "Anthropic (Claude)",
    },
    "openai": {
        "key_env": "OPENAI_API_KEY",
        "model_env": "OPENAI_MODEL",
        "default_model": "gpt-4o-mini",
        "label": "OpenAI (GPT)",
    },
    "gemini": {
        "key_env": "GEMINI_API_KEY",
        "model_env": "GEMINI_MODEL",
        "default_model": "gemini-2.5-flash",
        "label": "Google Gemini",
    },
}


def load_config() -> dict:
    """Load and validate configuration. Prompt user for missing LLM credentials."""
    load_dotenv(ENV_PATH, override=True)

    cfg = {
        "gitlab_url": os.getenv("GITLAB_URL", "http://127.0.0.1:8888").rstrip("/"),
        "gitlab_token": os.getenv("GITLAB_TOKEN", ""),
        "gitlab_group": os.getenv("GITLAB_GROUP", ""),
        "dry_run": os.getenv("DRY_RUN", "0") == "1",
        "branch_name": "qa-agent/auto-analysis",
    }

    if not cfg["gitlab_token"]:
        console.print("[bold red]ERROR:[/] GITLAB_TOKEN is not set in .env")
        sys.exit(1)

    # ── Resolve LLM provider ──────────────────────────────────────────
    provider, api_key, model = _resolve_llm()
    cfg["llm_provider"] = provider
    cfg["llm_api_key"] = api_key
    cfg["llm_model"] = model

    return cfg


def _resolve_llm() -> tuple[str, str, str]:
    """
    Return (provider, api_key, model).
    Priority:
      1. LLM_PROVIDER + LLM_API_KEY already set in .env
      2. Any provider-specific key present in .env
      3. Prompt the user
    """
    # Already persisted from a previous run
    persisted_provider = os.getenv("LLM_PROVIDER", "").strip()
    persisted_key = os.getenv("LLM_API_KEY", "").strip()
    persisted_model = os.getenv("LLM_MODEL", "").strip()

    if persisted_provider and persisted_key:
        p = PROVIDERS.get(persisted_provider)
        model = persisted_model or (p["default_model"] if p else "")
        console.print(
            f"[green]✓[/] Using persisted LLM: [bold]{persisted_provider}[/] / {model}"
        )
        return persisted_provider, persisted_key, model

    # Auto-detect from provider-specific keys
    for name, meta in PROVIDERS.items():
        key = os.getenv(meta["key_env"], "").strip()
        if key:
            model_env = os.getenv(meta["model_env"], "").strip()
            model = model_env or meta["default_model"]
            console.print(
                f"[green]✓[/] Auto-detected LLM: [bold]{name}[/] / {model}"
            )
            _persist_llm(name, key, model)
            return name, key, model

    # Nothing found — prompt user
    return _prompt_llm()


def _prompt_llm() -> tuple[str, str, str]:
    """Interactively ask the user to choose a provider and enter an API key."""
    console.print(
        Panel(
            "[yellow]No LLM API key found.[/]\n"
            "Please choose a provider and enter your API key to continue.",
            title="[bold]QA Agent — LLM Setup[/]",
            border_style="yellow",
        )
    )

    choices = list(PROVIDERS.keys())
    for i, name in enumerate(choices, 1):
        console.print(f"  [bold cyan]{i}.[/] {PROVIDERS[name]['label']}")

    choice_str = Prompt.ask(
        "\nEnter number", choices=[str(i) for i in range(1, len(choices) + 1)]
    )
    provider = choices[int(choice_str) - 1]
    meta = PROVIDERS[provider]

    api_key = Prompt.ask(f"Enter your [bold]{meta['label']}[/] API key", password=True)
    if not api_key.strip():
        console.print("[red]No API key entered. Exiting.[/]")
        sys.exit(1)

    default_model = os.getenv(meta["model_env"], "").strip() or meta["default_model"]
    model_input = Prompt.ask(f"Model name", default=default_model)
    model = model_input.strip() or default_model

    save = Confirm.ask("Save this choice to .env for future runs?", default=True)
    if save:
        _persist_llm(provider, api_key.strip(), model)

    return provider, api_key.strip(), model


def _persist_llm(provider: str, api_key: str, model: str) -> None:
    """Write LLM choice back to .env."""
    set_key(str(ENV_PATH), "LLM_PROVIDER", provider)
    set_key(str(ENV_PATH), "LLM_API_KEY", api_key)
    set_key(str(ENV_PATH), "LLM_MODEL", model)
