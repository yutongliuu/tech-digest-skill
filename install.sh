#!/usr/bin/env bash
# One-click setup for tech-digest-skill.
# Usage:
#   bash install.sh          # first run: creates dirs, installs deps, copies .env
#   bash install.sh          # re-run after filling .env: starts services automatically
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OS="$(uname -s)"

echo "=== tech-digest-skill installer ==="
echo "Skill dir : ${SKILL_DIR}"
echo ""

# ── Step 1: Install Python dependencies ───────────────────────────────────────
if ! command -v python3 &>/dev/null; then
  echo "ERROR: python3 not found. Please install Python 3.9+."
  exit 1
fi
echo "[1/4] Installing Python dependencies..."
python3 -m pip install --quiet --upgrade requests beautifulsoup4 lark-oapi
echo "      Done."

# ── Step 2: Create .env from example if not present ──────────────────────────
if [[ ! -f "${SKILL_DIR}/.env" ]]; then
  cp "${SKILL_DIR}/.env.example" "${SKILL_DIR}/.env"
  echo "[2/4] Created .env from template."
  echo ""
  echo "  ✏️  Please fill in your credentials:"
  echo "      ${SKILL_DIR}/.env"
  echo ""
  echo "  Then re-run: bash install.sh"
  echo ""
  exit 0
else
  echo "[2/4] .env already exists, skipping."
fi

# ── Step 3: Check credentials are filled ─────────────────────────────────────
set -a && source "${SKILL_DIR}/.env" && set +a
DATA_DIR="${TECH_DIGEST_DATA_DIR:-${HOME}/.tech-digest}"

if [[ -z "${FEISHU_APP_ID:-}" ]] || [[ "${FEISHU_APP_ID}" == *"xxx"* ]]; then
  echo ""
  echo "  ✏️  .env is not configured yet. Please fill in:"
  echo "      ${SKILL_DIR}/.env"
  echo ""
  echo "  Then re-run: bash install.sh"
  echo ""
  exit 0
fi

mkdir -p "${DATA_DIR}/logs"
chmod +x "${SKILL_DIR}/scripts/"*.sh
echo "[3/4] Data directory: ${DATA_DIR}"

# ── Step 4: Setup services ────────────────────────────────────────────────────
echo "[4/4] Setting up services..."

if [[ "${OS}" == "Darwin" ]]; then
  # macOS: launchd
  PLIST_DIR="${HOME}/Library/LaunchAgents"
  mkdir -p "${PLIST_DIR}"

  # longconn plist
  cat > "${PLIST_DIR}/com.techdigest.longconn.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.techdigest.longconn</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>${SKILL_DIR}/scripts/launch_longconn.sh</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>${DATA_DIR}/logs/feishu_longconn.out</string>
    <key>StandardErrorPath</key>
    <string>${DATA_DIR}/logs/feishu_longconn.err</string>
</dict>
</plist>
PLIST

  # daily plist
  cat > "${PLIST_DIR}/com.techdigest.daily.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.techdigest.daily</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>${SKILL_DIR}/scripts/launch_daily.sh</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>9</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>StandardOutPath</key>
    <string>${DATA_DIR}/logs/daily.out</string>
    <key>StandardErrorPath</key>
    <string>${DATA_DIR}/logs/daily.err</string>
</dict>
</plist>
PLIST

  # load (unload first if already loaded)
  launchctl unload "${PLIST_DIR}/com.techdigest.longconn.plist" 2>/dev/null || true
  launchctl unload "${PLIST_DIR}/com.techdigest.daily.plist"    2>/dev/null || true
  launchctl load   "${PLIST_DIR}/com.techdigest.longconn.plist"
  launchctl load   "${PLIST_DIR}/com.techdigest.daily.plist"
  echo "      Feishu callback receiver: started (auto-restarts on crash/reboot)"
  echo "      Daily digest: scheduled at 09:00 every day"

elif [[ "${OS}" == "Linux" ]]; then
  # Linux: crontab
  TMPFILE="$(mktemp)"
  crontab -l 2>/dev/null | grep -v "tech-digest-skill" > "${TMPFILE}" || true
  echo "@reboot  cd ${SKILL_DIR} && bash scripts/launch_longconn.sh >> ${DATA_DIR}/logs/feishu_longconn.out 2>&1" >> "${TMPFILE}"
  echo "0 9 * * * cd ${SKILL_DIR} && bash scripts/launch_daily.sh   >> ${DATA_DIR}/logs/daily.out 2>&1"          >> "${TMPFILE}"
  crontab "${TMPFILE}"
  rm "${TMPFILE}"

  # start longconn now
  bash "${SKILL_DIR}/scripts/launch_longconn.sh" &
  echo "      Feishu callback receiver: started"
  echo "      Daily digest: scheduled at 09:00 via crontab"

else
  echo "      Unsupported OS: ${OS}. Please set up scheduling manually."
fi

echo ""
echo "=== Setup complete ==="
echo ""
echo "Test a manual run now:"
echo "  bash ${SKILL_DIR}/scripts/run_daily_recommendations.sh"
echo ""
echo "Logs:"
echo "  ${DATA_DIR}/logs/"
