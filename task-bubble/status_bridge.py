#!/usr/bin/env python3
"""任务小泡泡本机状态桥：仅监听 127.0.0.1:8792。

GET /status 需要 Authorization: Bearer <token>。
优先返回 /workspace/task-bubble/state.json 里的任务状态；
任务空闲或状态文件过期时，回退读取 8791 的 DSH 会话状态桥（只读）。
"""
from __future__ import annotations

import hmac
import json
import os
import stat
import sys
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task_state  # noqa: E402

TOKEN_FILE = Path(
    os.environ.get("TASK_BUBBLE_TOKEN_FILE")
    or "/android/data/data/com.termux/files/home/一加13T/dsh-float-bridge/.token"
)
HOST = "127.0.0.1"
PORT = int(os.environ.get("TASK_BUBBLE_PORT", "8792"))
DSH_STATUS_URL = os.environ.get("TASK_BUBBLE_DSH_STATUS_URL", "http://127.0.0.1:8791/status")
NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def load_token() -> str:
    info = TOKEN_FILE.stat()
    if not stat.S_ISREG(info.st_mode) or (info.st_mode & 0o077) != 0:
        raise SystemExit(f"令牌文件必须是仅当前用户可读的常规文件(0600)：{TOKEN_FILE}")
    token = TOKEN_FILE.read_text(encoding="utf-8").strip()
    if len(token) < 32 or "\r" in token or "\n" in token:
        raise SystemExit("令牌文件内容无效")
    return token


def fallback_dsh(token: str):
    """读取现有 DSH 状态桥；失败则返回 None。"""
    try:
        request = urllib.request.Request(
            DSH_STATUS_URL,
            headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
        )
        with NO_PROXY_OPENER.open(request, timeout=1.2) as response:
            if response.status != 200:
                return None
            raw = response.read(8193)
        if len(raw) > 8192:
            return None
        status = task_state.normalize(json.loads(raw.decode("utf-8")))
        status["source"] = "dsh"
        return status
    except Exception:
        return None


def current_status(token: str) -> dict:
    status = task_state.read_state()
    if status is not None and not task_state.is_stale(status):
        status["source"] = "task"
        return status
    dsh = fallback_dsh(token)
    if dsh is not None:
        return dsh
    return {
        "state": "idle",
        "label": "任务待命",
        "detail": "",
        "progress": "",
        "updatedAt": int(time.time() * 1000),
        "updated": task_state._format_updated(time.time()),
        "source": "idle",
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "TaskBubbleStatus/1.0"
    protocol_version = "HTTP/1.1"
    token = ""

    def log_message(self, fmt, *args):  # 抑制每 5 秒一次的轮询日志
        return

    def send_json(self, code: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        if code == 405:
            self.send_header("Allow", "GET")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path != "/status":
            self.send_json(404, {"error": "not found"})
            return
        header = self.headers.get("Authorization", "")
        if not header.startswith("Bearer ") or not hmac.compare_digest(header[7:], self.token):
            self.send_json(401, {"error": "unauthorized"})
            return
        self.send_json(200, current_status(self.token))

    def do_HEAD(self):
        path = self.path.split("?", 1)[0]
        if path != "/status":
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        header = self.headers.get("Authorization", "")
        if not header.startswith("Bearer ") or not hmac.compare_digest(header[7:], self.token):
            self.send_response(401)
        else:
            self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        self.send_json(405, {"error": "method not allowed"})

    do_PUT = do_POST
    do_DELETE = do_POST
    do_PATCH = do_POST


def main():
    token = load_token()
    Handler.token = token
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.daemon_threads = True
    print(f"task-bubble status bridge listening on http://{HOST}:{PORT}/status", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
