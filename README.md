# CCOOPEX Self-Serve Library

A web dashboard for searching and browsing CCOOPEX Jira issues with AI-powered natural language queries.

![CCOOPEX Self-Serve Library](https://img.shields.io/badge/CCOOPEX-Self--Serve%20Library-0052cc?style=for-the-badge)

## Features

- 🔍 **Quick Access** — Pre-built filters for open issues, bugs, high priority, unassigned, and more
- 🤖 **AI Ask** — Natural language queries powered by Claude + MCP Atlassian
- 🔒 **ACP Filtering** — Automatically excludes attorney-client privileged content
- 📋 **Issue Detail** — Click any issue to see full description and recent comments

---

## Setup Instructions

### Prerequisites

- **Python 3.11** (check with `python3.11 --version`)
- **Git** (check with `git --version`)
- The following credentials:
  - **Jira API Token** — generate one at https://id.atlassian.com/manage-profile/security/api-tokens
  - **Anthropic API Key** — for the AI Ask feature (optional — search still works without it)

---

### Step 1: Clone the repository

```bash
git clone https://github.com/samira-afzali/ccoopex-library.git
cd ccoopex-library
```

### Step 2: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Set up your credentials

Copy the example environment file and fill in your values:

```bash
cp .env.example .env
```

Open `.env` in a text editor and replace the placeholders:

```
JIRA_USERNAME="your-email@block.xyz"
JIRA_API_TOKEN="your-atlassian-api-token"
ANTHROPIC_API_KEY="your-anthropic-api-key"
```

| Variable | Where to get it |
|---|---|
| `JIRA_USERNAME` | Your Block work email |
| `JIRA_API_TOKEN` | [Atlassian API Tokens](https://id.atlassian.com/manage-profile/security/api-tokens) → Create API token |
| `ANTHROPIC_API_KEY` | Your Anthropic API key (optional — only needed for AI Ask) |

### Step 4: Start the server

```bash
bash start_server.sh
```

### Step 5: Open in your browser

Go to **http://localhost:8765**

---

## Quick Start (copy-paste)

```bash
git clone https://github.com/samira-afzali/ccoopex-library.git
cd ccoopex-library
pip install -r requirements.txt
cp .env.example .env
# ← Edit .env with your credentials
bash start_server.sh
```

---

## Docker (alternative)

```bash
git clone https://github.com/samira-afzali/ccoopex-library.git
cd ccoopex-library
cp .env.example .env
# ← Edit .env with your credentials
docker build -t ccoopex-library .
docker run -p 8765:8080 --env-file .env ccoopex-library
```

Open **http://localhost:8765**

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `python3.11: command not found` | Install Python 3.11 via `brew install python@3.11` or from python.org |
| `ModuleNotFoundError: No module named 'fastapi'` | Run `pip install -r requirements.txt` |
| Server starts but search returns errors | Check that your `.env` credentials are correct |
| `401 Invalid Jira credentials` | Regenerate your Jira API token and update `.env` |
| AI Ask returns 503 | `ANTHROPIC_API_KEY` is missing or `claude-agent-sdk` is not installed |

## Tech Stack

- **Backend:** FastAPI + uvicorn (Python 3.11)
- **Frontend:** Vanilla HTML/CSS/JS (single file)
- **AI:** Claude Agent SDK + MCP Atlassian
- **API:** Jira REST API v3
