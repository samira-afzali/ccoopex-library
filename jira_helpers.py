"""
CCOOPEX Jira helpers for the Self-Serve Library notebook.
Handles ACP filtering, issue fetching, and HTML rendering.
"""

import os
from IPython.display import HTML
from jira import JIRA

JIRA_URL = "https://block.atlassian.net"
PROJECT = "CCOOPEX"

_ACP_SET = frozenset({
    "acp", "attorney-client-privilege", "attorney_client_privilege",
    "privileged", "legal-privileged",
})
_ACP_JQL = (
    'labels NOT IN ("ACP","attorney-client-privilege",'
    '"attorney_client_privilege","privileged","legal-privileged")'
)
_FIELDS = "summary,status,assignee,priority,issuetype,labels,updated,created"


def init_jira():
    username = os.environ.get("JIRA_USERNAME", "")
    token = os.environ.get("JIRA_API_TOKEN", "")
    if not username or not token:
        raise RuntimeError(
            "Set JIRA_USERNAME and JIRA_API_TOKEN environment variables.\n"
            "  export JIRA_USERNAME=your@block.xyz\n"
            "  export JIRA_API_TOKEN=your-api-token"
        )
    j = JIRA(server=JIRA_URL, basic_auth=(username, token))
    print(f"✓ Connected to {JIRA_URL}")
    return j


def _safe_jql(raw):
    return f"project = {PROJECT} AND ({raw}) AND {_ACP_JQL}"


def _is_acp(issue):
    labels = list(getattr(issue.fields, "labels", []) or [])
    if any(lbl.lower() in _ACP_SET for lbl in labels):
        return True
    summary = issue.fields.summary or ""
    desc = getattr(issue.fields, "description", "") or ""
    return "attorney-client privilege" in f"{summary} {desc}".lower()


def fetch_df(jira, jql, max_results=50):
    import pandas as pd
    issues = jira.search_issues(
        _safe_jql(jql), maxResults=max_results, fields=_FIELDS
    )
    rows = []
    for issue in issues:
        if _is_acp(issue):
            continue
        f = issue.fields
        rows.append({
            "Key":      issue.key,
            "Summary":  f.summary or "",
            "Status":   f.status.name if f.status else "",
            "Assignee": f.assignee.displayName if f.assignee else "Unassigned",
            "Priority": f.priority.name if f.priority else "",
            "Type":     f.issuetype.name if f.issuetype else "",
            "Updated":  str(f.updated)[:10] if f.updated else "",
            "_url":     f"{JIRA_URL}/browse/{issue.key}",
        })
    return pd.DataFrame(rows) if rows else pd.DataFrame(
        columns=["Key", "Summary", "Status", "Assignee", "Priority", "Type", "Updated", "_url"]
    )


# ── HTML rendering ────────────────────────────────────────────────────────────

_TH = ("padding:8px 12px;text-align:left;border-bottom:2px solid #e1e4e8;"
       "font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:#6b7280;white-space:nowrap")
_TD = "padding:9px 12px;border-bottom:1px solid #e1e4e8;font-size:13px;vertical-align:middle"


def render_df(df, title=""):
    if df.empty:
        return HTML("<p style='color:#6b7280;font-size:13px'>No issues found.</p>")

    rows_html = []
    for _, row in df.iterrows():
        key_link = (
            f'<a href="{row._url}" target="_blank" '
            f'style="color:#0052cc;font-weight:600;white-space:nowrap">{_e(row.Key)}</a>'
        )
        summary = str(row.Summary)
        if len(summary) > 85:
            summary = summary[:85] + "…"
        s_bg, s_fg = _status_color(row.Status)
        status_badge = (
            f'<span style="background:{s_bg};color:{s_fg};padding:2px 8px;'
            f'border-radius:20px;font-size:11px;font-weight:600">{_e(row.Status)}</span>'
        )
        p_bg, p_fg = _priority_color(row.Priority)
        pri_badge = (
            f'<span style="background:{p_bg};color:{p_fg};padding:2px 8px;'
            f'border-radius:20px;font-size:11px;font-weight:600">{_e(row.Priority)}</span>'
            if row.Priority else "—"
        )
        rows_html.append(
            f'<tr>'
            f'<td style="{_TD}">{key_link}</td>'
            f'<td style="{_TD};max-width:400px;overflow:hidden;text-overflow:ellipsis;'
            f'white-space:nowrap" title="{_e(row.Summary)}">{_e(summary)}</td>'
            f'<td style="{_TD}">{status_badge}</td>'
            f'<td style="{_TD}">{_e(row.Assignee)}</td>'
            f'<td style="{_TD}">{pri_badge}</td>'
            f'<td style="{_TD};color:#6b7280;white-space:nowrap">{row.Updated}</td>'
            f'</tr>'
        )

    count = f"<strong>{title}</strong> — " if title else ""
    html = (
        f"<p style='font-size:12px;color:#6b7280;margin-bottom:6px'>{count}{len(df)} issues</p>"
        + '<table style="border-collapse:collapse;width:100%;font-family:-apple-system,sans-serif">'
        + f'<thead><tr>'
        + f'<th style="{_TH}">Key</th><th style="{_TH}">Summary</th>'
        + f'<th style="{_TH}">Status</th><th style="{_TH}">Assignee</th>'
        + f'<th style="{_TH}">Priority</th><th style="{_TH}">Updated</th>'
        + '</tr></thead><tbody>'
        + "".join(rows_html)
        + "</tbody></table>"
    )
    return HTML(html)


def get_issue_html(jira, key):
    issue = jira.issue(key, fields=f"{_FIELDS},description,comment")
    if _is_acp(issue):
        raise PermissionError("This issue is restricted under attorney-client privilege.")

    f = issue.fields
    s_bg, s_fg = _status_color(f.status.name if f.status else "")
    status_badge = (
        f'<span style="background:{s_bg};color:{s_fg};padding:2px 8px;'
        f'border-radius:20px;font-size:12px;font-weight:600">'
        f'{_e(f.status.name if f.status else "")}</span>'
    )
    meta = [
        ("Status",   status_badge),
        ("Priority", _e(f.priority.name if f.priority else "—")),
        ("Assignee", _e(f.assignee.displayName if f.assignee else "Unassigned")),
        ("Type",     _e(f.issuetype.name if f.issuetype else "—")),
        ("Created",  str(getattr(f, "created", ""))[:10]),
        ("Updated",  str(getattr(f, "updated", ""))[:10]),
    ]
    labels = list(getattr(f, "labels", []) or [])
    if labels:
        meta.append(("Labels", " ".join(
            f'<span style="background:#f3f4f6;color:#4b5563;padding:2px 8px;'
            f'border-radius:20px;font-size:11px">{_e(lbl)}</span>'
            for lbl in labels
        )))

    meta_html = "".join(
        f'<div style="font-size:12px"><span style="color:#6b7280;display:block;margin-bottom:2px">'
        f'{label}</span><span style="font-weight:500">{value}</span></div>'
        for label, value in meta
    )

    desc = getattr(f, "description", "") or ""
    if not isinstance(desc, str):
        desc = str(desc)
    desc_html = (
        _e(desc[:1500]) + ("…" if len(desc) > 1500 else "")
        if desc.strip()
        else "<em style='color:#6b7280'>No description.</em>"
    )

    comments_html = ""
    cmt_obj = getattr(f, "comment", None)
    if cmt_obj and hasattr(cmt_obj, "comments") and cmt_obj.comments:
        items = []
        for c in cmt_obj.comments[-3:]:
            body = c.body or ""
            items.append(
                f'<div style="border-left:3px solid #e1e4e8;padding:8px 12px;margin-bottom:8px">'
                f'<div style="font-size:11px;color:#6b7280;margin-bottom:3px">'
                f'{_e(c.author.displayName)} · {str(c.created)[:10]}</div>'
                f'<div style="font-size:13px;line-height:1.6;white-space:pre-wrap;word-break:break-word">'
                f'{_e(body[:500])}{"…" if len(body) > 500 else ""}</div>'
                f'</div>'
            )
        comments_html = (
            '<div style="margin-top:16px">'
            '<div style="font-size:11px;font-weight:700;text-transform:uppercase;'
            'letter-spacing:.06em;color:#6b7280;margin-bottom:8px">Recent Comments</div>'
            + "".join(items)
            + "</div>"
        )

    return HTML(
        '<div style="font-family:-apple-system,sans-serif;border:1px solid #e1e4e8;'
        'border-radius:10px;overflow:hidden;max-width:800px">'
        + '<div style="padding:16px 20px;border-bottom:1px solid #e1e4e8">'
        + f'<div style="font-size:12px;color:#0052cc;font-weight:700;margin-bottom:4px">{_e(issue.key)}</div>'
        + f'<div style="font-size:16px;font-weight:600;margin-bottom:12px">{_e(f.summary or "")}</div>'
        + f'<div style="display:flex;flex-wrap:wrap;gap:20px">{meta_html}</div>'
        + "</div>"
        + '<div style="padding:16px 20px">'
        + '<div style="font-size:11px;font-weight:700;text-transform:uppercase;'
        + 'letter-spacing:.06em;color:#6b7280;margin-bottom:8px">Description</div>'
        + '<div style="background:#f4f5f7;border-radius:7px;padding:12px;font-size:13px;'
        + f'line-height:1.7;white-space:pre-wrap;word-break:break-word;max-height:220px;overflow-y:auto">{desc_html}</div>'
        + comments_html
        + f'<div style="margin-top:14px"><a href="{JIRA_URL}/browse/{issue.key}" target="_blank" '
        + 'style="color:#0052cc;font-size:13px;text-decoration:none;border:1px solid #0052cc;'
        + 'padding:6px 14px;border-radius:7px;display:inline-block">↗ Open in Jira</a></div>'
        + "</div></div>"
    )


# ── util ──────────────────────────────────────────────────────────────────────

def _e(s):
    return (str(s)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;"))


def _status_color(status):
    s = status.lower()
    if "progress" in s or "review" in s:
        return "#dbeafe", "#1d4ed8"
    if "done" in s or "closed" in s or "resolved" in s:
        return "#d1fae5", "#065f46"
    if "blocked" in s:
        return "#fee2e2", "#991b1b"
    return "#f3f4f6", "#4b5563"


def _priority_color(priority):
    p = (priority or "").lower()
    if p in ("critical", "highest"):
        return "#fee2e2", "#991b1b"
    if p == "high":
        return "#fef3c7", "#92400e"
    if p == "medium":
        return "#dbeafe", "#1d4ed8"
    return "#f3f4f6", "#4b5563"
