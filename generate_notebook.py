"""
Run once to create CCOOPEX_Library.ipynb with correct JSON escaping.
  python3.11 generate_notebook.py
"""

import json, os

def cell(source, kind="code"):
    return {
        "cell_type": kind,
        "metadata": {},
        "source": source,
        **({"outputs": [], "execution_count": None} if kind == "code" else {}),
    }

SETUP = """\
import os, sys
sys.path.insert(0, os.path.expanduser('~/ccoopex-jira-bot'))

import ipywidgets as widgets
from IPython.display import display, HTML, clear_output
from jira_helpers import init_jira, fetch_df, render_df, get_issue_html

jira = init_jira()
"""

LIBRARY = """\
QUERIES = [
    ("📋  Open Issues",     'status != Done ORDER BY updated DESC'),
    ("🔄  In Progress",     'status = "In Progress" ORDER BY updated DESC'),
    ("🐛  Bugs",            'issuetype = Bug AND status != Done ORDER BY priority ASC'),
    ("🔔  Recent (7 d)",    'updated >= -7d ORDER BY updated DESC'),
    ("👤  My Issues",       'assignee = currentUser() AND status != Done ORDER BY updated DESC'),
    ("⚡  High Priority",   'priority in (High,Critical,Highest) AND status != Done ORDER BY priority ASC'),
    ("📭  Unassigned",      'assignee is EMPTY AND status != Done ORDER BY created DESC'),
    ("✅  Recently Closed", 'status = Done AND updated >= -14d ORDER BY updated DESC'),
]

out = widgets.Output()

def _make_handler(label, jql):
    def _h(b):
        with out:
            clear_output(wait=True)
            print(f"Loading {label}…")
            try:
                df = fetch_df(jira, jql)
                clear_output(wait=True)
                display(render_df(df, label))
            except Exception as e:
                clear_output(wait=True)
                print(f"Error: {e}")
    return _h

btns = []
for label, jql in QUERIES:
    b = widgets.Button(
        description=label,
        layout=widgets.Layout(width='auto', height='38px'),
        style={'font_weight': '500'},
    )
    b.on_click(_make_handler(label, jql))
    btns.append(b)

custom = widgets.Text(
    placeholder='JQL or summary ~ "keyword"',
    layout=widgets.Layout(width='460px'),
)
go_btn = widgets.Button(
    description='Search',
    button_style='primary',
    layout=widgets.Layout(width='80px'),
)

def _on_search(b=None):
    jql = custom.value.strip()
    if not jql:
        return
    with out:
        clear_output(wait=True)
        print("Searching…")
        try:
            df = fetch_df(jira, jql)
            clear_output(wait=True)
            display(render_df(df, f'Custom: {jql[:60]}'))
        except Exception as e:
            clear_output(wait=True)
            print(f"Error: {e}")

go_btn.on_click(_on_search)
custom.on_submit(_on_search)

header = widgets.HTML('''
<div style="font-family:-apple-system,sans-serif;padding:4px 0 12px">
  <div style="display:flex;align-items:center;gap:10px;margin-bottom:4px">
    <div style="background:#0052cc;color:#fff;border-radius:6px;width:28px;height:28px;
                display:grid;place-items:center;font-weight:700;font-size:13px">CC</div>
    <div style="font-weight:700;font-size:16px">CCOOPEX Self-Serve Library</div>
  </div>
  <div style="font-size:12px;color:#6b7280;padding-left:38px">
    Click a category to load issues &middot; use custom search for JQL queries
  </div>
</div>
''')

btn_grid = widgets.GridBox(
    btns,
    layout=widgets.Layout(
        grid_template_columns='repeat(4, auto)',
        grid_gap='8px',
        margin='0 0 8px',
    ),
)

display(widgets.VBox([
    header,
    btn_grid,
    widgets.HBox(
        [widgets.Label('🔍 Custom:'), custom, go_btn],
        layout=widgets.Layout(align_items='center', gap='8px', margin='4px 0 12px'),
    ),
    out,
]))
"""

ISSUE_DETAIL = """\
key_in = widgets.Text(
    placeholder='CCOOPEX-123',
    description='Ticket:',
    layout=widgets.Layout(width='260px'),
)
lookup_btn = widgets.Button(description='Look up', button_style='info')
detail_out = widgets.Output()

def _on_lookup(b=None):
    k = key_in.value.strip().upper()
    if not k:
        return
    with detail_out:
        clear_output(wait=True)
        print(f"Loading {k}…")
        try:
            display(get_issue_html(jira, k))
        except PermissionError as e:
            clear_output(wait=True)
            print(f"⛔ {e}")
        except Exception as e:
            clear_output(wait=True)
            print(f"Error: {e}")

lookup_btn.on_click(_on_lookup)
key_in.on_submit(_on_lookup)

display(widgets.VBox([
    widgets.HBox(
        [key_in, lookup_btn],
        layout=widgets.Layout(align_items='center', gap='8px'),
    ),
    detail_out,
]))
"""

AI_ASK = """\
import anyio
from claude_agent_sdk import (
    query as agent_query, ClaudeAgentOptions,
    AssistantMessage, TextBlock, ResultMessage,
)
from bot import SYSTEM_PROMPT, MCP_SERVER

ask_in = widgets.Textarea(
    placeholder="e.g. \\"Which open bugs have no assignee?\\" or \\"Summarise last week's activity\\"",
    layout=widgets.Layout(width='620px', height='64px'),
)
ask_btn = widgets.Button(
    description='Ask',
    button_style='warning',
    layout=widgets.Layout(width='68px'),
)
ask_out = widgets.Output()

def _on_ask(b=None):
    q = ask_in.value.strip()
    if not q:
        return
    ask_btn.disabled = True
    with ask_out:
        clear_output(wait=True)
        print("Thinking…")

    async def _run():
        parts = []
        opts = ClaudeAgentOptions(
            system_prompt=SYSTEM_PROMPT,
            mcp_servers={'mcp-atlassian': MCP_SERVER},
        )
        async for msg in agent_query(prompt=q, options=opts):
            if isinstance(msg, AssistantMessage):
                for blk in msg.content:
                    if isinstance(blk, TextBlock):
                        parts.append(blk.text)
            elif isinstance(msg, ResultMessage):
                parts.append(msg.result)
        return ''.join(parts)

    try:
        answer = anyio.run(_run)
        safe = answer.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        with ask_out:
            clear_output(wait=True)
            display(HTML(
                '<div style="font-family:-apple-system,sans-serif;background:#f4f5f7;'
                'border-radius:8px;padding:14px;font-size:13px;line-height:1.7;'
                'white-space:pre-wrap;word-break:break-word;max-width:720px">'
                + safe + '</div>'
            ))
    except Exception as e:
        with ask_out:
            clear_output(wait=True)
            print(f"Error: {e}")
    finally:
        ask_btn.disabled = False

ask_btn.on_click(_on_ask)

display(widgets.VBox([
    widgets.HTML(
        '<div style="font-family:-apple-system,sans-serif;font-size:12px;color:#6b7280;margin-bottom:6px">'
        'Powered by Claude + Jira MCP &middot; Results are ACP-filtered'
        '</div>'
    ),
    ask_in,
    ask_btn,
    ask_out,
]))
"""

nb = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3.11",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python", "version": "3.11"},
    },
    "cells": [
        cell(
            "# CCOOPEX Self-Serve Library\n\n"
            "Interactive Jira explorer for the CCOOPEX project at block.atlassian.net.\n\n"
            "**Before running:** set `JIRA_USERNAME`, `JIRA_API_TOKEN`, and "
            "`ANTHROPIC_API_KEY` in your environment, then **Run All Cells**.",
            kind="markdown",
        ),
        cell(SETUP),
        cell(
            "## Quick-Access Library\n\n"
            "Click any category to load issues. Use **Custom Search** for ad-hoc JQL queries.",
            kind="markdown",
        ),
        cell(LIBRARY),
        cell("## Issue Detail Lookup\n\nEnter a ticket key to see full details.", kind="markdown"),
        cell(ISSUE_DETAIL),
        cell(
            "## Ask AI\n\n"
            "Natural-language questions powered by Claude + the Jira MCP server. "
            "All results are ACP-filtered.",
            kind="markdown",
        ),
        cell(AI_ASK),
    ],
}

out_path = os.path.join(os.path.dirname(__file__), "CCOOPEX_Library.ipynb")
with open(out_path, "w") as f:
    json.dump(nb, f, indent=1, ensure_ascii=False)

print(f"✓ Created {out_path}")
