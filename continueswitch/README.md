# 继续开关 + 权限开关（Android）

手机桌面上的两个自动化控制入口：

- **继续开关**（`com.dsh.continueswitch`）：点一下切换容器内 ChatGPT Dot 对话的「继续」自动发送。
- **权限开关**（`com.dsh.approveswitch`）：点一下切换「Dot 权限自动确认」watcher，自动点击权限弹窗中的 **Allow**。

## 已安装内容（OnePlus 13T）

| 项目 | 位置 / 值 |
|---|---|
| 继续开关 App | `com.dsh.continueswitch` v1.1 (versionCode 2)，UID <CONTINUE_SWITCH_UID> |
| 继续开关源码/构建目录 | `/data/data/com.termux/files/home/一加13T/continueswitch` |
| 继续开关 APK | `/workspace/continueswitch/dist/continue-switch-debug.apk` |
| 权限开关 App | `com.dsh.approveswitch` v1.0 (versionCode 1)，UID <APPROVE_SWITCH_UID> |
| 权限开关源码/构建目录 | `/data/data/com.termux/files/home/一加13T/approveswitch` |
| 权限开关 APK | `/workspace/approveswitch/dist/approve-switch-debug.apk` |
| 桌面位置 | 第 3 页（screen 索引 2）：第 4 行 ChatGPT / AVNC / 继续开关；第 5 行行首是 2×1「继续」小部件（item _id=197），其右侧是「权限开关」图标（_id=198，cellX=2,cellY=5） |
| 继续 root 控制脚本 | `/data/adb/continueswitch.sh`（root:root 755） |
| 权限 root 控制脚本 | `/data/adb/dotapprove.sh`（root:root 755） |
| 容器 PID 缓存 | `/data/adb/continueswitch.container.pid`、`/data/adb/dotapprove.container.pid` |
| 容器内继续脚本 | `/root/chatgpt-continue.sh` |
| 容器内权限管理脚本 | `/root/dot-approve.sh` |
| 容器内权限 watcher | `/root/dot-approve-watch.py`（tesseract-ocr 5.3.4 + tesseract-ocr-eng + python3-pil 10.2.0） |
| 容器日志 | `/var/log/chatgpt-continue.log`、`/var/log/dot-approve.log` |
| Magisk su 策略 | `policies` 表：UID <CONTINUE_SWITCH_UID> 与 <APPROVE_SWITCH_UID> 均为 `policy=2`（永久允许） |

## 使用

- **继续开关**：桌面图标点一下切换；桌面 2×1「继续」小部件显示「继续 已开启 / 已停止」，点卡片也可切换。
- **权限开关**：桌面蓝色「权限开关」图标，点一下切换 Dot 权限自动确认 watcher（开启时 Toast 显示「Dot 权限自动确认：已开启」，再点关闭）。
- `com.dsh.continueswitch` v1.1 还带有一个可选的 2×1「自动确认权限」状态小部件（`ApproveWidgetProvider`）；当前桌面使用的是更直接的「权限开关」图标按钮，该状态小部件未添加到桌面。

## 权限自动确认工作原理

```text
桌面「权限开关」图标点击
  → com.dsh.approveswitch.MainActivity（透明）
  → su -c /data/adb/dotapprove.sh toggle
  → /system/bin/nsenter 进入 DroidSpace 容器
  → /root/dot-approve.sh toggle → 启停 /root/dot-approve-watch.py --loop
```

Watcher（每约 2 秒，视觉变化时或最多 30 秒触发 OCR）：
1. `scrot` 截取 Xvfb :99，裁剪聊天区（x 820..2460, y 150..1085，避开输入框光标闪烁）。
2. `tesseract --psm 6 tsv` 识别文字，寻找 `Allow your dot to ...` 权限卡片。
3. 若同卡片已有 `Permission granted` 则跳过（已授权）。
4. 未授权卡片：在卡片下方寻找按钮——先用颜色/深色连通域检测填充按钮并单独 OCR（`--psm 7`，支持蓝/黑底白字），若无再用卡片下方文字条 OCR 兜底；识别 `Allow` / `Allow once` / `Approve`，并确认附近有 `Deny`。
5. 若卡片被输入框遮住（按钮不可见），用鼠标滚轮向下滚动把按钮露出来再识别。
6. 用 `xdotool mousemove X Y click 1` 点击 Allow；事件写入 `/var/log/dot-approve.log`。

已实测确认（容器内真实弹窗，非仅合成图）：
- 10:06:41 `DETECT button='allow' at (1144,938) deny_near=True` → `CLICKED 'allow'`，随后该 dot Email 请求显示 `Permission granted`。
- 10:20:19 `SCROLL down to reveal permission buttons` → 10:21:58 `DETECT button='allow' at (1144,938)` → `CLICKED`，Gmail 读取消息头请求显示 `Permission granted`。
- 已授权截图（负样本）返回未检测（exit 2），不会误点。
- 权限按钮的真实文案是 **`Allow`**（不是 Allow once），位置约为原图 (1144, 938)，Deny 在下方约 (1145, 1013)。

## 构建

两个 App 都使用 Termux 里同一套 Android 构建工具（aapt2 / javac 21 / d8 / apksigner，SDK 35）：

```sh
cd /data/data/com.termux/files/home/一加13T/continueswitch
ANDROID_SDK_ROOT="$HOME/一加13T/sdk-cache" bash build.sh
# -> dist/continue-switch-debug.apk

cd /data/data/com.termux/files/home/一加13T/approveswitch
ANDROID_SDK_ROOT="$HOME/一加13T/sdk-cache" bash build.sh
# -> dist/approve-switch-debug.apk
```

注意：`com.dsh.continueswitch` 已含两个 AppWidgetProvider（继续、权限），`com.dsh.approveswitch` 是独立的单按钮 App。

## 手动控制 / 回滚

```sh
# 继续开关状态 / 切换
su -c '/data/adb/continueswitch.sh status'
su -c '/data/adb/continueswitch.sh toggle'

# 权限自动确认状态 / 切换
su -c '/data/adb/dotapprove.sh status'   # 运行中 rc=0，未运行 rc=3
su -c '/data/adb/dotapprove.sh toggle'   # 输出 ON / OFF

# 停止权限 watcher
su -c '/data/adb/dotapprove.sh off'

# 卸载权限开关 App 并撤销 su
/system/bin/am force-stop com.dsh.approveswitch
su -c 'pm uninstall com.dsh.approveswitch'
su -c 'magisk --sqlite "DELETE FROM policies WHERE uid=<APPROVE_SWITCH_UID>;"'
```

继续开关 App 的卸载步骤见上一版说明；launcher 数据库安装前快照仍在
`/data/adb/launcher-before-continueswitch-20261221.db`；本次新图标由 launcher 自动添加，
未直接修改 launcher.db。
