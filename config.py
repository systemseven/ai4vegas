"""Environment configuration for Vegas."""

from dataclasses import dataclass
from os import getenv
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    openai_model: str
    slack_token: str
    slack_signing_secret: str
    linear_api_key: str
    github_access_token: str
    github_base_url: str
    github_repo: str
    github_base_branch: str
    workspace_path: Path
    branch_prefix: str


def _require(name: str) -> str:
    value = getenv(name)
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def load_settings() -> Settings:
    return Settings(
        openai_api_key=_require("OPENAI_API_KEY"),
        openai_model=getenv("OPENAI_MODEL", "gpt-4o"),
        slack_token=_require("SLACK_TOKEN"),
        slack_signing_secret=_require("SLACK_SIGNING_SECRET"),
        linear_api_key=_require("LINEAR_API_KEY"),
        github_access_token=_require("GITHUB_ACCESS_TOKEN"),
        github_base_url=getenv("GITHUB_BASE_URL", "https://api.github.com"),
        github_repo=_require("GITHUB_REPO"),
        github_base_branch=getenv("GITHUB_BASE_BRANCH", "main"),
        workspace_path=Path(getenv("WORKSPACE_PATH", "./workspace/demo-repo")).resolve(),
        branch_prefix=getenv("BRANCH_PREFIX", "feature/"),
    )


settings = load_settings()
