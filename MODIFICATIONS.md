# 独立版本的来源与修改

本项目基于 [jackwener/DSH-Android 的 41f35c61812f0c7e3669cdaecae41321d60bbd04](https://github.com/jackwener/DSH-Android/tree/41f35c61812f0c7e3669cdaecae41321d60bbd04)。该版本的根目录包含 [Apache License 2.0](LICENSE)，没有单独的 NOTICE。本项目新增了 [NOTICE](NOTICE) 和[组件许可说明](THIRD_PARTY.md)。上游作者和社区贡献者保留各自权利。

## 首次导入的改动

- 初始引擎固定为 [DeepSeek Harness 0.4.0-rc.1](https://github.com/deepseek-ai/deepseek-harness/commit/a27af8b2726eccfcbdbffc1c79b5100248bb81bc)。同步 npm 依赖、Android 插件、账号回调、模型配置、会话分支、标题和工具调用处理。更新 Android 补丁，在硬链接不可用时支持复制，移除已过时的时区补丁。
- 原生构建更新到 Node.js 24.22.3。新增原生库整理脚本，复用经校验的 ripgrep，其他原生库来自本地构建。
- 应用名称改为 DSH Harness，安装包 ID 改为 `app.dsh.harness`。保留 Kotlin 命名空间和 JNI 接口，更新快捷方式、任务标识、屏幕来源过滤和相关测试。早期测试 APK 使用不同的应用 ID，不在本次分发范围内。
- 新仓库独立维护签名和发布渠道。默认停用应用更新，删除原更新清单，关闭发行构建使用调试签名的回退逻辑。插件市场仍可访问原项目维护的公共插件目录。
- 重写构建、发布、贡献与安全说明。省略上游内部助手配置、工作日志及原宣传图。新增许可副本与分发检查，不包含本地密钥、构建缓存或 APK。

## 权限与多模型协作

- 新会话默认使用操作需确认。敏感设备读取按权限审批，危险设备操作和显式指定协作模型需单次授权。同步中、英、俄三种语言的设置和审批说明。
- 增加可选协作模型和精确的模型允许名单，区分主模型与子任务指令。补充权限、模式、模型配置及模拟服务集成测试。

## 0.3.12 安全维护

- 加强外部分享、网页访问、凭据使用、交互审批、规则执行和归档校验。升级 npm 依赖，新增对应回归测试。
- 保留正式应用 ID，提供独立预览 ID、快捷方式和分阶段发布流程。将 Node.js 从 24.22.3 更新至 24.24.0，从源码重建并校验原生扩展依赖。

## 0.3.13 稳定发行渠道

- 独立稳定安装身份，按应用包名设置回调和快捷方式。更新要求当前签名证书一致。
- 移除一次性预览签名发布流程。CI 只提供经过测试的未签名候选包，正式发布由密钥持有人在本地确认。

## 0.3.14 内核更新

- 将 [DeepSeek Harness 更新到 0.4.0-rc.2](https://github.com/deepseek-ai/deepseek-harness/commit/29eacede0b60be1d4943f53ab40854d55a207ffd)，同步引擎和 Android 插件依赖。在实际打包的文件操作模块中保持新建文本文件私有，限制远端文件权限。
- 升级时保留插件暂停状态。协作审批完成时复核授权范围和任务内容。禁止缺少迁移路径时清空本地数据库，验证旧引擎会话续用和新版签名限制。保留独立包名及离线签名流程。

## 0.3.15 实验渠道

- 同步 DeepSeek Harness 0.4.1-alpha.1，并根据 shell 结构与文件创建选项调整补丁 04、27。保留调用方选择的属主权限与原有文件权限。
- 单独设置应用 ID、标签、回调、快捷方式、更新源、签名登记和预发布流程。补充两个安装身份并存、更新和私有数据隔离测试。

## 修改过的上游文件

以下文件均已在文件内标注修改。路径相对于仓库根目录。

- `app/src/test/java/io/github/jackwener/dsh/core/update/ApkCheckTest.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/update/ApkCheck.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/remote/RemoteLaunch.kt`
- `app/src/test/java/io/github/jackwener/dsh/core/remote/RemoteLaunchTest.kt`
- `app/src/test/java/io/github/jackwener/dsh/core/data/MigrationTest.kt`
- `js/test/attachment-dir-sync.test.mjs`
- `js/test/provider-network.test.mjs`
- `js/packages/plugin-extensions/boot.js`
- `.gitignore`
- `README.md`
- `SECURITY.md`
- `app/build.gradle.kts`
- `app/src/main/AndroidManifest.xml`
- `app/src/main/java/io/github/jackwener/dsh/core/data/SettingsRepository.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/engine/EngineManager.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/model/Models.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/session/Model.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/session/Projection.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/session/SessionStore.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/update/AppUpdater.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/update/UpdateManifest.kt`
- `app/src/main/java/io/github/jackwener/dsh/feature/conversation/Slots.kt`
- `app/src/main/java/io/github/jackwener/dsh/feature/quick/ScreenContext.kt`
- `app/src/main/java/io/github/jackwener/dsh/feature/settings/ProvidersUi.kt`
- `app/src/main/java/io/github/jackwener/dsh/feature/settings/SettingsScreen.kt`
- `app/src/main/java/io/github/jackwener/dsh/feature/settings/SettingsViewModel.kt`
- `app/src/main/java/io/github/jackwener/dsh/feature/update/UpdateUi.kt`
- `app/src/main/res/values-en/strings.xml`
- `app/src/main/res/values-ru/strings.xml`
- `app/src/main/res/values/strings.xml`
- `app/src/main/res/xml/shortcuts.xml`
- `app/src/test/java/io/github/jackwener/dsh/core/session/ProjectorTest.kt`
- `app/src/test/java/io/github/jackwener/dsh/core/update/UpdateManifestTest.kt`
- `app/src/test/java/io/github/jackwener/dsh/feature/quick/ShortcutsXmlTest.kt`
- `docs/ARCHITECTURE.md`
- `docs/CONTRIBUTORS.md`
- `docs/ENGINE-CONTRACT.md`
- `docs/PLUGINS-CONTRACT.md`
- `docs/RELEASE.md`
- `js/README.md`
- `js/build-engine.sh`
- `js/engine/package-lock.json`
- `js/engine/package.json`
- `js/packages/bundle-android/cordis.patch.yml`
- `js/packages/bundle-android/package.json`
- `js/packages/llm-service-lite/package.json`
- `js/packages/plugin-account/index.js`
- `js/packages/plugin-account/loopback.js`
- `js/packages/plugin-account/package.json`
- `js/packages/plugin-device/package.json`
- `js/packages/plugin-extensions/index.js`
- `js/packages/plugin-extensions/package.json`
- `js/packages/plugin-guard/continuation.js`
- `js/packages/plugin-guard/index.js`
- `js/packages/plugin-guard/observations.js`
- `js/packages/plugin-guard/package.json`
- `js/packages/plugin-guard/session-fork.js`
- `js/packages/plugin-guard/session-model.js`
- `js/packages/plugin-guard/session-title.js`
- `js/packages/plugin-mode/deferred.js`
- `js/packages/plugin-mode/index.js`
- `js/packages/plugin-mode/package.json`
- `js/patches/04-shell-system-bin-sh.patch`
- `js/patches/05-hardlink-copy-fallback.patch`
- `js/patches/07-android-profile-template.patch`
- `js/patches/13-attachment-dir-sync-android.patch`
- `js/patches/19-tool-command-owners.patch`
- `js/patches/20-plugin-market-fetch-hook.patch`
- `js/patches/21-sdk-prompt-steer.patch`
- `js/patches/UPSTREAM.md`
- `js/scripts/measure-prompt.mjs`
- `js/test/extensions-unit.test.mjs`
- `js/test/guard-ask.test.mjs`
- `js/test/host-ac8-resume.mjs`
- `js/test/host-e2e.mjs`
- `js/test/mode.test.mjs`
- `js/test/prompt.test.mjs`
- `js/test/sdk-requests.test.mjs`
- `js/test/session-fork.test.mjs`
- `js/test/session-title.test.mjs`
- `js/test/working-directory-engine.test.mjs`
- `native/README.md`
- `native/build.sh`
- `native/patches/node/termux-deps-uv-uv.gyp.patch`
- `native/prebuilt.sh`
- `settings.gradle.kts`
- `tools/make-update-manifest.py`
- `app/src/main/java/io/github/jackwener/dsh/MainActivity.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/account/AccountRepository.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/capability/CapabilityHub.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/capability/tools/BrowserTools.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/capability/tools/RuleTools.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/capability/tools/ScreenTools.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/data/Database.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/engine/EngineInstaller.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/engine/JsonRpcPeer.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/extensions/ExtensionsRepository.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/extensions/InstallSource.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/extensions/McpConfig.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/platform/Browser.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/platform/adb/LocalAdb.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/provider/ModelVerify.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/provider/Providers.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/provider/SpeechToText.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/remote/RemoteEngine.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/remote/RemoteHost.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/trigger/RuleValidation.kt`
- `app/src/main/java/io/github/jackwener/dsh/core/trigger/TriggerHub.kt`
- `app/src/main/java/io/github/jackwener/dsh/feature/account/PlatformWebScreen.kt`
- `app/src/main/java/io/github/jackwener/dsh/feature/account/SignInRouting.kt`
- `app/src/main/java/io/github/jackwener/dsh/feature/extensions/McpTab.kt`
- `app/src/main/java/io/github/jackwener/dsh/feature/quick/QuickActivity.kt`
- `app/src/main/java/io/github/jackwener/dsh/feature/settings/RemoteUi.kt`
- `app/src/main/res/xml/data_extraction_rules.xml`
- `app/src/test/java/io/github/jackwener/dsh/core/extensions/McpConfigTest.kt`
- `app/src/test/java/io/github/jackwener/dsh/core/model/PermissionPresetTest.kt`
- `app/src/test/java/io/github/jackwener/dsh/core/trigger/RuleValidationTest.kt`
- `app/src/test/java/io/github/jackwener/dsh/feature/account/SignInRoutingTest.kt`
- `gradle/wrapper/gradle-wrapper.properties`
- `js/packages/plugin-extensions/archive.js`
- `js/packages/plugin-extensions/sources.js`

## 未沿用的文件

- `.agents/skills/lessons/SKILL.md`
- `AGENTS.md`
- `LESSONS.md`
- `docs/screenshots/hero.webp`
- `js/patches/11-sdk-prompt-time-zone.patch`
- `update/latest.json`
