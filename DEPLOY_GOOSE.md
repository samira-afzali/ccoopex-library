# Goose Deployment Instructions — CCOOPEX Self-Serve Library

Deploy the FastAPI web app at `~/ccoopex-jira-bot/` to a Block cell site.

---

## App Overview

- **Framework:** FastAPI + uvicorn (Python 3.11)
- **Entry point:** `server.py`, app object is `server:app`
- **Port:** 8765 (default), configurable via `PORT` env var
- **Static assets:** `static/index.html`
- **Dependencies:** `requirements.txt` (`claude-agent-sdk`, `anyio`, `fastapi`, `uvicorn[standard]`, `httpx`)

---

## Required Environment Variables (Secrets)

These must be injected as secrets — do NOT hardcode them:

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Claude API key |
| `JIRA_USERNAME` | Block work email (e.g. samira@block.xyz) |
| `JIRA_API_TOKEN` | Atlassian API token for block.atlassian.net |

The values can be found in `~/ccoopex-jira-bot/.env` on the local machine — use those as the source but store them as secrets in the cell platform, not as plaintext config.

---

## Deployment Steps

1. **Check if a cell already exists** for this service (name suggestion: `ccoopex-library` or `ccoopex-jira-bot`). If one exists, update it rather than creating a new one.

2. **Create or update the cell** with:
   - Source: `~/ccoopex-jira-bot/` (upload the directory, excluding `.env` and `__pycache__`)
   - Runtime: Python 3.11
   - Start command: `uvicorn server:app --host 0.0.0.0 --port $PORT`
   - Install command: `pip install -r requirements.txt`
   - Health check path: `/` (returns 200 HTML)

3. **Inject the three secrets** listed above into the cell's environment.

4. **Confirm the MCP server dependency** — `server.py` spawns `uvx mcp-atlassian --jira-url https://block.atlassian.net` as a subprocess via the Agent SDK. Ensure `uvx` (uv tool runner) is available in the cell runtime, or pre-install `mcp-atlassian` via pip.
   - If `uvx` is not available: add `uv` to the install command: `pip install uv && pip install -r requirements.txt`

5. **Verify the deployment** by hitting the `/api/search` endpoint:
   ```
   GET https://<cell-url>/api/search?jql=status+!=+Done+ORDER+BY+updated+DESC
   ```
   Expected: JSON with `issues` array (may be empty, should not be a 500 or auth error).

6. **Report back** the public URL of the deployed cell.

---

## Files to EXCLUDE from deployment

- `.env` — contains plaintext credentials, must NOT be deployed
- `__pycache__/` — build artifact
- `run.sh`, `bot.py` — CLI bot launcher, not needed for the web server
- `CCOOPEX_Library.ipynb`, `generate_notebook.py` — notebook tooling, not needed

---

## Notes

- The app filters all Jira results for ACP (attorney-client privilege) labels automatically — this is intentional and must be preserved.
- The `/api/ask` endpoint uses the Claude Agent SDK and makes outbound calls to both the Anthropic API and the Jira MCP server — ensure outbound HTTPS is allowed from the cell.
- If the cell platform does not support subprocess spawning (needed for `uvx mcp-atlassian`), the `/api/ask` AI endpoint will fail gracefully with a 503, but `/api/search` and `/api/issue/{key}` will still work.
