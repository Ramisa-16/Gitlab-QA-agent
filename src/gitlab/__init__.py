"""
GitLab API client — handles authentication, project listing, file fetching, and commits.
"""

from __future__ import annotations

import base64
import os
from typing import Optional, List, Dict, Any

import gitlab
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


class GitLabClient:
    """Manages all GitLab API interactions."""

    def __init__(self, url: str, token: str):
        """Initialize GitLab client with URL and personal access token."""
        self.url = url.rstrip("/")
        self.token = token
        self.gl = gitlab.Gitlab(self.url, private_token=token)
        
        # Test connection
        try:
            self.gl.auth()
            console.print(f"[green]✓[/] Authenticated to GitLab: [bold]{self.url}[/]")
        except Exception as e:
            console.print(f"[red]✗ Failed to authenticate to GitLab:[/] {e}")
            raise

    # ── project discovery ──────────────────────────────────────────────

    def list_projects(self, group: str = "") -> List[Any]:
        """
        List all projects accessible by the token.
        If group is specified, list only projects in that group.
        
        Args:
            group: GitLab group ID or path (empty string = all projects)
        
        Returns:
            List of gitlab.v4.objects.Project objects
        """
        try:
            if group:
                # Try to get group by ID or path
                try:
                    grp = self.gl.groups.get(group, lazy=True)
                    projects = grp.projects.list(all=True)
                except gitlab.exceptions.GitlabGetError:
                    console.print(f"[yellow]Group '{group}' not found; listing all accessible projects.[/]")
                    projects = self.gl.projects.list(all=True)
            else:
                projects = self.gl.projects.list(all=True)
            
            return projects
        except Exception as e:
            console.print(f"[red]Failed to list projects:[/] {e}")
            return []

    # ── project data extraction ────────────────────────────────────────

    def get_project_overview(self, project) -> Dict[str, Any]:
        """
        Fetch high-level project information (name, description, languages, README).
        
        Args:
            project: gitlab.v4.objects.Project object
        
        Returns:
            Dictionary with project metadata
        """
        overview = {
            "id": project.id,
            "name": project.name,
            "path": project.path,
            "description": project.description or "",
            "web_url": project.web_url,
            "readme": "",
            "languages": {},
        }

        # Fetch README
        try:
            readme_file = project.repository_tree(recursive=True)
            for item in readme_file:
                if item["name"].upper() in ("README.MD", "README.TXT", "README"):
                    try:
                        f = project.files.get(item["path"], ref=project.default_branch)
                        overview["readme"] = f.decode().decode("utf-8", errors="ignore")[:4000]
                    except Exception:
                        pass
                    break
        except Exception:
            pass

        # Fetch language statistics
        try:
            stats = project.languages()
            overview["languages"] = stats if isinstance(stats, dict) else {}
        except Exception:
            pass

        return overview

    def get_project_files(self, project, max_files: int = 100, max_size_per_file: int = 50000) -> List[Dict[str, Any]]:
        """
        Fetch source code files from the project (Python, JavaScript, Java, Go, etc.).
        
        Args:
            project: gitlab.v4.objects.Project object
            max_files: Maximum number of files to fetch
            max_size_per_file: Maximum size per file in bytes
        
        Returns:
            List of dicts with 'path' and 'content' keys
        """
        files = []
        source_extensions = {
            ".py", ".js", ".ts", ".java", ".go", ".rs", ".cpp", ".c", ".h", ".hpp",
            ".cs", ".rb", ".php", ".swift", ".kt", ".scala", ".r", ".m", ".mm",
            ".json", ".yaml", ".yml", ".xml", ".sql", ".html", ".css", ".ipynb", ".csv", ".md",
        }

        try:
            tree = project.repository_tree(recursive=True, all=True, ref=project.default_branch)
        except Exception as e:
            console.print(f"[yellow]Could not fetch file tree:[/] {e}")
            return []

        for item in tree:
            if len(files) >= max_files:
                break

            if item["type"] != "blob":
                continue

            # Filter by extension
            if not any(item["path"].endswith(ext) for ext in source_extensions):
                continue

            try:
                f = project.files.get(item["path"], ref=project.default_branch)
                content = f.decode().decode("utf-8", errors="ignore")
                
                # Truncate large files
                if len(content) > max_size_per_file:
                    content = content[:max_size_per_file] + "\n\n... (truncated)"
                
                files.append({
                    "path": item["path"],
                    "content": content,
                    "size": len(content),
                })
            except Exception:
                # Skip files that can't be decoded
                continue

        return files

    # ── branch management ──────────────────────────────────────────────

    def ensure_branch(self, project, branch_name: str) -> bool:
        """
        Create a new branch from the default branch if it doesn't exist.
        
        Args:
            project: gitlab.v4.objects.Project object
            branch_name: Name of the branch to create
        
        Returns:
            True if branch exists or was created; False on error
        """
        try:
            # Check if branch already exists
            project.branches.get(branch_name)
            console.print(f"  [dim]Branch '{branch_name}' already exists.[/]")
            return True
        except gitlab.exceptions.GitlabGetError:
            # Branch doesn't exist; create it
            pass
        except Exception as e:
            console.print(f"  [yellow]Error checking branch:[/] {e}")
            return False

        try:
            project.branches.create({"branch": branch_name, "ref": project.default_branch})
            console.print(f"  [green]✓[/] Created branch: [bold]{branch_name}[/]")
            return True
        except Exception as e:
            console.print(f"  [red]Failed to create branch '{branch_name}':[/] {e}")
            return False
        
    def branch_exists(self, project, branch_name: str) -> bool:
        """Return True if the branch already exists in the project."""
        try:
            project.branches.get(branch_name)
            return True
        except gitlab.exceptions.GitlabGetError:
            return False

    # ── file operations ───────────────────────────────────────────────

    def commit_file(
        self,
        project,
        branch_name: str,
        file_path: str,
        content: str,
        commit_message: str,
    ) -> bool:
        """
        Create or update a file and commit it to the specified branch.
        
        Args:
            project: gitlab.v4.objects.Project object
            branch_name: Target branch
            file_path: Path within the repository (e.g., "qa-reports/test_cases.md")
            content: File content (string)
            commit_message: Commit message
        
        Returns:
            True if successful; False otherwise
        """
        try:
            # Check if file already exists
            try:
                existing = project.files.get(file_path, ref=branch_name)
                # File exists; update it
                existing.content = content
                existing.commit_message = commit_message
                existing.save(branch=branch_name)
                console.print(f"  [cyan]✓[/] Updated: {file_path}")
            except gitlab.exceptions.GitlabGetError:
                # File doesn't exist; create it
                project.files.create(
                    {
                        "file_path": file_path,
                        "branch": branch_name,
                        "content": content,
                        "commit_message": commit_message,
                    }
                )
                console.print(f"  [cyan]✓[/] Created: {file_path}")

            return True
        except Exception as e:
            console.print(f"  [red]Failed to commit '{file_path}':[/] {e}")
            return False

