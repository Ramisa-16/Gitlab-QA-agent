"""
QA Agent — orchestrates analysis of a single GitLab project.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.llm import LLMClient
from src.gitlab import GitLabClient
from src.prompts import (
    SYSTEM_TEST_GENERATION,
    build_test_generation_prompt,
    SYSTEM_CODE_ANALYSIS,
    build_analysis_prompt,
)

console = Console()

BRANCH_NAME = "qa-agent/auto-analysis"


class QAAgent:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.llm = LLMClient(
            provider=cfg["llm_provider"],
            api_key=cfg["llm_api_key"],
            model=cfg["llm_model"],
        )
        self.gitlab = GitLabClient(
            url=cfg["gitlab_url"],
            token=cfg["gitlab_token"],
        )
        self.dry_run: bool = cfg.get("dry_run", False)
        self.branch_name: str = cfg.get("branch_name", BRANCH_NAME)

    # ── main entry point ──────────────────────────────────────────────

    def run(self) -> None:
        """Fetch all projects and process each one."""
        group = self.cfg.get("gitlab_group", "")
        projects = self.gitlab.list_projects(group=group)

        if not projects:
            console.print("[yellow]No projects found. Check your token and group settings.[/]")
            return

        console.print(
            Panel(
                f"Found [bold cyan]{len(projects)}[/] project(s) to analyse.\n"
                f"Branch: [bold]{self.branch_name}[/]  |  "
                f"Dry-run: [bold]{'YES' if self.dry_run else 'NO'}[/]",
                title="[bold]QA Agent — Starting Run[/]",
                border_style="cyan",
            )
        )

        for idx, project in enumerate(projects, 1):
            console.rule(
                f"[bold cyan]Project {idx}/{len(projects)}: {project.name}[/]"
            )
            try:
                self._process_project(project)
            except Exception as exc:
                console.print(f"[red]✗ Unhandled error for {project.name}: {exc}[/]")

        console.rule("[bold green]All projects processed[/]")

    # ── per-project workflow ──────────────────────────────────────────

    def _process_project(self, project) -> None:
        console.print(f"  URL: [dim]{project.web_url}[/]")

        # 1. Gather data
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
            transient=True,
        ) as prog:
            t = prog.add_task("Fetching project overview…")
            overview = self.gitlab.get_project_overview(project)

            prog.update(t, description="Fetching source files…")
            files = self.gitlab.get_project_files(project)

        console.print(
            f"  [dim]Overview fetched. {len(files)} source file(s) collected.[/]"
        )

        if not files:
            console.print("  [yellow]No source files found — skipping.[/]")
            return

        # 2. Ensure branch exists
        if not self.dry_run:
            if self.gitlab.branch_exists(project, self.branch_name):
                console.print(f"  [yellow]⚠ Branch '{self.branch_name}' already exists — skipping project.[/]")
                return
            self.gitlab.ensure_branch(project, self.branch_name)

        # 3. Generate test cases
        console.print("  [cyan]→[/] Generating test cases with LLM…")
        test_md = self._generate_test_cases(overview, files)

        # 4. Generate analysis report
        console.print("  [cyan]→[/] Generating code analysis report with LLM…")
        analysis_md = self._generate_analysis(overview, files)

        # 5. Commit (or dry-run print)
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

        if self.dry_run:
            console.print(
                "[yellow]DRY-RUN:[/] Skipping commit. Preview of generated content:"
            )
            console.print(f"\n--- test_cases.md (first 500 chars) ---\n{test_md[:500]}\n")
            console.print(f"\n--- code_analysis.md (first 500 chars) ---\n{analysis_md[:500]}\n")
            return

        self.gitlab.commit_file(
            project=project,
            branch_name=self.branch_name,
            file_path="qa-reports/test_cases.md",
            content=test_md,
            commit_message=(
                f"[AUTO GENERATED] Add comprehensive test cases — {timestamp}\n\n"
                "Generated automatically by QA Agent (AI-powered).\n"
                "Do not edit manually — re-run the agent to regenerate."
            ),
        )

        self.gitlab.commit_file(
            project=project,
            branch_name=self.branch_name,
            file_path="qa-reports/code_analysis.md",
            content=analysis_md,
            commit_message=(
                f"[AUTO GENERATED] Add code quality analysis report — {timestamp}\n\n"
                "Covers: refactoring suggestions, risk prediction, security scan, "
                "secrets detection, performance bottlenecks.\n"
                "Generated automatically by QA Agent (AI-powered)."
            ),
        )

        console.print(f"  [bold green]✓ Done:[/] {project.name}")

    # ── LLM calls ─────────────────────────────────────────────────────

    def _generate_test_cases(self, overview: dict, files: list[dict]) -> str:
        user_prompt = build_test_generation_prompt(overview, files)
        raw = self.llm.chat(
            system=SYSTEM_TEST_GENERATION,
            user=user_prompt,
            max_tokens=8000,
        )
        return self._wrap_header(
            raw,
            title=f"Test Cases — {overview['name']}",
            category="TEST CASES",
        )

    def _generate_analysis(self, overview: dict, files: list[dict]) -> str:
        user_prompt = build_analysis_prompt(overview, files)
        raw = self.llm.chat(
            system=SYSTEM_CODE_ANALYSIS,
            user=user_prompt,
            max_tokens=8000,
        )
        return self._wrap_header(
            raw,
            title=f"Code Quality Analysis — {overview['name']}",
            category="CODE ANALYSIS",
        )

    # ── helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _wrap_header(content: str, title: str, category: str) -> str:
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        header = (
            f"<!-- AUTO GENERATED by QA Agent — do not edit manually -->\n\n"
            f"# {title}\n\n"
            f"> **Generated:** {timestamp}  \n"
            f"> **Category:** {category}  \n"
            f"> **Agent:** QA Agent (AI-powered)  \n\n"
            f"---\n\n"
        )
        return header + content
