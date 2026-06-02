# tech-digest-skill

> Personalized AI/tech digest delivered to Feishu — powered by your own LLM.

Every day it fetches the latest from **HuggingFace Daily Papers**, **GitHub Trending**, and **Anthropic News**, then uses an LLM to rerank items based on your past interactions (👍 感兴趣 / 👎 不感兴趣), and sends a clean interactive card to each Feishu user.

```
┌─────────────────────────────────────────────┐
│  📚 HuggingFace 论文                         │
│  ──────────────────────────────────────────  │
│  FlashAttention-3: Fast and Accurate ...    │
│  超长序列注意力机制的新一代实现，速度提升 2x   │
│  [查看]  [感兴趣]  [不感兴趣]                │
│                                              │
│  ⭐ GitHub Trending                          │
│  ──────────────────────────────────────────  │
│  open-mmlab/mmdetection                     │
│  OpenMMLab 目标检测工具箱，支持 50+ 算法      │
│  [查看]  [感兴趣]  [不感兴趣]                │
└─────────────────────────────────────────────┘
```

## Features

- **Personalized reranking** — LLM reranks candidates based on your click history
- **Three sources** — HuggingFace papers · GitHub Trending · Anthropic blog
- **Interactive cards** — Click feedback is logged and fed into the next recommendation cycle
- **Framework agnostic** — Works standalone (cron), with Claude Code, nanobot, or any agent that can run shell commands

## Requirements

- Python 3.9+
- A [Feishu custom app](https://open.feishu.cn/) with:
  - "Send messages" permission
  - WebSocket long-connection enabled
  - Card callback URL configured
- An OpenAI-compatible LLM API (DeepSeek, OpenAI, Ollama, etc.)

## Quick Start

```bash
git clone https://github.com/YOUR_USERNAME/tech-digest-skill
cd tech-digest-skill
bash install.sh
```

Then edit `.env` with your credentials:

```bash
FEISHU_APP_ID=cli_xxxx
FEISHU_APP_SECRET=xxxx
GENREC_ENDPOINT=https://api.deepseek.com/v1/chat/completions
GENREC_API_KEY=sk-xxxx
GENREC_MODEL=deepseek-chat
```

Start the callback receiver (keeps running in background):

```bash
source .env && bash scripts/run_feishu_longconn.sh
```

Send your first digest manually:

```bash
source .env && bash scripts/run_daily_recommendations.sh
```

Schedule daily delivery at 09:00:

```bash
(crontab -l 2>/dev/null; echo "0 9 * * * cd $(pwd) && source .env && bash scripts/run_daily_recommendations.sh >> ~/.tech-digest/logs/cron.log 2>&1") | crontab -
```

## Agent Framework Integration

### Claude Code

Copy `CLAUDE.md` to your project root (or the directory where you run Claude Code).
Claude will know how to trigger the daily digest and check the callback receiver.

### nanobot

Copy the entire skill folder into your nanobot workspace:

```bash
cp -r tech-digest-skill ~/.nanobot/workspace/skills/tech_digest
```

Then register the cron job in nanobot to run `run_daily_recommendations.sh` daily.

### Any other agent

The skill is just shell scripts + Python. Any agent that can:
1. `source .env`
2. `bash scripts/run_daily_recommendations.sh`

...can use this skill.

## How It Works

```
Daily cron
    │
    ▼
genrec_pipeline.py
    ├── Fetch: HuggingFace API, GitHub Trending (scrape), Anthropic news
    ├── Load interaction history from feishu_card_actions.jsonl
    ├── Rule recall: score candidates by topic keywords × interaction weight
    └── LLM rerank: top-K items per source, personalized per user
    │
    ▼
send_recommendations.py
    ├── LLM summarize: compress descriptions to 1-2 Chinese sentences
    ├── Build Feishu interactive card (grouped by source)
    └── Send via Feishu REST API
    │
    ▼
User receives card in Feishu
    │
    ▼  (user clicks 感兴趣 / 不感兴趣)
feishu_card_longconn.py  ← long-running WebSocket process
    └── Append click record to feishu_card_actions.jsonl
             │
             └── (used by next cycle's genrec_pipeline.py)
```

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `FEISHU_APP_ID` | ✅ | Feishu app ID |
| `FEISHU_APP_SECRET` | ✅ | Feishu app secret |
| `GENREC_ENDPOINT` | ✅ | LLM API endpoint (OpenAI-compatible) |
| `GENREC_API_KEY` | ✅ | LLM API key |
| `GENREC_MODEL` | ✅ | Model name (e.g. `deepseek-chat`) |
| `FEISHU_ENCRYPT_KEY` | optional | For encrypted Feishu events |
| `FEISHU_VERIFICATION_TOKEN` | optional | For Feishu event verification |
| `TECH_DIGEST_DATA_DIR` | optional | Data/log dir (default: `~/.tech-digest`) |
| `TECH_DIGEST_PROXY` | optional | HTTP proxy for network requests |

## Cold Start

The first few recommendations are essentially random (no history yet).
After ~10 interactions the personalization noticeably kicks in.

## macOS Auto-Start (launchd)

To keep the callback receiver alive across reboots, create a launchd plist.
See the example in `docs/launchd/` (coming soon) or use the cron approach above.

## License

MIT
