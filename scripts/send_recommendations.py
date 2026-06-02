#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Send recommendation cards to Feishu users from recommendations.jsonl."""

from __future__ import annotations

import argparse
import base64
import json
import os
from datetime import datetime
from typing import Any

import requests

FEISHU_TOKEN_URL = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
FEISHU_MSG_URL = "https://open.feishu.cn/open-apis/im/v1/messages"


def _now_str() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _get_tenant_access_token(app_id: str, app_secret: str) -> str:
    payload = {"app_id": app_id, "app_secret": app_secret}
    res = requests.post(FEISHU_TOKEN_URL, json=payload, timeout=15)
    res.raise_for_status()
    data = res.json()
    token = data.get("tenant_access_token")
    if not token:
        raise RuntimeError(f"Missing tenant_access_token in response: {data}")
    return token


SOURCE_LABELS = {
    "hf": "📚 HuggingFace 论文",
    "gh": "⭐ GitHub Trending",
    "anthropic": "🤖 Anthropic 动态",
}


def _build_card(title: str, push_id: str, items: list[dict[str, Any]]) -> dict[str, Any]:
    elements: list[dict[str, Any]] = []

    # Group items by source, preserving order
    from collections import OrderedDict
    groups: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()
    for item in items:
        src = item.get("source") or "other"
        groups.setdefault(src, []).append(item)

    for src, src_items in groups.items():
        # Section header
        label = SOURCE_LABELS.get(src, src.upper())
        elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"**{label}**"}})
        elements.append({"tag": "hr"})

        for item in src_items:
            name = item.get("title") or item.get("id") or "未命名"
            desc = item.get("summary") or item.get("description") or ""
            url = item.get("url") or ""
            text = f"**[{name}]({url})**" if url else f"**{name}**"
            if desc:
                text += f"\n{desc}"
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": text}})

            value_base = {
                "push_id": push_id,
                "item_id": item.get("id"),
                "source": src,
                "url": url,
                "title": name,
            }
            actions: list[dict[str, Any]] = []
            if url:
                actions.append(
                    {
                        "tag": "button",
                        "type": "primary",
                        "text": {"tag": "plain_text", "content": "查看"},
                        "url": url,
                        "value": {**value_base, "action": "read"},
                    }
                )
            actions.append(
                {
                    "tag": "button",
                    "type": "default",
                    "text": {"tag": "plain_text", "content": "感兴趣"},
                    "value": {**value_base, "action": "like"},
                }
            )
            actions.append(
                {
                    "tag": "button",
                    "type": "default",
                    "text": {"tag": "plain_text", "content": "不感兴趣"},
                    "value": {**value_base, "action": "dislike"},
                }
            )
            elements.append({"tag": "action", "actions": actions})

    elements.append(
        {
            "tag": "note",
            "elements": [{"tag": "plain_text", "content": "点击按钮会记录反馈，用于改进订阅推荐。"}],
        }
    )

    return {
        "config": {"wide_screen_mode": True},
        "header": {"title": {"tag": "plain_text", "content": title}, "template": "blue"},
        "elements": elements,
    }


def _call_llm(prompt: str, endpoint: str, api_key: str | None, model: str | None) -> str:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    payload = {
        "model": model or "default",
        "messages": [
            {
                "role": "system",
                "content": "You are a concise Chinese tech writer. Reply with JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }
    res = requests.post(endpoint, headers=headers, json=payload, timeout=30)
    res.raise_for_status()
    data = res.json()
    if isinstance(data, dict) and "choices" in data and data["choices"]:
        return data["choices"][0]["message"]["content"]
    return json.dumps(data, ensure_ascii=False)


def _parse_github_repo(item: dict[str, Any]) -> str | None:
    repo = item.get("id") or item.get("title") or ""
    repo = str(repo)
    if "/" in repo:
        return repo.strip()
    url = str(item.get("url") or "")
    if "github.com/" in url:
        return url.split("github.com/")[-1].strip("/")
    return None


def _extract_readme_text(content_b64: str) -> str:
    try:
        raw = base64.b64decode(content_b64).decode("utf-8", errors="ignore")
    except Exception:
        return ""
    lines = [l.strip() for l in raw.splitlines()]
    # Skip empty and markdown-only lines
    cleaned = []
    for line in lines:
        if not line or line.startswith("#") or line.startswith("![") or line.startswith("[!"):
            continue
        cleaned.append(line)
        if len(cleaned) >= 3:
            break
    return " ".join(cleaned).strip()


def _fetch_github_desc_readme(repo: str) -> str:
    if not repo:
        return ""
    headers = {"Accept": "application/vnd.github+json"}
    desc = ""
    try:
        res = requests.get(f"https://api.github.com/repos/{repo}", headers=headers, timeout=15)
        if res.status_code == 200:
            data = res.json() or {}
            desc = data.get("description") or ""
    except Exception:
        desc = ""
    readme_text = ""
    try:
        res = requests.get(f"https://api.github.com/repos/{repo}/readme", headers=headers, timeout=15)
        if res.status_code == 200:
            data = res.json() or {}
            readme_text = _extract_readme_text(data.get("content") or "")
    except Exception:
        readme_text = ""
    if desc and readme_text:
        return f"{desc}\n{readme_text}"
    return desc or readme_text


def _summarize_item(
    item: dict[str, Any],
    endpoint: str,
    api_key: str | None,
    model: str | None,
) -> str:
    _EMPTY_PLACEHOLDERS = {"无描述", "无法生成摘要", "no description", ""}
    source = item.get("source") or ""
    summary = item.get("summary") or item.get("description") or ""
    if summary.strip().lower() in _EMPTY_PLACEHOLDERS:
        summary = ""
    if source == "gh" and not summary:
        repo = _parse_github_repo(item)
        summary = _fetch_github_desc_readme(repo or "")
    if not summary:
        return "暂无简介"
    payload = {
        "title": item.get("title") or "",
        "source": source,
        "summary": summary,
    }
    prompt = {
        "task": "Compress to 1-2 short Chinese sentences. Do not invent facts. "
        "Return JSON: {\"summary\":\"...\"}. Summary must be non-empty.",
        "item": payload,
    }
    raw = _call_llm(json.dumps(prompt, ensure_ascii=False), endpoint, api_key, model)
    try:
        parsed = json.loads(raw)
        summary = parsed.get("summary") if isinstance(parsed, dict) else ""
        return str(summary or "无法生成摘要")
    except Exception:
        return payload.get("summary") or "无法生成摘要"


def _send_card(
    card: dict[str, Any],
    receive_id: str,
    receive_id_type: str,
    token: str,
) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "receive_id": receive_id,
        "msg_type": "interactive",
        "content": json.dumps(card, ensure_ascii=False),
    }
    res = requests.post(
        FEISHU_MSG_URL,
        params={"receive_id_type": receive_id_type},
        headers=headers,
        json=payload,
        timeout=15,
    )
    if res.status_code >= 400:
        raise RuntimeError(f"send_failed status={res.status_code} body={res.text}")
    return res.json()


def _read_jsonl(path: str) -> list[dict[str, Any]]:
    if not os.path.exists(path):
        return []
    items: list[dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                items.append(json.loads(line))
            except Exception:
                continue
    return items


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--in", dest="input_path", required=True)
    parser.add_argument("--title", default="技术订阅推荐")
    parser.add_argument("--receive-id-type", default="open_id")
    parser.add_argument("--min-open-id-len", type=int, default=12)
    parser.add_argument("--llm-summary", action="store_true")
    parser.add_argument("--llm-endpoint", default=os.environ.get("GENREC_ENDPOINT", ""))
    parser.add_argument("--llm-api-key", default=os.environ.get("GENREC_API_KEY"))
    parser.add_argument("--llm-model", default=os.environ.get("GENREC_MODEL"))
    parser.add_argument("--app-id", default=os.environ.get("FEISHU_APP_ID"))
    parser.add_argument("--app-secret", default=os.environ.get("FEISHU_APP_SECRET"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    app_id = args.app_id
    app_secret = args.app_secret
    if not app_id or not app_secret:
        raise RuntimeError(
            "Missing Feishu credentials. Set FEISHU_APP_ID and FEISHU_APP_SECRET "
            "environment variables (see .env.example)."
        )

    records = _read_jsonl(args.input_path)
    if not records:
        print(json.dumps({"sent": 0, "reason": "no_records"}, ensure_ascii=False))
        return

    token = _get_tenant_access_token(app_id, app_secret)
    if args.llm_summary and not args.llm_endpoint:
        raise RuntimeError("GENREC_ENDPOINT is required for LLM summaries.")

    sent = 0
    skipped = 0
    failed = 0
    summary_cache: dict[str, str] = {}
    for rec in records:
        user_id = rec.get("user_id")
        items = rec.get("items") or []
        if not user_id or not items:
            skipped += 1
            continue
        if args.receive_id_type == "open_id":
            if not str(user_id).startswith("ou_") or len(str(user_id)) < args.min_open_id_len:
                skipped += 1
                continue
        push_id = f"rec-{_now_str()}"
        if args.llm_summary:
            enriched = []
            for item in items:
                key = json.dumps(
                    {
                        "id": item.get("id"),
                        "title": item.get("title"),
                        "summary": item.get("summary") or item.get("description"),
                        "source": item.get("source"),
                    },
                    ensure_ascii=False,
                )
                if key in summary_cache:
                    summary = summary_cache[key]
                else:
                    summary = _summarize_item(item, args.llm_endpoint, args.llm_api_key, args.llm_model)
                    summary_cache[key] = summary
                enriched.append({**item, "summary": summary})
            items = enriched
        card = _build_card(args.title, push_id, items)
        if args.dry_run:
            print(json.dumps({"user_id": user_id, "card": card}, ensure_ascii=False))
            sent += 1
            continue
        try:
            _send_card(card, user_id, args.receive_id_type, token)
            sent += 1
        except Exception as e:
            failed += 1
            print(json.dumps({"user_id": user_id, "error": str(e)}, ensure_ascii=False))

    print(json.dumps({"sent": sent, "failed": failed}, ensure_ascii=False))


if __name__ == "__main__":
    main()
