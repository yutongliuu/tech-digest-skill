#!/usr/bin/env bash
# Launcher for feishu_card_longconn — sources .env then starts the process.
# Called by launchd (com.techdigest.longconn.plist).
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
set -a && source "${SKILL_DIR}/.env" && set +a
exec python3 "${SKILL_DIR}/scripts/feishu_card_longconn.py"
