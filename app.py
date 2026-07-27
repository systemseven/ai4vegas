"""Vegas — Slack-connected dev agent on Agno AgentOS."""

from pathlib import Path

from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.models.openai import OpenAIChat
from agno.os import AgentOS
from agno.os.interfaces.slack import Slack

from config import settings
from linear_config import get_linear_tools
from prompts import build_vegas_instructions
from tools.github_config import get_github_tools, get_merge_tool
from tools.git_tools import get_git_tools

Path("db").mkdir(exist_ok=True)

vegas = Agent(
    name="Vegas",
    model=OpenAIChat(id=settings.openai_model),
    db=SqliteDb(session_table="vegas_sessions", db_file="db/vegas.db"),
    tools=[
        get_linear_tools(),
        get_github_tools(),
        get_merge_tool(),
        *get_git_tools(),
    ],
    instructions=build_vegas_instructions(),
    add_history_to_context=True,
    num_history_runs=5,
    add_datetime_to_context=True,
    markdown=True,
)

agent_os = AgentOS(
    description="Vegas dev agent — Linear tickets to GitHub PRs via Slack",
    agents=[vegas],
    interfaces=[
        Slack(
            agent=vegas,
            reply_to_mentions_only=True,
        )
    ],
)

app = agent_os.get_app()


def main() -> None:
    agent_os.serve(app="app:app", reload=True)


if __name__ == "__main__":
    main()
