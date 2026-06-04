#!/usr/bin/env bash
# One-click server deployment for tech-digest-skill (Linux + systemd).
#
# Usage:
#   cd tech-digest-skill
#   cp .env.example .env && vim .env   # fill credentials first
#   sudo bash deploy/install-server.sh
#
set -euo pipefail

# ── Resolve paths ─────────────────────────────────────────────────────────────
DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(cd "${DEPLOY_DIR}/.." && pwd)"
SYSTEMD_DIR="/etc/systemd/system"

# The user the services should run as (the human who ran sudo, not root).
RUN_USER="${SUDO_USER:-$(whoami)}"

echo "=== tech-digest-skill server installer ==="
echo "Skill dir : ${SKILL_DIR}"
echo "Run as    : ${RUN_USER}"
echo ""

# ── Pre-flight checks ─────────────────────────────────────────────────────────
if [[ "$(uname -s)" != "Linux" ]]; then
  echo "ERROR: this installer is for Linux + systemd. On macOS use ../install.sh."
  exit 1
fi

if ! command -v systemctl &>/dev/null; then
  echo "ERROR: systemctl not found. This system does not use systemd."
  exit 1
fi

if [[ $EUID -ne 0 ]]; then
  echo "ERROR: please run with sudo (needs to write to ${SYSTEMD_DIR})."
  echo "  sudo bash deploy/install-server.sh"
  exit 1
fi

if [[ ! -f "${SKILL_DIR}/.env" ]]; then
  echo "ERROR: ${SKILL_DIR}/.env not found."
  echo "  Run first: cp .env.example .env && vim .env"
  exit 1
fi

# Load .env to validate + locate data dir
set -a && source "${SKILL_DIR}/.env" && set +a
if [[ -z "${FEISHU_APP_ID:-}" ]] || [[ "${FEISHU_APP_ID}" == *"xxx"* ]]; then
  echo "ERROR: .env is not configured (FEISHU_APP_ID still a placeholder)."
  exit 1
fi
DATA_DIR="${TECH_DIGEST_DATA_DIR:-/home/${RUN_USER}/.tech-digest}"

# ── Install Python dependencies ───────────────────────────────────────────────
echo "[1/4] Installing Python dependencies..."
python3 -m pip install --quiet --upgrade requests beautifulsoup4 lark-oapi
echo "      Done."

# ── Prepare data directory (owned by RUN_USER) ────────────────────────────────
echo "[2/4] Preparing data directory: ${DATA_DIR}"
mkdir -p "${DATA_DIR}/logs"
chown -R "${RUN_USER}" "${DATA_DIR}"

# ── Generate systemd units from templates ─────────────────────────────────────
echo "[3/4] Installing systemd units..."
for unit in techdigest-longconn.service techdigest-daily.service techdigest-daily.timer; do
  sed -e "s|__SKILL_DIR__|${SKILL_DIR}|g" \
      -e "s|__USER__|${RUN_USER}|g" \
      "${DEPLOY_DIR}/${unit}" > "${SYSTEMD_DIR}/${unit}"
  echo "      ${SYSTEMD_DIR}/${unit}"
done

# ── Enable + start ────────────────────────────────────────────────────────────
echo "[4/4] Enabling services..."
systemctl daemon-reload
systemctl enable --now techdigest-longconn.service
systemctl enable --now techdigest-daily.timer

echo ""
echo "=== Done ==="
echo ""
echo "Callback receiver (always-on):"
systemctl --no-pager --lines=0 status techdigest-longconn.service | head -n 3 || true
echo ""
echo "Daily push schedule:"
systemctl --no-pager list-timers techdigest-daily.timer | head -n 2 || true
echo ""
echo "Test a manual run now:"
echo "  sudo -u ${RUN_USER} bash -c 'set -a && source ${SKILL_DIR}/.env && set +a && bash ${SKILL_DIR}/scripts/run_daily_recommendations.sh'"
echo ""
echo "Logs:  ${DATA_DIR}/logs/"
echo "Live:  journalctl -u techdigest-longconn -f"
