#!/usr/bin/env python3
"""
CCOOPEX Self-Serve Library — Web Server

Run:
  bash start_server.sh
  # or manually:
  JIRA_USERNAME=you@block.xyz JIRA_API_TOKEN=... ANTHROPIC_API_KEY=... \
    uvicorn server:app --reload --port 8765

Endpoints:
  GET  /                      → serve static/index.html
  GET  /api/search?jql=...    → Jira search (ACP-filtered)
  GET  /api/issue/{key}       → Jira issue detail (ACP-checked)
  POST /api/ask  {"q":"..."}  → AI natural-language query (Agent SDK)
"""

import os
import sys
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

# ── constants ─────────────────────────────────────────────────────────────────

JIRA_BASE = "https://block.atlassian.net"
PROJECT = "CCOOPEX"

_ACP_SET = frozenset({
    "acp", "attorney-client-privilege", "attorney_client_privilege",
    "privileged", "legal-privileged",
})
_ACP_JQL = (
    'labels NOT IN ("ACP","attorney-client-privilege",'
    '"attorney_client_privilege","privileged","legal-privileged")'
)
_FIELDS = (
    "summary,status,assignee,priority,issuetype,"
    "labels,updated,created,description,comment"
)

# Reuse the system prompt + MCP config from bot.py
_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from bot import SYSTEM_PROMPT as _SYSTEM_PROMPT, MCP_SERVER as _MCP_SERVER  # noqa: E402

# ── app ───────────────────────────────────────────────────────────────────────

app = FastAPI(title="CCOOPEX Self-Serve Library")
app.mount("/static", StaticFiles(directory=str(_HERE / "static")), name="static")


# ── helpers ───────────────────────────────────────────────────────────────────

def _auth():
    username = os.environ.get("JIRA_USERNAME", "")
    token = os.environ.get("JIRA_API_TOKEN", "")
    if not username or not token:
        raise HTTPException(503, "Jira credentials not configured. Set JIRA_USERNAME and JIRA_API_TOKEN.")
    return (username, token)


def _safe_jql(raw: str) -> str:
    import re
    m = re.split(r'\bORDER\s+BY\b', raw, maxsplit=1, flags=re.IGNORECASE)
    where = m[0].strip()
    order = f" ORDER BY {m[1].strip()}" if len(m) > 1 else ""
    return f"project = {PROJECT} AND ({where}) AND {_ACP_JQL}{order}"


def _is_acp(issue: dict) -> bool:
    f = issue.get("fields", {})
    labels = {lbl.lower() for lbl in f.get("labels", [])}
    if labels & _ACP_SET:
        return True
    text = f"{f.get('summary', '')} {f.get('description') or ''}".lower()
    return "attorney-client privilege" in text


def _adf_to_text(node) -> str:
    """Recursively convert Atlassian Document Format → plain text."""
    if not node:
        return ""
    if isinstance(node, str):
        return node
    block_types = {"paragraph", "heading", "listItem", "bulletList",
                   "orderedList", "blockquote", "codeBlock"}
    sep = "\n" if node.get("type") in block_types else ""
    parts = [_adf_to_text(c) for c in node.get("content", [])]
    text = node.get("text", "")
    return text + sep.join(parts)


def _flatten(issue: dict) -> dict:
    f = issue["fields"]
    return {
        "key": issue["key"],
        "summary": f.get("summary", ""),
        "status": (f.get("status") or {}).get("name", ""),
        "statusColor": (f.get("status") or {}).get("statusCategory", {}).get("colorName", ""),
        "assignee": (f.get("assignee") or {}).get("displayName", "Unassigned"),
        "priority": (f.get("priority") or {}).get("name", ""),
        "type": (f.get("issuetype") or {}).get("name", ""),
        "updated": f.get("updated", ""),
        "created": f.get("created", ""),
        "url": f"{JIRA_BASE}/browse/{issue['key']}",
    }


# ── routes ────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index():
    return (_HERE / "static" / "index.html").read_text()


@app.get("/api/search")
async def search(jql: str = "status != Done ORDER BY updated DESC", max: int = 50):
    safe = _safe_jql(jql)
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            f"{JIRA_BASE}/rest/api/3/search/jql",
            params={"jql": safe, "maxResults": max, "fields": _FIELDS},
            auth=_auth(),
        )
        if resp.status_code == 401:
            raise HTTPException(401, "Invalid Jira credentials.")
        resp.raise_for_status()
        data = resp.json()

    issues = [_flatten(i) for i in data.get("issues", []) if not _is_acp(i)]
    return {"issues": issues, "total": data.get("total", len(issues)), "jql": safe}


@app.get("/api/issue/{key}")
async def get_issue(key: str):
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            f"{JIRA_BASE}/rest/api/3/issue/{key}",
            params={"fields": _FIELDS},
            auth=_auth(),
        )
        if resp.status_code == 404:
            raise HTTPException(404, f"{key} not found.")
        resp.raise_for_status()
        issue = resp.json()

    if _is_acp(issue):
        raise HTTPException(403, "This issue is restricted under attorney-client privilege.")

    f = issue["fields"]
    comments = []
    for c in (f.get("comment") or {}).get("comments", [])[-5:]:
        if not _is_acp({"fields": {"labels": [], "summary": _adf_to_text(c.get("body"))}}):
            comments.append({
                "author": (c.get("author") or {}).get("displayName", "Unknown"),
                "body": _adf_to_text(c.get("body")),
                "created": c.get("created", ""),
            })

    return {
        **_flatten(issue),
        "description": _adf_to_text(f.get("description")),
        "comments": comments,
        "labels": f.get("labels", []),
    }


@app.post("/api/ask")
async def ask(request: Request):
    body = await request.json()
    q = (body.get("q") or "").strip()
    if not q:
        raise HTTPException(400, "Query is required.")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise HTTPException(503, "ANTHROPIC_API_KEY not configured.")

    try:
        from claude_agent_sdk import (  # noqa: PLC0415
            query as agent_query, ClaudeAgentOptions,
            AssistantMessage, TextBlock, ResultMessage,
        )
    except ImportError:
        raise HTTPException(503, "claude-agent-sdk not installed.")

    options = ClaudeAgentOptions(
        system_prompt=_SYSTEM_PROMPT,
        mcp_servers={"mcp-atlassian": _MCP_SERVER},
        permission_mode="bypassPermissions",
    )

    parts = []
    async for msg in agent_query(prompt=q, options=options):
        if isinstance(msg, AssistantMessage):
            for block in msg.content:
                if isinstance(block, TextBlock):
                    parts.append(block.text)
        elif isinstance(msg, ResultMessage):
            parts.append(msg.result)

    return {"answer": "".join(parts)}
