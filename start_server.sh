#!/bin/bash
# CCOOPEX Self-Serve Library — Web Server Launcher
# 1. Fill in your credentials in .env (same directory as this script)
# 2. Run: bash ~/ccoopex-jira-bot/start_server.sh

DIR="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="$DIR/.env"

if [ ! -f "$ENV_FILE" ]; then
  echo "ERROR: .env file not found at $ENV_FILE"
  echo "Create it with ANTHROPIC_API_KEY, JIRA_USERNAME, and JIRA_API_TOKEN."
  exit 1
fi

# Load credentials from .env
set -a
source "$ENV_FILE"
set +a

# Validate required variables
missing=()
[ -z "$ANTHROPIC_API_KEY" ] && missing+=("ANTHROPIC_API_KEY")
[ -z "$JIRA_USERNAME" ] && missing+=("JIRA_USERNAME")
[ -z "$JIRA_API_TOKEN" ] && missing+=("JIRA_API_TOKEN")

if [ ${#missing[@]} -gt 0 ]; then
  echo "ERROR: Missing required credentials in .env:"
  printf '  - %s\n' "${missing[@]}"
  echo ""
  echo "Edit $ENV_FILE and fill in the values."
  exit 1
fi

PORT="${PORT:-8765}"

echo "Starting CCOOPEX Self-Serve Library at http://localhost:$PORT"
cd "$DIR" && python3.11 -m uvicorn server:app --port "$PORT" --reload
