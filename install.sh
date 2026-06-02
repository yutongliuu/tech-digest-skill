#!/usr/bin/env bash
# One-click setup for tech-digest-skill.
# Usage: bash install.sh
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="${TECH_DIGEST_DATA_DIR:-${HOME}/.tech-digest}"

echo "=== tech-digest-skill installer ==="
echo "Skill dir : ${SKILL_DIR}"
echo "Data dir  : ${DATA_DIR}"
echo ""

# ── 1. Create data directories ────────────────────────────────────────────────
mkdir -p "${DATA_DIR}/logs"
echo "[1/4] Created data directory: ${DATA_DIR}"

# ── 2. Install Python dependencies ───────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
  echo "ERROR: python3 not found. Please install Python 3.9+."
  exit 1
fi
echo "[2/4] Installing Python dependencies..."
python3 -m pip install --quiet --upgrade \
  requests \
  beautifulsoup4 \
  lark-oapi
echo "      Dependencies installed."

# ── 3. Create .env from example if not present ───────────────────────────────
if [[ ! -f "${SKILL_DIR}/.env" ]]; then
  cp "${SKILL_DIR}/.env.example" "${SKILL_DIR}/.env"
  echo "[3/4] Created ${SKILL_DIR}/.env — fill in your credentials."
else
  echo "[3/4] ${SKILL_DIR}/.env already exists, skipping."
fi

# ── 4. Make scripts executable ───────────────────────────────────────────────
chmod +x "${SKILL_DIR}/scripts/"*.sh
echo "[4/4] Made shell scripts executable."

echo ""
echo "=== Setup complete ==="
echo ""
echo "Next steps:"
echo "  1. Edit .env with your Feishu app credentials and LLM API key."
echo "  2. Start the callback receiver:"
echo "       source .env && bash scripts/run_feishu_longconn.sh"
echo "  3. Test a manual run:"
echo "       source .env && bash scripts/run_daily_recommendations.sh"
echo "  4. Schedule daily runs (09:00 local time):"
echo "       (crontab -l 2>/dev/null; echo \"0 9 * * * cd ${SKILL_DIR} && source .env && bash scripts/run_daily_recommendations.sh >> ${DATA_DIR}/logs/cron.log 2>&1\") | crontab -"
echo ""
echo "See README.md for agent framework integration (Claude Code, nanobot, etc.)."
