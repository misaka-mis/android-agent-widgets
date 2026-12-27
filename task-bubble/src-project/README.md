# 会话小泡泡（Android 系统悬浮窗）

独立于鲸鱼娘 `com.whale.overlay` 的手机悬浮小泡泡，包名 `com.dsh.sessionbubble`。使用 `TYPE_APPLICATION_OVERLAY` 和用户启动的 `specialUse` 前台服务承载透明 WebView：内嵌网页插件的原版 CSS，并叠加**炫彩棱镜动效**（青、蓝、紫、粉与一点暖金的旋转光环；忙碌时加速）。系统浮窗收起时为 68dp，其中可见圆球直径 52dp；点击展开状态卡，按住拖动；会话进入运行态时短暂展开。初始位置在右侧中下方，避免遮住网页里现有的小泡泡。

当前动效源文件是 `assets/demo-prism.css`；早期的日蚀版 `assets/demo-eclipse.css` 和极光版 `assets/demo-aurora.css` 留作备份，不参与当前界面。原网页小泡泡的样式提取副本在 `assets/original-pod.css`，HTML 为 `assets/bubble.html`。演示页 `demo-preview.html` 可在右侧设计工作台点开；它展示的是 WebView 相同的 HTML/CSS，真正悬浮窗由手机上的应用显示。

每 5 秒读取本机 `127.0.0.1:8791/status`，仅显示状态与简短标签，不发送聊天消息，不请求远端。依赖已启用的 `@local/dsh-float-bridge`；接口使用 Bearer 令牌，应用在 Android Keystore 中 AES-GCM 加密保存。首次可在应用主页手动输入令牌，或由本机管理员把令牌写入应用私有 `files/bridge-token-once`，首次服务启动后导入并删除一次性明文。不要将令牌打进 APK、文档或提交记录。

使用本机已有 Android API 35 SDK 与 Termux 的 `javac`、`d8`、`aapt2`、`apksigner` 编译：

```sh
ANDROID_SDK_ROOT="$HOME/一加13T/sdk-cache" bash build.sh
```

产物 `dist/session-bubble-debug.apk`。通过应用主页启动/关闭泡泡；系统悬浮权限须单独授予本应用。关闭泡泡不会停用 DSH 的网页小泡泡或状态桥。没有设置开机自启；重启手机后如需泡泡，请在应用主页手动启动。

当前手机端展示的是状态桥的**汇总状态**和标签，而非网页插件的多会话列表；网页插件仍照常运行。若旧插件 `@local/dsh-floatwin` 占用 8791，状态桥无法绑定，泡泡会提示连接失败。鲸鱼娘此前已停用，不会因安装此应用启动。
