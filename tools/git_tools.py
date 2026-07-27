"""Thin local git and workspace file tools with repo allowlist enforcement."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from agno.tools import tool

from config import settings


def _run_git(args: list[str], cwd: Path) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "git command failed")
    return result.stdout.strip()


def _resolve_workspace_path(relative_path: str = ".") -> Path:
    workspace = settings.workspace_path
    target = (workspace / relative_path).resolve()
    if not str(target).startswith(str(workspace)):
        raise ValueError(f"Path escapes workspace: {relative_path}")
    return target


def _validate_branch_name(branch: str) -> None:
    prefix = settings.branch_prefix.rstrip("/")
    expected_prefix = f"{prefix}/"
    if not branch.startswith(expected_prefix):
        raise ValueError(f"Branch must start with '{expected_prefix}', got '{branch}'")
    if not re.fullmatch(r"[a-zA-Z0-9._/-]+", branch):
        raise ValueError(f"Invalid branch name: {branch}")


def _remote_matches_repo(remote_url: str) -> bool:
    repo = settings.github_repo.lower()
    normalized = remote_url.lower().removesuffix(".git")
    return normalized.endswith(repo) or normalized.endswith(f"/{repo.split('/')[-1]}")


def _ensure_repo_ready() -> Path:
    workspace = settings.workspace_path

    if not (workspace / ".git").exists():
        workspace.parent.mkdir(parents=True, exist_ok=True)
        clone_url = f"https://github.com/{settings.github_repo}.git"
        if workspace.exists() and any(workspace.iterdir()):
            raise ValueError(f"Workspace {workspace} exists but is not a git repository")
        _run_git(["clone", clone_url, str(workspace)], cwd=workspace.parent)

    remote_url = _run_git(["remote", "get-url", "origin"], cwd=workspace)
    if not _remote_matches_repo(remote_url):
        raise ValueError(
            f"Workspace remote '{remote_url}' does not match allowlisted repo '{settings.github_repo}'"
        )
    return workspace


@tool
def read_workspace_file(relative_path: str) -> str:
    """Read a file from the local git workspace.

    Args:
        relative_path: Path relative to the workspace root.
    """
    path = _resolve_workspace_path(relative_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {relative_path}")
    return path.read_text(encoding="utf-8")


@tool
def write_workspace_file(relative_path: str, content: str) -> str:
    """Write a file in the local git workspace.

    Args:
        relative_path: Path relative to the workspace root.
        content: Full file contents to write.
    """
    path = _resolve_workspace_path(relative_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return f"Wrote {relative_path} ({len(content)} bytes)"


@tool
def list_workspace_files(relative_path: str = ".") -> str:
    """List files and directories in the local git workspace.

    Args:
        relative_path: Directory relative to the workspace root.
    """
    directory = _resolve_workspace_path(relative_path)
    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {relative_path}")

    entries = sorted(directory.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    lines = []
    for entry in entries:
        suffix = "/" if entry.is_dir() else ""
        rel = entry.relative_to(settings.workspace_path)
        lines.append(f"{rel}{suffix}")
    return "\n".join(lines) if lines else "(empty directory)"


@tool
def git_ensure_repo() -> str:
    """Clone the allowlisted GitHub repo into the workspace if needed and verify the remote."""
    workspace = _ensure_repo_ready()
    branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=workspace)
    remote_url = _run_git(["remote", "get-url", "origin"], cwd=workspace)
    return f"Workspace ready at {workspace} (remote: {remote_url}, branch: {branch})"


@tool
def git_create_branch(branch: str) -> str:
    """Create and checkout a feature branch from the configured base branch.

    Args:
        branch: Feature branch name, must start with the configured branch prefix.
    """
    _validate_branch_name(branch)
    workspace = _ensure_repo_ready()
    _run_git(["checkout", settings.github_base_branch], cwd=workspace)
    _run_git(["pull", "origin", settings.github_base_branch], cwd=workspace)
    _run_git(["checkout", "-b", branch], cwd=workspace)
    return f"Created and checked out branch '{branch}' from '{settings.github_base_branch}'"


@tool
def git_status() -> str:
    """Show short git status for the local workspace."""
    workspace = _ensure_repo_ready()
    return _run_git(["status", "--short"], cwd=workspace) or "Working tree clean"


@tool
def git_commit_and_push(branch: str, commit_message: str) -> str:
    """Stage all changes, commit, and push to origin on the given branch.

    Args:
        branch: Feature branch name to push.
        commit_message: Git commit message.
    """
    _validate_branch_name(branch)
    workspace = _ensure_repo_ready()
    current_branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=workspace)
    if current_branch != branch:
        raise ValueError(f"Expected branch '{branch}', but currently on '{current_branch}'")

    _run_git(["add", "-A"], cwd=workspace)
    status = _run_git(["status", "--porcelain"], cwd=workspace)
    if not status:
        return "No changes to commit"

    _run_git(["commit", "-m", commit_message], cwd=workspace)
    _run_git(["push", "-u", "origin", branch], cwd=workspace)
    return f"Committed and pushed branch '{branch}'"


def get_git_tools() -> list:
    """Return all local git/workspace tools for the agent."""
    return [
        read_workspace_file,
        write_workspace_file,
        list_workspace_files,
        git_ensure_repo,
        git_create_branch,
        git_status,
        git_commit_and_push,
    ]
