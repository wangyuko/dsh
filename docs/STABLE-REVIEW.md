# 0.3.13 稳定渠道审核记录

基线为 [0.3.12 合并提交](https://github.com/wangyuko/dsh/commit/1e1fa924c55c3fabf1c49afc3b7d0b062f867135)，保留[原安全复审](SECURITY-REVIEW-0.3.12.md)及[迁移工具](PRESERVE-DATA.md)。本次没有引入旧私有数据导入机制。后续 0.3.14（32）内核升级与测试见[版本记录](HARNESS-RC2.md)。

| 入口 | 审核与限制 |
|---|---|
| 安装身份 | app/build.gradle.kts 设定 app.dsh.harness.stable。调试构建追加 .debug。保留原 Kotlin 与 JNI 命名空间。Gradle 发布构建只输出未签名候选。 |
| 系统入口 | Manifest 中的 files、workspace、shizuku authority 和任务归属由 applicationId 生成。分别检查正式及调试版三条快捷方式。系统助手、输入法、通知与辅助功能仍需用户核准。外部调用 RUN_TASK 建议指定目标包。 |
| 登录 | Kotlin 回调要求当前 BuildConfig.APPLICATION_ID 和精确的 account/login。引擎用 DSH_ANDROID_PACKAGE 生成同一 scheme 及显式包名。旧版 dsh-android 回调与新渠道分离。使用模拟账号和回环服务验证登录完成页。 |
| 更新 | ApkCheck 仅接受当前签名完全相同的更新，系统无法返回当前证书时停止更新，拒绝只在历史证书中匹配的身份。离线签名前要求从 prepare 终端独立核对候选 SHA-256，在签名机私有临时目录二次校验后再使用密钥。tools/stable_release.py 验证真实签名方案、证书与 APK 身份。tools/publish_stable.py 回查稳定发行历史、手动授权来源、主分支、产物及标签。 |
| 密钥 | 自动生成的测试密钥仅用于无业务代码的合成包。发行代码不自动生成密钥，签名与发布分开。未登记证书时只能生成未签名候选。线下保管、离线介质和密码恢复仍需发行人亲自验证。 |

本地回归入口为 `python3 -B tools/test_stable_release.py`。使用官方 Android SDK、临时测试证书和独立测试包，验证 31 → 32 → 33、备份副本、错误证书、错误包名、重复或下降的版本、损坏包、证书缺失及未授权的工作流。测试不生成可供用户安装的正式签名包。

本地已通过 10 项发行测试。模拟 GitHub 接口时，使用合成身份和真实 SDK 工具生成并核对更新清单，检查候选替换、草稿摘要不符时停止、发布后回读 5 个文件、重复版本及历史签名不一致。没有连接真实发布接口。Android 10（API 29，x86_64）隔离模拟器已实测 31 → 32 → 33 两次覆盖安装，均能读回合成应用的数据文件和偏好值。最终分支的构建与测试记录见 [Actions](https://github.com/wangyuko/dsh/actions/workflows/stable-candidate.yml?query=branch%3Arelease%2Fstable-signing)。

未经验证的事项包括真实密钥恢复、实体设备升级及保留数据、第三方账号跳转、正式发布和手机在线更新。测试证书可用不代表正式签名已登记。SSH 兼容库的既有上游风险继续适用。

可选模拟器回归使用全新、隔离的 Android 10 或更高版本虚拟设备。设置 JAVA_HOME 和 ANDROID_HOME 后执行 `bash tools/test_stable_emulator.sh emulator-5560`，将序列号换成该虚拟设备的实际序列号。脚本拒绝真机和已存在的测试包。合成应用首次写入一个测试文件和偏好值，后两版通过系统安装器覆盖后重新读取，并在第三版使用合成密钥副本。测试结束后只保留虚拟机内的测试包，不涉及 DSH 安装。它不验证 ARM64 引擎、真实签名或旧预览版数据迁移。
