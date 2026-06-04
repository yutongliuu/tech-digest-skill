---
name: tech-digest
description: 发送每日 AI/技术个性化推荐到飞书。当用户要求"发技术推荐""跑一次推荐""推送今日技术动态""tech digest"或类似请求时使用。抓取 HuggingFace 论文、GitHub Trending、Anthropic 动态，用 LLM 根据用户历史点击做个性化重排后推送飞书卡片。
---

# tech-digest skill

每天向飞书用户推送个性化 AI/技术推荐。

## 触发推送

运行完整流程（抓取 → 重排 → 发卡片）。这一条命令会自动加载 `.env` 配置：

```bash
cd ~/.claude/skills/tech-digest && set -a && source .env && set +a && bash scripts/run_daily_recommendations.sh
```

> 如果 skill 不是装在 `~/.claude/skills/tech-digest`，把上面的路径换成实际安装目录。

## 检查回调接收器状态

回调接收器负责记录用户点击「感兴趣/不感兴趣」，应常驻后台运行：

```bash
tail -n 20 ~/.tech-digest/logs/feishu_longconn.out
```

看到 `connected to wss://...` 即为正常。

## 规则

- 只运行 `run_daily_recommendations.sh`，不要单独调用 `tech_digest.py`、`genrec_pipeline.py`、`send_recommendations.py`。
- 不要总结或复述推荐卡片的内容。
- 任务完成后立即停止，不要做额外的调查、研究或改进。
- 脚本若报错，原样报告错误并停止，不要尝试调试或修改代码。
