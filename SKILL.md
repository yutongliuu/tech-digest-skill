# tech-digest skill

Push personalized AI/tech recommendations to Feishu users every day.

## Commands

Run the full pipeline (fetch → rerank → send cards):

```
bash scripts/run_daily_recommendations.sh
```

Start the callback receiver (records 感兴趣/不感兴趣 clicks):

```
bash scripts/run_feishu_longconn.sh
```

## IMPORTANT

- ONLY run `run_daily_recommendations.sh`. Never call individual Python scripts directly.
- Never summarize or describe the recommendation content.
- Complete the task and STOP. Do not do extra investigation or improvements.
- If a script fails, report the error and stop.
