#!/usr/bin/env python3
"""任务小泡泡的状态文件读写：供状态桥、CLI 与任务脚本共用。"""
from __future__ import annotations

import json
import os
import stat
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
STATE_FILE = Path(os.environ.get("TASK_BUBBLE_STATE_FILE") or (BASE_DIR / "state.json"))
VALID_STATES = ("running", "waiting", "completed", "failed", "idle")
SHANGHAI = timezone(timedelta(hours=8))

# 状态文件更新超过这些秒数后视为过期，避免僵尸“在忙”。
STALE_RUNNING_SECONDS = int(os.environ.get("TASK_BUBBLE_STALE_RUNNING_SECONDS", "21600"))
STALE_FINISHED_SECONDS = int(os.environ.get("TASK_BUBBLE_STALE_FINISHED_SECONDS", "43200"))


def clean_text(value, limit: int) -> str:
    text = "" if value is None else str(value)
    text = "".join(" " if (ord(ch) < 32 or ord(ch) == 127) else ch for ch in text)
    text = " ".join(text.split())
    if len(text) > limit:
        text = text[: max(1, limit - 1)] + "…"
    return text


def _format_updated(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, SHANGHAI).strftime("%m-%d %H:%M")


def normalize(raw, now: float | None = None) -> dict:
    """把任意来源的 {state,label,detail,progress,updatedAt} 规整为 App 字段。"""
    now = time.time() if now is None else now
    if not isinstance(raw, dict):
        raw = {}
    state = raw.get("state", "idle")
    if state not in VALID_STATES:
        state = "idle"
    timestamp = raw.get("updatedAt")
    if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)):
        timestamp = now
    elif timestamp > 10_000_000_000:  # 毫秒时间戳（DSH 桥）
        timestamp = timestamp / 1000.0
    label = clean_text(raw.get("label", ""), 64)
    if not label:
        label = "任务待命" if state == "idle" else "当前任务"
    return {
        "state": state,
        "label": label,
        "detail": clean_text(raw.get("detail", ""), 120),
        "progress": clean_text(raw.get("progress", ""), 16),
        "updatedAt": int(timestamp * 1000),
        "updated": _format_updated(timestamp),
    }


def read_state():
    """读取状态文件并规整；不存在或非法时返回 None。"""
    try:
        raw = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, ValueError, UnicodeDecodeError):
        return None
    if not isinstance(raw, dict):
        return None
    return normalize(raw)


def is_stale(status: dict, now: float | None = None) -> bool:
    now = time.time() if now is None else now
    age = now - status["updatedAt"] / 1000.0
    if status["state"] in ("running", "waiting"):
        return age > STALE_RUNNING_SECONDS
    if status["state"] in ("completed", "failed"):
        return age > STALE_FINISHED_SECONDS
    return False


def write_state(state: str, label: str = "", detail: str = "", progress: str = "") -> dict:
    if state not in VALID_STATES:
        raise ValueError(f"state 必须是 {'/'.join(VALID_STATES)}")
    raw = {
        "state": state,
        "label": clean_text(label, 64),
        "detail": clean_text(detail, 120),
        "progress": clean_text(progress, 16),
        "updatedAt": time.time(),
    }
    status = normalize(raw)
    # 只持久化原始字段，读取时再派生显示字段。
    payload = {
        "state": raw["state"],
        "label": raw["label"],
        "detail": raw["detail"],
        "progress": raw["progress"],
        "updatedAt": raw["updatedAt"],
    }
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_name(f".{STATE_FILE.name}.{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, STATE_FILE)
        try:
            os.chmod(STATE_FILE, 0o600)
        except OSError:
            pass
    finally:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
    return status
