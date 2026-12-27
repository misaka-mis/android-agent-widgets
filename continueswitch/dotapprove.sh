#!/system/bin/sh
# 「Dot 权限自动确认」的 root 控制脚本（被 Android 开关 App 调用）
# 用法：dotapprove.sh {status|toggle|on|off}
PATH=/system/bin:/system/xbin
export PATH
NSENTER=/system/bin/nsenter
CACHE=/data/adb/dotapprove.container.pid
[ -f "$CACHE" ] || cp /data/adb/continueswitch.container.pid "$CACHE" 2>/dev/null || true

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

case "$1" in
  status)
    run_in_container "/root/dot-approve.sh status"
    exit $?
    ;;
  toggle)
    run_in_container "/root/dot-approve.sh toggle"
    exit $?
    ;;
  on)
    run_in_container "/root/dot-approve.sh on"
    exit $?
    ;;
  off)
    run_in_container "/root/dot-approve.sh off"
    exit $?
    ;;
  *)
    echo "usage: $0 {status|toggle|on|off}" >&2
    exit 2
    ;;
esac
