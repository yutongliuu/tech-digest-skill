# tech-digest-skill — Claude Code Instructions

This is the **tech-digest** agent skill. It fetches AI/tech updates from HuggingFace,
GitHub Trending, and Anthropic, then sends personalized recommendation cards to Feishu users.

## How to run the daily digest

Run this single command — do NOT call individual Python scripts directly:

```bash
source .env && bash scripts/run_daily_recommendations.sh
```

That's it. The script handles fetching, reranking, and sending cards in one shot.

## How to start/check the callback receiver

The callback receiver records user interactions (感兴趣 / 不感兴趣 clicks) which
improve future recommendations. Keep it running in the background:

```bash
source .env && bash scripts/run_feishu_longconn.sh
```

To check if it's running:
```bash
cat ~/.tech-digest/logs/feishu_longconn.pid | xargs kill -0 && echo "running" || echo "stopped"
```

## Important rules

- **Do NOT** call `tech_digest.py`, `genrec_pipeline.py`, or `send_recommendations.py` directly.
- **Do NOT** summarize or rewrite recommendation content.
- **Do NOT** read or modify files in the data directory unless the user asks.
- If a script fails, report the error output and stop. Do not attempt to debug or fix it.
- Complete the task and STOP.

## Scheduling (cron)

To add a daily 09:00 cron job:
```bash
(crontab -l 2>/dev/null; echo "0 9 * * * cd $(pwd) && source .env && bash scripts/run_daily_recommendations.sh >> ~/.tech-digest/logs/cron.log 2>&1") | crontab -
```

## Environment variables

All configuration is via `.env` (see `.env.example`). Required:
- `FEISHU_APP_ID` / `FEISHU_APP_SECRET` — Feishu custom app credentials
- `GENREC_ENDPOINT` / `GENREC_API_KEY` / `GENREC_MODEL` — LLM for reranking

Optional:
- `TECH_DIGEST_DATA_DIR` — where state/logs are stored (default: `~/.tech-digest`)
- `TECH_DIGEST_PROXY` — HTTP proxy for network requests
