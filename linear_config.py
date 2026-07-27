"""LinearTools factory for Vegas."""

from agno.tools.linear import LinearTools

from config import settings

LINEAR_INCLUDE_TOOLS = [
    "get_issue_details",
    "get_user_assigned_issues",
    "get_teams_details",
]


def get_linear_tools() -> LinearTools:
    return LinearTools(
        api_key=settings.linear_api_key,
        include_tools=LINEAR_INCLUDE_TOOLS,
    )
