# android-agent-widgets

三个独立的轻量级 Android 桌面 Agent 辅助小工具源码合集（均可通过 Termux 内的 `aapt2` / `javac` / `d8` / `apksigner` 直接构建，无需完整 Android Studio）：

| 目录 | 包名 | 功能 |
|---|---|---|
| `approveswitch/` | `com.dsh.approveswitch` | 透明单按钮 App：一键切换容器内 ChatGPT Dot 权限自动确认 watcher |
| `continueswitch/` | `com.dsh.continueswitch` | 桌面图标 + 2×1 小部件 + `dot-approve-watch.py`（基于 Tesseract OCR 检测 `Allow` / `Deny` 权限卡片） |
| `task-bubble/` | `com.dsh.sessionbubble` | `TYPE_APPLICATION_OVERLAY` 系统悬浮状态气泡（WebView + 多套 CSS 棱镜动效 + Android Keystore AES-GCM 令牌存储 + `status_bridge.py`） |

> 本仓库已剔除预编译 APK、签名文件与运行态 `state.json`，设备相关 UID 已替换为占位符。

## 构建示例（Termux + Android SDK 35）

```sh
cd approveswitch
ANDROID_SDK_ROOT="$HOME/sdk-cache" bash build.sh
```

`continueswitch/` 与 `task-bubble/src-project/` 构建方式相同。

## 安全提醒

- `approveswitch` / `continueswitch` 需要 Magisk root 权限来调用 `/data/adb/` 下的控制脚本。
- `task-bubble` 的 Bearer Token 必须保存在 Android Keystore 或运行期私有文件中，严禁打进 APK 或提交到 Git。

## 许可证与第三方致谢

原创代码与样式采用 [MIT License](LICENSE)。外部依赖与出处见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
