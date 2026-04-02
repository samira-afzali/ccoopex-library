#!/bin/bash
# CCOOPEX Jira Bot Launcher
# Edit the values below, then double-click or run: bash ~/ccoopex-jira-bot/run.sh

export ANTHROPIC_API_KEY="PASTE_YOUR_ANTHROPIC_KEY_HERE"
export JIRA_USERNAME="PASTE_YOUR_EMAIL_HERE"
export JIRA_API_TOKEN="PASTE_YOUR_NEW_JIRA_TOKEN_HERE"

python3.11 "$(dirname "$0")/bot.py" "$@"
