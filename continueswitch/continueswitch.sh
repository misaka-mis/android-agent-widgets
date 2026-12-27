#!/system/bin/sh
# 「继续开关」的 root 控制脚本：控制 DroidSpace Ubuntu 容器里的 chatgpt-continue.sh
# 用法：continueswitch.sh {status|toggle|on|off}
PATH=/system/bin:/system/xbin
export PATH
NSENTER=/system/bin/nsenter
CACHE=/data/adb/continueswitch.container.pid

find_pid() {
  if [ -f "$CACHE" ]; then
    pid=$(cat "$CACHE" 2>/dev/null)
    case "$pid" in ''|*[!0-9]*) pid="" ;; esac
    if [ -n "$pid" ] && [ -f "/proc/$pid/root/root/chatgpt-continue.sh" ]; then
      cmd=$(tr '\0' ' ' 2>/dev/null < "/proc/$pid/cmdline")
      case "$cmd" in
        /sbin/init\ systemd.unified_cgroup_hierarchy=1*)
          printf '%s\n' "$pid"
          return 0
          ;;
      esac
    fi
  fi
  for f in /proc/[0-9]*/cmdline; do
    pid="${f#/proc/}"
    pid="${pid%/cmdline}"
    [ -f "/proc/$pid/root/root/chatgpt-continue.sh" ] || continue
    cmd=$(tr '\0' ' ' 2>/dev/null < "$f") || continue
    case "$cmd" in
      /sbin/init\ systemd.unified_cgroup_hierarchy=1*)
        printf '%s\n' "$pid" > "$CACHE" 2>/dev/null || true
        printf '%s\n' "$pid"
        return 0
        ;;
    esac
  done
  return 1
}

run_in_container() {
  pid=$(find_pid) || { echo "ERROR container-not-found"; return 20; }
  "$NSENTER" -t "$pid" -m -n -u -p -- \
    /bin/sh -c "export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin; $1"
}

run_toggle() {
  pid=$(find_pid) || { echo "ERROR container-not-found"; return 20; }
  res=$("$NSENTER" -t "$pid" -m -n -u -p -- /bin/sh -c "export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin; if /root/chatgpt-continue.sh status >/dev/null 2>&1; then /root/chatgpt-continue.sh stop >/dev/null 2>&1 && echo OFF || echo ERROR-stop; else /root/chatgpt-continue.sh start 60 >/dev/null 2>&1 && echo ON || echo ERROR-start; fi")
  rc=$?
  case "$res" in
    ON|OFF)
      printf '%s\n' "$res"
      return 0
      ;;
    *)
      echo "ERROR toggle-failed rc=$rc out=$res"
      return 21
      ;;
  esac
}

case "$1" in
  status)
    run_in_container "/root/chatgpt-continue.sh status"
    exit $?
    ;;
  toggle)
    run_toggle
    exit $?
    ;;
  on)
    run_in_container "/root/chatgpt-continue.sh start 60" >/dev/null 2>&1 && { echo "ON"; exit 0; }
    echo "ERROR start-failed"
    exit 22
    ;;
  off)
    run_in_container "/root/chatgpt-continue.sh stop" >/dev/null 2>&1 && { echo "OFF"; exit 0; }
    echo "ERROR stop-failed"
    exit 21
    ;;
  *)
    echo "usage: $0 {status|toggle|on|off}" >&2
    exit 2
    ;;
esac
