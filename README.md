<!-- Modified by the independent DSH project. See MODIFICATIONS.md. -->
# DSH

**0.3.15 实验渠道候选，未签名** · [内核升级与安全复核](docs/HARNESS-ALPHA.md)。首次安装请保留旧版，私有数据不会自动迁移。参见[长期签名与发布](docs/RELEASE.md)、[数据保留](docs/PRESERVE-DATA.md)和[审核记录](docs/HARNESS-ALPHA.md)。

[0.3.12 独立预览版说明](docs/PREVIEW-0.3.12.md) · [安全复审](docs/SECURITY-REVIEW-0.3.12.md)。预览包使用 app.dsh.harness.preview0312，可与旧版并存。下面的应用 ID 为实验构建默认值。

DSH Harness 是一款独立维护的 Android 智能助手。它在手机上运行 DeepSeek Harness，可在用户授权后整理文件、操作应用、调用工具，也能通过 SSH 连接远程工作区。

本项目基于 [jackwener/DSH-Android](https://github.com/jackwener/DSH-Android/tree/41f35c61812f0c7e3669cdaecae41321d60bbd04) 开发，感谢原作者和[社区贡献者](https://github.com/jackwener/DSH-Android/graphs/contributors)。本仓库由独立维护者管理，与原项目和 DeepSeek 官方没有隶属关系，也未获其背书。

| 项目 | 说明 |
| --- | --- |
| 系统 | Android 10 及以上，ARM64 |
| 应用 | DSH Experimental，固定应用 ID 为 `app.dsh.harness.experimental` |
| 引擎 | [DeepSeek Harness 0.4.1-alpha.1](https://github.com/deepseek-ai/deepseek-harness/tree/dsh-v0.4.1-alpha.1)，Alpha 版 |
| 运行时 | Node.js 24.24.0 |
| 分发 | 实验渠道只接受固定证书和递增版本号。正式签名前仅提供未签名测试候选。 |

## 使用前

可用 DeepSeek 账号或自行配置的模型服务。模型会收到任务需要的内容，包括你选择的文件或授权读取的屏幕文字。建议先从只读模式开始，按需授予文件、无障碍或通知权限。详见[安全说明](SECURITY.md)。

插件市场的默认目录仍由上游 DSH-Android 维护。安装第三方插件前请核对来源和权限。实验候选使用本仓库的更新清单。普通开发构建默认关闭更新。

## 多模型协作

在「设置 → 模型服务 → 多模型协作」中选择一个可选协作模型。默认跟随对话模型。要独立复核，可以在允许子智能体的会话里这样说：

> 请先整理这份方案，再请协作模型独立核对数字。只给它脱敏后的数据，列出分歧、证据和你最终采用的结论。如果没有第二个模型，请直接说明。

主模型负责分工与核验。每次指定协作模型启动子任务前，应用都会显示目标服务商、模型和任务供你确认。子任务及其工具结果会发给该服务商，可能额外计费。切换设置后，运行中的任务可能继续使用原配置，待引擎空闲并重新加载后生效。详见[安全说明](SECURITY.md)。

## 从源码构建

准备 JDK 21、Android SDK 37.2、NDK r29、Node.js 24.24.0、Clang 19 或更高版本、LLVM、Ninja、Python 3 和常规 Unix 构建工具。首次编译 Node 与 V8 较耗时，请保留 `toolchains/` 缓存。执行下列命令前先按[原生构建说明](native/README.md)准备所需工具。

```bash
export WORK="$PWD/toolchains"
export NDK="/path/to/android-ndk-r29"
export ANDROID_HOME="/path/to/android-sdk"
native/build.sh
bash tools/stage-android-libs.sh
js/build-engine.sh
./gradlew :app:assembleDebug
```

调试版输出在 `app/build/outputs/apk/debug/`。仅在你自己的测试设备上使用调试签名。独立发行版需配置专用签名密钥，详见[发布说明](docs/RELEASE.md)。

## 开发与验证

```bash
python3 tools/check-distribution.py
node --test js/test/package-files.test.mjs js/test/link-fallback.test.mjs
./gradlew :app:testDebugUnitTest -Pdsh.fetchShizuku=false
```

详见[架构](docs/ARCHITECTURE.md)、[引擎接口](docs/ENGINE-CONTRACT.md)、[插件接口](docs/PLUGINS-CONTRACT.md)和[引擎构建说明](js/README.md)。

## 许可证

派生的 Android 项目沿用 [Apache License 2.0](LICENSE)。部分 JavaScript 包和其他组件具有独立许可。请保留 [NOTICE](NOTICE)、[修改记录](MODIFICATIONS.md) 和[第三方许可](THIRD_PARTY.md)。DeepSeek 等商标归各自权利人所有。
