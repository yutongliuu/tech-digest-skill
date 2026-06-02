#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Feishu long-connection (WS) callback receiver for card actions."""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from typing import Any

import lark_oapi as lark
from lark_oapi.event.callback.model.p2_card_action_trigger import (
    P2CardActionTrigger,
    P2CardActionTriggerResponse,
)

_DATA_DIR = os.environ.get("TECH_DIGEST_DATA_DIR", os.path.expanduser("~/.tech-digest"))
DEFAULT_LOG = os.path.join(_DATA_DIR, "logs", "feishu_card_actions.jsonl")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _append_log(path: str, record: dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def _safe_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    return {}


class CardActionLogger:
    def __init__(self, log_path: str) -> None:
        self.log_path = log_path

    def handle(self, data: P2CardActionTrigger) -> P2CardActionTriggerResponse:
        raw_json = lark.JSON.marshal(data)
        try:
            payload = json.loads(raw_json)
        except Exception:
            payload = {"raw": raw_json}

        event = _safe_dict(payload.get("event"))
        action = _safe_dict(event.get("action"))
        operator = _safe_dict(event.get("operator"))

        record = {
            "received_at": _now_iso(),
            "event_type": "card.action.trigger",
            "open_id": operator.get("open_id") or event.get("open_id"),
            "user_id": operator.get("user_id") or event.get("user_id"),
            "open_message_id": event.get("open_message_id"),
            "action_tag": action.get("tag"),
            "action_value": action.get("value"),
            "payload": payload,
        }
        _append_log(self.log_path, record)

        resp = {"toast": {"type": "success", "content": "已记录反馈"}}
        return P2CardActionTriggerResponse(resp)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--app-id", default=os.environ.get("FEISHU_APP_ID"))
    parser.add_argument("--app-secret", default=os.environ.get("FEISHU_APP_SECRET"))
    parser.add_argument("--encrypt-key", default=os.environ.get("FEISHU_ENCRYPT_KEY", ""))
    parser.add_argument("--verification-token", default=os.environ.get("FEISHU_VERIFICATION_TOKEN", ""))
    parser.add_argument("--log", default=os.environ.get("FEISHU_CALLBACK_LOG", DEFAULT_LOG))
    args = parser.parse_args()

    app_id = args.app_id
    app_secret = args.app_secret

    if not app_id or not app_secret:
        raise RuntimeError(
            "Missing Feishu credentials. Set FEISHU_APP_ID and FEISHU_APP_SECRET "
            "environment variables (see .env.example)."
        )

    logger = CardActionLogger(args.log)

    event_handler = (
        lark.EventDispatcherHandler.builder(args.encrypt_key, args.verification_token)
        .register_p2_card_action_trigger(logger.handle)
        .build()
    )

    cli = lark.ws.Client(
        app_id,
        app_secret,
        event_handler=event_handler,
        log_level=lark.LogLevel.INFO,
    )
    cli.start()


if __name__ == "__main__":
    main()
