"""GithubTools factory and merge helper for Vegas."""

from __future__ import annotations

from os import getenv

from agno.tools import tool
from agno.tools.github import GithubTools
from github import Github

from config import settings

GITHUB_INCLUDE_TOOLS = [
    "get_repository",
    "list_branches",
    "get_file_content",
    "get_directory_content",
    "get_pull_request",
    "get_pull_requests",
    "create_pull_request",
    "comment_on_issue",
    "create_pull_request_comment",
    "search_code",
]


def get_github_tools() -> GithubTools:
    return GithubTools(
        access_token=settings.github_access_token,
        base_url=settings.github_base_url,
        include_tools=GITHUB_INCLUDE_TOOLS,
    )


def _assert_allowed_repo(repo_name: str) -> None:
    if repo_name.lower() != settings.github_repo.lower():
        raise ValueError(
            f"Repo '{repo_name}' is not allowlisted. Only '{settings.github_repo}' is permitted."
        )


@tool
def merge_pull_request(repo_name: str, pr_number: int) -> str:
    """Merge an approved pull request. Only works on the allowlisted repository.

    Args:
        repo_name: GitHub repository in owner/repo format.
        pr_number: Pull request number to merge.
    """
    _assert_allowed_repo(repo_name)
    token = settings.github_access_token or getenv("GITHUB_ACCESS_TOKEN")
    client = Github(token, base_url=settings.github_base_url)
    repo = client.get_repo(repo_name)
    pull_request = repo.get_pull(pr_number)

    if pull_request.is_merged():
        return f"PR #{pr_number} is already merged"

    merge_result = pull_request.merge()
    return f"Merged PR #{pr_number}: {merge_result.sha}"


def get_merge_tool():
    return merge_pull_request
