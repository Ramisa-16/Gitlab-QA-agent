"""
CLI entry point — parses args, loads config, launches QA Agent.
"""

import click
from rich.console import Console
from rich.panel import Panel

console = Console()

BANNER = r"""
  ___    _       _                    _
 / _ \  / \     / \   __ _  ___ _ __ | |_
| | | |/ _ \   / _ \ / _` |/ _ \ '_ \| __|
| |_| / ___ \ / ___ \ (_| |  __/ | | | |_
 \__\_\_/  \_/_/   \_\__, |\___|_| |_|\__|
                      |___/
"""


@click.command()
@click.option(
    "--dry-run",
    is_flag=True,
    default=None,
    help="Analyse and generate reports but do NOT push to GitLab.",
)
@click.option(
    "--group",
    default=None,
    help="GitLab group ID or path to restrict scanning (overrides .env).",
)
@click.option(
    "--branch",
    default=None,
    help="Branch name to push reports to (default: qa-agent/auto-analysis).",
)
@click.option(
    "--reset-llm",
    is_flag=True,
    default=False,
    help="Forget persisted LLM choice and prompt again.",
)
def main(dry_run, group, branch, reset_llm):
    """QA Agent — automated test generation & code analysis for GitLab repos."""
    console.print(f"[bold cyan]{BANNER}[/]")
    console.print(
        Panel(
            "Automated QA analysis powered by AI.\n"
            "Generates test cases, refactoring suggestions, security scans, "
            "secrets detection, and performance reports.",
            title="[bold]Welcome to QA Agent[/]",
            border_style="cyan",
        )
    )

    # Reset LLM if requested
    if reset_llm:
        _clear_llm_from_env()

    from src.config import load_config
    cfg = load_config()

    # CLI overrides
    if dry_run is not None:
        cfg["dry_run"] = dry_run
    if group is not None:
        cfg["gitlab_group"] = group
    if branch is not None:
        cfg["branch_name"] = branch

    from src.agents import QAAgent
    agent = QAAgent(cfg)
    agent.run()


def _clear_llm_from_env():
    """Remove persisted LLM settings so the user is prompted again."""
    from pathlib import Path
    from dotenv import set_key

    env_path = Path(__file__).parent.parent / ".env"
    for key in ("LLM_PROVIDER", "LLM_API_KEY", "LLM_MODEL"):
        set_key(str(env_path), key, "")
    console.print("[yellow]LLM credentials cleared — you will be prompted to enter new ones.[/]")
