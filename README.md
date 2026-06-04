# tech-digest-skill

每天自动抓取 HuggingFace 论文、GitHub Trending、Anthropic 动态，用 LLM 根据你的历史点击行为做个性化重排，发送交互式卡片到飞书。

```
┌─────────────────────────────────────────────┐
│  📚 HuggingFace 论文                         │
│  ────────────────────────────────────────── │
│  FlashAttention-3: Fast and Accurate ...    │
│  超长序列注意力机制的新一代实现，速度提升 2x  │
│  [查看]  [感兴趣]  [不感兴趣]               │
│                                             │
│  ⭐ GitHub Trending                         │
│  ────────────────────────────────────────── │
│  open-mmlab/mmdetection                    │
│  OpenMMLab 目标检测工具箱，支持 50+ 算法    │
│  [查看]  [感兴趣]  [不感兴趣]               │
└─────────────────────────────────────────────┘
```

点击「感兴趣」或「不感兴趣」，下一次推送会根据你的反馈调整内容。

---

## 目录

- [前提条件](#前提条件)
- [安装](#安装)
- [接入你的 Agent](#接入你的-agent)
- [工作原理](#工作原理)
- [常见问题](#常见问题)

---

## 前提条件

### 1. 飞书自建应用

在[飞书开发者后台](https://open.feishu.cn/)创建一个自建应用，完成以下四步配置：

**① 开启权限**

进入「权限管理」，搜索并开启：
- `im:message:send_as_bot`（发送消息）

**② 开启长连接**

进入「事件订阅」→「请求网址配置」→ 选择「使用长连接接收事件」。

**③ 订阅卡片回调事件**

进入「添加事件」→ 搜索并订阅：
- `card.action.trigger`（卡片按钮回调）

**④ 发布应用**

点击「创建版本」并提交发布。发布后，进入「凭证与基础信息」记录 `App ID` 和 `App Secret`。

---

### 2. LLM API Key

需要一个兼容 OpenAI 接口的 LLM 服务，用于推荐重排和生成中文摘要。

| 服务 | 特点 | 地址 |
|---|---|---|
| DeepSeek | 便宜，推荐 | [platform.deepseek.com](https://platform.deepseek.com) |
| OpenAI | 效果好 | [platform.openai.com](https://platform.openai.com) |
| 本地 Ollama | 免费，需本机跑模型 | [ollama.com](https://ollama.com) |

---

### 3. Python 3.9+

```bash
python3 --version
```

---

## 安装

### 第一步：克隆并初始化

```bash
git clone https://github.com/YOUR_USERNAME/tech-digest-skill
cd tech-digest-skill
bash install.sh
```

首次运行会生成 `.env` 配置文件，然后自动退出并提示你填写凭证。

### 第二步：填写凭证

打开 `.env`，填入飞书和 LLM 的配置：

```bash
# 飞书应用凭证（必填）
FEISHU_APP_ID=cli_xxxxxxxxxxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# 事件加密（未开启加密则留空）
FEISHU_ENCRYPT_KEY=
FEISHU_VERIFICATION_TOKEN=

# LLM 配置（必填）
GENREC_ENDPOINT=https://api.deepseek.com/v1/chat/completions
GENREC_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
GENREC_MODEL=deepseek-chat

# 数据目录（可选，默认 ~/.tech-digest）
# TECH_DIGEST_DATA_DIR=/path/to/your/data/dir
```

> `.env` 已被 `.gitignore` 排除，不会上传到 GitHub。

### 第三步：完成安装

```bash
bash install.sh
```

脚本会自动完成：
- 安装 Python 依赖
- 启动飞书回调接收器（后台常驻，崩溃后自动重启）
- 设置每天 09:00 自动推送

完成后手动触发一次，确认收到卡片：

```bash
bash scripts/run_daily_recommendations.sh
```

---

## 接入你的 Agent

skill 的核心是 shell 脚本，任何能执行 shell 命令的 Agent 都可以驱动它。

---

### Claude Code（用户级 Skill）

本项目是一个标准的 [Claude Code Skill](https://docs.claude.com/en/docs/claude-code/skills)。安装到用户级 skills 目录后，**所有** Claude Code 会话都能自动发现它——你在任意目录打开 Claude Code，说一句"发技术推荐"就会触发，无需进入项目目录、无需记命令。

**原理**：`SKILL.md` 顶部的 frontmatter（`name` + `description`）告诉 Claude Code 这个 skill 是做什么的、什么时候该用。Claude Code 启动时扫描 `~/.claude/skills/` 下所有 skill 的 description，匹配到你的请求时自动调用。

**步骤一：把整个项目放到用户级 skills 目录**

```bash
mkdir -p ~/.claude/skills
cp -r tech-digest-skill ~/.claude/skills/tech-digest
```

> 目录名必须和 `SKILL.md` 里的 `name: tech-digest` 一致。

**步骤二：在新目录里完成配置**

```bash
cd ~/.claude/skills/tech-digest
bash install.sh          # 第一次：生成 .env
vim .env                 # 填入飞书和 LLM 凭证
bash install.sh          # 第二次：装依赖、起服务、设定时任务
```

**步骤三：用自然语言触发**

在**任意目录**打开 Claude Code：

```bash
claude
```

然后直接说：

> 发技术推荐

Claude Code 会自动匹配到 tech-digest skill，执行完整流程：抓取数据 → LLM 重排 → 发送飞书卡片。

**验证 skill 已被识别**：在 Claude Code 里输入 `/` 或询问"有哪些可用 skill"，应能看到 `tech-digest`。

---

### nanobot

nanobot 通过读取 skill 目录中的 `SKILL.md` 来了解如何调用这个 skill。

**步骤一：将 skill 复制到 nanobot workspace**

```bash
cp -r tech-digest-skill ~/.nanobot/workspace/skills/tech_digest
```

**步骤二：在 nanobot 中手动触发（测试用）**

向 nanobot 发送消息：

> 使用 tech_digest skill，跑一次推荐

nanobot 会读取 `SKILL.md` 中的指令，执行推送流程。

**步骤三：设置每日自动推送**

在 nanobot 的 cron 配置中添加任务（每天 09:00）：

```json
{
  "message": "使用 tech_digest skill。Run: bash skills/tech_digest/scripts/run_daily_recommendations.sh",
  "schedule": "0 9 * * *"
}
```

> 注意：如果你用 `install.sh` 安装，launchd/crontab 已经自动配置好了定时任务，这一步可以跳过。

---

### 其他 Agent

任何能执行 shell 命令的 Agent，只需知道两条命令：

| 操作 | 命令 |
|---|---|
| 触发一次推送 | `cd /path/to/tech-digest-skill && bash scripts/run_daily_recommendations.sh` |
| 检查回调接收器状态 | `tail ~/.tech-digest/logs/feishu_longconn.out` |

在你的 Agent 指令文件中加入这两条命令和触发时机说明即可。

---

## 工作原理

```
每日 09:00 自动触发
        │
        ▼
genrec_pipeline.py
        ├── 抓取：HuggingFace API / GitHub Trending / Anthropic 博客
        ├── 读取历史点击记录（feishu_card_actions.jsonl）
        ├── 规则召回：按话题关键词 × 点击权重打分
        └── LLM 重排：为每个用户选出最相关的 top-K 内容
        │
        ▼
send_recommendations.py
        ├── LLM 生成摘要：把英文描述压缩成 1-2 句中文
        ├── 构建飞书交互卡片（HF 论文 / GitHub / Anthropic 分组）
        └── 通过飞书 REST API 发送
        │
        ▼
用户在飞书收到卡片，点击「感兴趣」或「不感兴趣」
        │
        ▼
feishu_card_longconn.py（后台常驻）
        └── 将点击记录追加到 feishu_card_actions.jsonl
                  │
                  └── 下次推送时作为个性化依据
```

**冷启动说明**：首次使用没有历史记录，推荐内容接近随机。点击约 10 次「感兴趣/不感兴趣」后，个性化效果会明显提升。

---

## 常见问题

**Q：收不到推荐卡片**

1. 确认飞书应用已发布（未发布只有管理员能收到）
2. 确认 `FEISHU_APP_ID` / `FEISHU_APP_SECRET` 填写正确
3. 查看错误日志：`cat ~/.tech-digest/logs/daily.err`

**Q：点击「感兴趣」按钮没有反馈**

回调接收器可能没有运行：
```bash
# macOS
launchctl list | grep techdigest.longconn

# 查看连接日志
tail ~/.tech-digest/logs/feishu_longconn.out
```

**Q：想换 LLM**

修改 `.env` 中的三个参数，重新运行 `bash install.sh` 即可：
```bash
GENREC_ENDPOINT=https://api.openai.com/v1/chat/completions
GENREC_API_KEY=sk-xxxx
GENREC_MODEL=gpt-4o-mini
```

**Q：想修改推送时间**

macOS 修改 plist 中的 `Hour` 和 `Minute`，然后重新运行 `bash install.sh`。
Linux 修改 crontab：`crontab -e`。

**Q：数据存在哪里**

默认在 `~/.tech-digest/`：
```
~/.tech-digest/
├── state.json                    # 上次抓取的内容，用于去重
└── logs/
    ├── feishu_card_actions.jsonl # 用户点击记录（个性化数据）
    ├── feishu_longconn.out       # 回调接收器日志
    └── daily.out                 # 每日推送日志
```

---

## License

MIT
