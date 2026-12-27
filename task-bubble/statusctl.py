#!/usr/bin/env python3
"""更新/查看任务小泡泡显示的状态。

用法：
  python3 statusctl.py set <running|waiting|completed|failed> <标题> [详情] [进度]
  python3 statusctl.py idle
  python3 statusctl.py get
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_state  # noqa: E402


def printf_states():
    print("可用状态: running / waiting / completed / failed / idle")


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help", "help"):
        print(__doc__.strip())
        return 0 if len(argv) >= 2 else 2
    command = argv[1]
    if command == "set":
        if len(argv) < 4:
            print("用法: statusctl.py set <running|waiting|completed|failed> <标题> [详情] [进度]")
            return 2
        state = argv[2]
        if state not in task_state.VALID_STATES:
            printf_states()
            return 2
        label = argv[3]
        detail = argv[4] if len(argv) > 4 else ""
        progress = argv[5] if len(argv) > 5 else ""
        status = task_state.write_state(state, label, detail, progress)
        print(json.dumps(status, ensure_ascii=False))
        return 0
    if command == "idle":
        label = argv[2] if len(argv) > 2 else "任务待命"
        status = task_state.write_state("idle", label, "", "")
        print(json.dumps(status, ensure_ascii=False))
        return 0
    if command == "get":
        try:
            raw = json.loads(task_state.STATE_FILE.read_text(encoding="utf-8"))
        except FileNotFoundError:
            print("没有任务状态文件:", task_state.STATE_FILE)
            return 1
        except (OSError, ValueError) as exc:
            print("任务状态文件不可读:", exc)
            return 1
        print(json.dumps(raw, ensure_ascii=False))
        return 0
    print("未知命令:", command)
    print(__doc__.strip())
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
