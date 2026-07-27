# Vegas

Vegas is a Slack-connected dev agent built with [Agno AgentOS](https://docs.agno.com/agent-os/introduction). It reads Linear tickets, implements changes in a local git workspace, pushes to GitHub, opens a pull request, and reports back in Slack.

If you're interested in AI Engineering or AI Operations classes or AI consulting please visit [Overclock Accelerator](https://overclockaccelerator.com)

## Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- [git](https://git-scm.com/)
- [ngrok](https://ngrok.com/) for local Slack webhooks
- Accounts and API keys for:
  - [OpenAI](https://platform.openai.com/)
  - [Slack](https://api.slack.com/)
  - [Linear](https://linear.app/settings/account/security)
  - [GitHub](https://github.com/settings/tokens) (token with `repo` scope)

## 1. Install

```bash
git clone <this-repo>

uv venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
uv pip install 'agno[os,slack]' openai PyGithub python-dotenv requests
```

## 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in all values:

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | OpenAI API key |
| `OPENAI_MODEL` | Model ID (default: `gpt-4o`) |
| `SLACK_TOKEN` | Slack Bot User OAuth Token (`xoxb-...`) |
| `SLACK_SIGNING_SECRET` | Slack app signing secret |
| `LINEAR_API_KEY` | Linear API key |
| `GITHUB_ACCESS_TOKEN` | GitHub PAT with repo access |
| `GITHUB_REPO` | Target repo as `owner/name` |
| `GITHUB_BASE_BRANCH` | Base branch for PRs (default: `main`) |
| `WORKSPACE_PATH` | Local clone path (default: `./workspace/demo-repo`) |
| `BRANCH_PREFIX` | Feature branch prefix (default: `feature`) |

Configure git credentials so `git push` works against your target repo. The simplest approach is the GitHub CLI (`gh auth login`) or a credential helper with your PAT.

## 3. Prepare the demo GitHub repo

Create a GitHub repository matching `GITHUB_REPO` in your `.env`. Vegas clones it automatically on first run via `git_ensure_repo`.

For a talk demo, seed the repo with a small bug — for example, a broken `hello()` function — so Vegas has something concrete to fix.

## 4. Create a Linear ticket

Create a ticket in Linear describing the work. Vegas needs the issue **UUID**, not the shorthand identifier (`ENG-123`).

To get the UUID:

1. Open the issue in Linear
2. Copy the URL — it contains the UUID:
   `https://linear.app/your-team/issue/ENG-123/some-title` → use the issue page URL or copy the UUID from Linear's issue details / API

When prompting Vegas in Slack, paste the Linear issue URL or UUID directly.

## 5. Set up Slack

Follow the [Agno Slack setup guide](https://docs.agno.com/agent-os/interfaces/slack/setup). Use Agno's sample manifest — you don't need to configure scopes manually.

### 5a. Expose your local server

In a separate terminal:

```bash
ngrok http 7777
```

Copy the HTTPS forwarding URL (e.g. `https://abc123.ngrok-free.app`).

### 5b. Create the Slack app from the manifest

1. Download [manifest.json](https://github.com/agno-agi/agno/blob/main/libs/agno/agno/os/interfaces/slack/manifest.json) from the Agno repo (linked from the [Slack setup docs](https://docs.agno.com/agent-os/interfaces/slack/setup))
2. Replace both occurrences of `https://YOUR-URL` with your ngrok URL (no trailing slash)
3. Optionally rename the bot display name to "Vegas" in the manifest
4. Go to [api.slack.com/apps](https://api.slack.com/apps) → **Create New App** → **From a manifest**
5. Select your workspace, choose **JSON**, paste the manifest contents
6. Click **Create**

### 5c. Enable Agents & AI Apps

In your Slack app settings:

1. Click **Agents & AI Apps** in the sidebar
2. Toggle the feature **On**

This enables streaming responses in Slack's assistant UI.

### 5d. Install the app and copy credentials

1. Click **Install App** → **Install to Workspace** → **Allow**
2. Copy the **Bot User OAuth Token** (`xoxb-...`) → set as `SLACK_TOKEN` in `.env`
3. Go to **Basic Information** → **App Credentials** → copy **Signing Secret** → set as `SLACK_SIGNING_SECRET` in `.env`

### 5e. Verify event subscriptions

After starting Vegas (step 6), confirm Slack's event subscription verification succeeds:

- Events URL: `https://YOUR-NGROK-URL/slack/events`
- Interactivity URL: `https://YOUR-NGROK-URL/slack/interactions`

If verification failed before the server was running, retry after starting Vegas.

## 6. Run Vegas

```bash
python app.py
```

AgentOS starts on [http://localhost:7777](http://localhost:7777). API docs: [http://localhost:7777/docs](http://localhost:7777/docs)

## 7. Demo in Slack

### DM Vegas

Find **Vegas** under **Apps** in Slack and send:

```
Implement this Linear ticket: https://linear.app/your-team/issue/ENG-123/your-issue-title
```

### Channel mention

```
/invite @Vegas
@Vegas implement ticket https://linear.app/your-team/issue/ENG-123/your-issue-title
```

### What Vegas does

1. Reads the Linear ticket via `LinearTools`
2. Creates a feature branch locally (`feature/{slugified-title}`)
3. Writes code in the local workspace
4. Commits and pushes via git
5. Opens a PR to `main` via `GithubTools`
6. Replies in Slack with the PR link

## Architecture

```
Slack → AgentOS (/slack/events) → Vegas Agent
                                    ├── LinearTools  (read tickets)
                                    ├── GithubTools  (PRs, comments)
                                    ├── git_tools    (local read/write/branch/push)
                                    └── Guardrails   (tool allowlists + prompt injection)
```

## Guardrails

Vegas enforces restrictions via:

1. **Tool allowlists** — `include_tools` on `LinearTools` and `GithubTools` limits available actions
2. **Prompt injection protection** — Agno's `PromptInjectionGuardrail` pre-hook
3. **System prompt rules** — no repo creation/deletion, no Linear issue creation, no merges without explicit request

## Known limitations

- **Linear issue IDs:** `get_issue_details` requires the Linear UUID, not the `ENG-123` shorthand. Provide the full issue URL or UUID.
- **ngrok URLs change** on each restart — update the Slack app manifest and reinstall if your ngrok URL changes.
- **Git authentication:** Vegas uses local `git push`. Ensure your machine is authenticated to GitHub before demoing.

## Project structure

```
├── app.py              # AgentOS entry point
├── config.py           # Environment configuration
├── prompts.py          # Workflow instructions
├── linear_config.py    # LinearTools allowlist
├── tools/
│   ├── git_tools.py    # Local git/workspace tools
│   └── github_config.py # GithubTools allowlist + merge helper
├── .env.example
└── README.md
```

## References

- [Agno AgentOS introduction](https://docs.agno.com/agent-os/introduction)
- [Agno Slack setup](https://docs.agno.com/agent-os/interfaces/slack/setup)
- [LinearTools docs](https://docs.agno.com/tools/toolkits/others/linear)
- [GithubTools docs](https://docs.agno.com/tools/toolkits/others/github)
