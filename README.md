# CCOOPEX Self-Serve Library

A web dashboard for searching and browsing CCOOPEX Jira issues with AI-powered natural language queries.

## Features

- 🔍 **Quick Access** — Pre-built filters for open issues, bugs, high priority, unassigned, and more
- 🤖 **AI Ask** — Natural language queries powered by Claude + MCP Atlassian
- 🔒 **ACP Filtering** — Automatically excludes attorney-client privileged content
- 📋 **Issue Detail** — Click any issue to see full description and recent comments

## Quick Start (Local)

```bash
# 1. Copy .env.example to .env and fill in credentials
cp .env.example .env

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run
bash start_server.sh
```

Open http://localhost:8765

## Deploy to Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/samira-afzali/ccoopex-library)

Set these environment variables in Render:
- `JIRA_USERNAME` — Block work email
- `JIRA_API_TOKEN` — Atlassian API token
- `ANTHROPIC_API_KEY` — Claude API key

## Environment Variables

| Variable | Description |
|---|---|
| `JIRA_USERNAME` | Block work email (e.g. samira@block.xyz) |
| `JIRA_API_TOKEN` | Atlassian API token for block.atlassian.net |
| `ANTHROPIC_API_KEY` | Claude API key |

## Tech Stack

- **Backend:** FastAPI + uvicorn (Python 3.11)
- **Frontend:** Vanilla HTML/CSS/JS (single file)
- **AI:** Claude Agent SDK + MCP Atlassian
- **API:** Jira REST API v3
