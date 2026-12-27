# 权限开关（Android）

独立的单按钮 App：桌面上蓝色「权限开关」图标（包名 `com.dsh.approveswitch`），
点一下切换容器内 ChatGPT Dot 权限申请的自动确认 watcher。

- 源码：`/workspace/approveswitch/`
- APK：`/workspace/approveswitch/dist/approve-switch-debug.apk`
- 手机构建目录：`/data/data/com.termux/files/home/一加13T/approveswitch`
- 依赖的 root 控制脚本：`/data/adb/dotapprove.sh`（`status|toggle|on|off`）
- 容器内实现：`/root/dot-approve-watch.py` + `/root/dot-approve.sh`（见 `/workspace/continueswitch/README.md`）

## 行为

点击透明 Activity → `ToggleCore.toggle()` → `su -c /data/adb/dotapprove.sh toggle`
→ 输出 `ON`/`OFF` → Toast 提示「Dot 权限自动确认：已开启/已关闭」→ 退出。

- 首次启动 watcher 默认关闭；开启后 watcher 会检测并自动点击权限弹窗里的 **Allow**。
- 这是切换开关：再点一次即关闭。
- 需要 Magisk root 授权（已为 UID <APPROVE_SWITCH_UID> 写入永久允许策略 `policy=2`）。

## 构建

```sh
cd /data/data/com.termux/files/home/一加13T/approveswitch
ANDROID_SDK_ROOT="$HOME/一加13T/sdk-cache" bash build.sh
```
