#!/bin/sh
# 容器内管理「Dot 权限自动确认」watcher：status / on / off / toggle / once
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export PATH DISPLAY=:99 LANG=C.utf8 LC_ALL=C.utf8
PY=/usr/bin/python3
WATCH=/root/dot-approve-watch.py
PIDFILE=/run/dot-approve.pid
LOG=/var/log/dot-approve.log

is_running() {
  [ -f "$PIDFILE" ] || return 1
  pid=$(cat "$PIDFILE" 2>/dev/null)
  case "$pid" in ''|*[!0-9]*) return 1 ;; esac
  kill -0 "$pid" 2>/dev/null || return 1
  cmd=$(tr '\0' ' ' 2>/dev/null < "/proc/$pid/cmdline")
  case "$cmd" in
    *dot-approve-watch.py*) return 0 ;;
    *) return 1 ;;
  esac
}

case "$1" in
  status)
    if is_running; then
      echo "运行中：pid $(cat "$PIDFILE")"
      exit 0
    fi
    echo "未运行"
    exit 3
    ;;
  on)
    if is_running; then
      echo "ON"
      exit 0
    fi
    rm -f "$PIDFILE"
    setsid nohup "$PY" "$WATCH" --loop >>"$LOG" 2>&1 < /dev/null &
    i=0
    while [ "$i" -lt 25 ]; do
      if is_running; then
        echo "ON"
        exit 0
      fi
      sleep 0.1
      i=$((i + 1))
    done
    echo "ERROR start-failed"
    exit 21
    ;;
  off)
    if is_running; then
      pid=$(cat "$PIDFILE")
      kill -TERM "$pid" 2>/dev/null || true
      i=0
      while [ "$i" -lt 25 ]; do
        kill -0 "$pid" 2>/dev/null || break
        sleep 0.1
        i=$((i + 1))
      done
      kill -KILL "$pid" 2>/dev/null || true
    fi
    rm -f "$PIDFILE"
    echo "OFF"
    exit 0
    ;;
  toggle)
    if is_running; then
      "$0" off
    else
      "$0" on
    fi
    exit $?
    ;;
  once)
    shift
    "$PY" "$WATCH" --once "$@"
    exit $?
    ;;
  *)
    echo "usage: $0 {status|on|off|toggle|once}" >&2
    exit 2
    ;;
esac
