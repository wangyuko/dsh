# DSH 0.3.12 安全复审

范围是从 019224c 到 4b274d0 的协作改进及仓库现有 Android、JS、原生运行时、构建、签名与更新路径。路径中的 K 代表 app/src/main/java/io/github/jackwener/dsh。优先级按数据敏感度、调用前提和影响排列。下表记录设计检查与加固，不代表每项均已在设备上复现，也不能证明不存在其他风险。

|优先级和入口|判断和处理|验证及剩余风险|
|---|---|---|
|高 · 模型与 MCP|K/core/provider/Providers.kt、ModelVerify.kt、SpeechToText.kt 和 K/feature/settings/SettingsViewModel.kt 处理列模型、测试与转录。变化的服务地址及重定向可能改变接收方。限制复用已保存的密钥和秘密头，关闭这些请求自动跟随重定向。K/core/extensions/McpConfig.kt 按服务、端点和头名隔离凭据。|BoundaryTest、McpConfigTest、provider-headers、extensions。更换来源或 MCP 端点后重新填写密钥。旧 MCP 头不自动迁移。自定义网络服务、保留的 LAN 明文 HTTP 和用户安装的 CA 仍需用户信任。不要向 HTTP 发送隐私数据。|
|高 · 远程执行|K/core/remote/SshTransport.kt 核对首次信任与主机密钥变化。RemoteHost.kt、RemoteUi.kt 将新主机的手机 API 密钥共享默认关闭，地址、端口或用户名变化时清空凭据草稿，并限制旧值填充。|RemoteRuntimeTest、RemoteRealDshTest、BoundaryTest。请独立核对指纹。用户开启共享后，远程进程可以读取密钥，原有显式配置会保留。|
|高 · 审批和自动化|K/core/model/Models.kt、session/SessionStore.kt、trigger/RuleValidation.kt、trigger/TriggerHub.kt 及 capability/CapabilityHub.kt。交互式 shell 通道与规则修改逐次确认。权限模式切换撤销之前的授权。规则启动时核对启用状态和版本，规则不能修改规则。|PermissionPresetTest、RuleValidationTest、guard-ask、sdk-requests。已发出的操作无法自动撤回。已授权的无人值守任务仍有对应设备权限，须控制白名单。|
|高 · 屏幕和外部内容|K/core/capability/tools/ScreenTools.kt、BrowserTools.kt 将屏幕和浏览器读取归入敏感操作。浏览器限制为 HTTP(S) 网页并关闭本地文件、内容 URI 和混合内容。K/feature/account/SignInRouting.kt 和 PlatformWebScreen.kt 限制返回路径和发往外部的导航信息。|BoundaryTest、SignInRoutingTest。浏览器与模型仍可读取获授权的网页内容。请在真机复测账号登录、支付跳转、弹窗和多版本共存。|
|高 · 插件、文件和分享|AndroidManifest.xml、K/MainActivity.kt、feature/quick/QuickActivity.kt 与 core/extensions/ExtensionsRepository.kt。外部分享限定其他提供商的内容 URI，导入前确认，暂存目录隔离并限量。js/packages/plugin-extensions/archive.js、sources.js 校验归档大小、路径和暂存文件。K/core/engine/EngineInstaller.kt 校验解压目录边界。|BoundaryTest、WorkspaceProviderTest、extensions-unit、extensions。系统文件提供商允许分享较大范围的存储，仍需核准授权的实际文件。文件读取、插件和本地 MCP 具有实际数据访问能力，不能把插件当成沙箱。|
|高 · 协作和提示注入|K/core/session/Collaborator.kt、js/packages/plugin-guard/index.js 和 K/feature/conversation/Slots.kt。限定允许的模型组合与交互主会话，审批服务缺失时拒绝，保留完整协作参数供核对。|guard-ask、sdk-requests、mode。网页、通知、文件、子任务结果应当视为外部数据。提示词不能自动脱敏，也不能彻底防止诱导。对话模型和授权协作服务能获得相关任务及工具结果。|
|中 · 系统入口与隐私|AndroidManifest.xml、K/core/platform/Workspace.kt、K/core/data/SecretStore.kt 和 res/xml/data_extraction_rules.xml。复核导出组件及文件权限，系统备份关闭，补齐设备迁移排除项。秘密值采用 Android Keystore 保护。减少 RPC、远程标准错误、账号与自动化日志内容。|WorkspaceProviderTest、SignInBrowserTest。系统语音、辅助功能和通知服务需真机验证。调试、诊断及用户导出的会话仍可能含隐私，请在分享前检查。|
|中 · Shizuku、ADB 与设备工具|K/core/platform/adb/AdbMdns.kt、ShizukuInstaller.kt、capability/tools/SystemTools.kt 和 tools/fetch-shizuku.sh。复核本机发现、安装包摘要和证书、命令来源、设备授权与禁止清单。|ShellAccessTest、hardline、安装包校验。高权限通道在授权后仍有很大操作范围，按需启用并及时关闭。不把命令文本过滤当作隔离。|
|中 · 更新与发布|K/core/update/UpdateManifest.kt、ApkCheck.kt 校验包名、版本、HTTPS、摘要和签名关系。自动更新保持关闭。CI 固定 Action 提交，区分只读构建和发布权限，发布前比较成功候选、合并父提交和 main 目录树。|ApkCheckTest、UpdateManifestTest、tools/check-preview.sh。单独预览 ID 和一次性证书不提供后续覆盖升级保证。正式包需由原签名持有人签署。|

## 依赖及验证范围

- npm 生产锁文件的初次检查报告 21 个依赖项报警，包含传递依赖。MCP SDK client、core、server 由 2.2.0 升至 2.3.0。涉及[跨来源请求](https://github.com/advisories/GHSA-6prh-2h8m-c8cw)和[服务端隔离](https://github.com/advisories/GHSA-jm63-cq47-j5jp)。服务端库存在于锁文件中，未据此推定在手机上对外提供服务。
- 将嵌套 fflate 0.8.2 统一至 0.8.4，将 tar 7.5.24 升至 8.2.3。[fflate 公告](https://github.com/advisories/GHSA-px8p-9vwx-vf98)和 [tar 公告](https://github.com/advisories/GHSA-7c32-79xj-j3jp)涉及归档处理。检查时 npm audit --omit=dev 已为 0。该结果不能覆盖用户以后安装的插件、所有内嵌代码、Gradle 依赖或原生库。
- 使用 Gradle 的 releaseRuntimeClasspath 核对 239 组公开 Maven 坐标及版本。OSV 命中 [net.i2p.crypto:eddsa 0.3.0](https://github.com/advisories/GHSA-p53j-g8pw-4w5f)，见 app/build.gradle.kts 和 K/core/remote/SshTransport.kt。高优先级残留风险，仅在使用相应 SSH 功能时涉及。公告无已修复版本，替换提供程序需先验证不同 Android 版本和主机的兼容性。本次未替换，建议暂缓在手机上使用 SSH 私钥，使用本地模式。版本命中不等于已确认设备可被攻击。
- 测试依赖 Robolectric 引入的 [Guava 33.6.0-jre](https://github.com/advisories/GHSA-xxph-c9ww-hj94) 未进入 Release 依赖图。将测试版本更新到 33.7.2-jre。ExtensionsStoreTest 在触发重启前建立订阅并限制等待时间，避免丢失通知后测试挂起。
- 保持 compileSdk 37.2、minSdk 29、targetSdk 36 和 ARM64。校验 Gradle 9.8.2 官方发行包摘要，复核版本目录和解析依赖。native/build.sh 增加 npm 原生插件源的完整性校验。原 0.3.11 运行库包含 Node.js 24.22.3。高优先级更新到 [24.24.0 官方安全版](https://nodejs.org/en/blog/release/v24.24.0)，涉及 TLS、HTTP/2 等路径。版本匹配不能证明每个问题都可在本应用中触发。新构建校验官方源码包摘要，使用 NDK r29 和项目补丁重新编译 Node/V8 及绑定。ripgrep 沿用 tools/stage-android-libs.sh 固定的二进制摘要。没有对所有传递依赖作独立安全认证。
- 发布候选运行 JS 测试、引擎入口 A/C/F、本机 SSH 与 Android 单元测试。真实付费模型、第三方账号、厂商 ROM、无障碍服务、通知、ADB 配对及安装与迁移须在设备上另行确认。不要卸载旧版来尝试迁移。
