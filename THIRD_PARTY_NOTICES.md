# Third-Party Notices

本仓库不含预编译 APK 或第三方源码包。

| 项目 / 工具 | 上游 / 来源 | 许可证 | 说明 |
|---|---|---|---|
| Tesseract OCR | [tesseract-ocr/tesseract](https://github.com/tesseract-ocr/tesseract) | Apache-2.0 | `continueswitch/dot-approve-watch.py` 调用外部 OCR 引擎 |
| Pillow (PIL) | [python-pillow/Pillow](https://github.com/python-pillow/Pillow) | HPND / MIT-CMU | `dot-approve-watch.py` 图像处理依赖 |
| Android SDK / aapt2 / d8 / apksigner | Google / AOSP | Apache-2.0 | 外部构建工具 |
| xdotool / scrot | 各自 Linux 开源社区 | BSD / MIT | `dot-approve-watch.py` 在 Xvfb 容器内调用 |
| Magisk | [topjohnwu/Magisk](https://github.com/topjohnwu/Magisk) | GPL-3.0 | root 控制脚本运行环境 |
| DSHA / `@local/dsh-float-bridge` | [DSH-APP/DSHA](https://github.com/DSH-APP/DSHA) | MIT | `task-bubble` 配套本地状态桥接口与原版网页小泡泡概念参考 |
