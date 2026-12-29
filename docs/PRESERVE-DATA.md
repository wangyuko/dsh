# DSH 升级前的数据保留指南

**请保留正在使用的旧版，不卸载、不清除存储。** 如果安装器提示先卸载，取消操作。独立预览版首次启动时没有旧记录，不能据此判断旧记录已丢失。切回旧版核对数据。

## 先判断是否可以原地更新

| 原安装来源 | Android 身份 | 已核验安装包的证书 SHA-256 | 可行路径 |
|---|---|---|---|
| [v0.3.11](https://github.com/wangyuko/dsh/releases/tag/v0.3.11) | DSH Harness · app.dsh.harness · 29 | `f25bc886ae2ca6a599eb25165da11a5e0e65981c71a506a3e39b5ba8f1fa87f0` | 找原发行签名持有人，用原证书签署同包名、更高版本号的包并先验证。 |
| [v0.3.11-preview.52149333429](https://github.com/wangyuko/dsh/releases/tag/v0.3.11-preview.52149333429) | DSH Harness · app.dsh.harness · 29 | `157471b8b2ede8e5f309a68a3e47ac2616846b372a9aa7c7a6586dd0917b494d` | 一次性预览签名，工作流清理私钥。与上一个版本同名，证书不同，无法互相覆盖。目前只能保留旧应用并复制可导出的内容。 |
| [v0.3.12-preview](https://github.com/wangyuko/dsh/releases/tag/v0.3.12-preview) | DSH Preview 0.3.12 · app.dsh.harness.preview0312 · 30 | `ddabbdef15940510842d94b34c14b0f438ac0441fec574d97de0f9356984911e` | 独立身份，一次性签名。可与上面任一旧版并存，不能直接访问它的私有数据。保留此版本时也要遵循同样的签名限制。 |
| 上游或其他渠道 | 待核实 | 不能仅靠版本号判断 | 使用同一发行方的更新渠道。这里的三个文件不能证明其他安装的身份。 |

0.3.11 的两个版本名和版本号相同。用原下载记录和保留的原安装包区分来源，不需要向任何人提供密钥。已发布 APK 的证书是公开材料，无法替代签名私钥。Android 的正常更新通常保留应用沙箱，仍需核对代码是否兼容原数据及设备上的授权状态。有关系统规则见 [Android 应用签名](https://developer.android.com/studio/publish/app-signing) 和 [Android 沙箱](https://source.android.com/docs/security/app-sandbox)。

## 现在就能操作的项目

1. 在旧版打开一个已知会话，确认私有记录还在。暂停会写文件的任务。旧版进入 **设置 → 能力 → 在“文件”中打开工作目录**。若厂商系统无法从这里打开，可尝试系统“文件”的侧边栏，选择 **DSH Harness** 或对应的旧版名称。
2. 先选一个普通文档测试。使用 **复制到**，选本机新建的私密文件夹，保留源文件。按需复制其他个人文档和 `attachments` 里的已确认附件。不要直接复制整棵目录、隐藏配置、密码、插件、私钥或日志，不要上传到公共云端。如果系统不提供复制操作，保持原样。
3. 核对文件数和大小并打开样本。若新旧版并存，在系统“文件”中把副本复制到新应用根目录下新建的空文件夹，避免同名覆盖。可先验证一个文件是否能在新版中打开。共享存储中的原文件通常仍在原位，重新授权并选择原目录即可，无须搬动。
4. 如需留存少量对话文字，旧版可对单条消息或回复使用复制，粘贴到受保护的本地笔记。不要复制密钥或使用跨设备剪贴板。手工复制的文本不能恢复会话状态或关联附件。
5. 目标版本重新确认登录、模型、MCP、SSH 主机与工具权限。重新建立规则时先禁用，在确认触发条件后只在一个版本中启用，避免两份自动化重复执行。不要让新旧版本同时写同一目录。即使普通文件比对一致，也要保留承载私有数据的原应用。

## 哪些内容可以迁移

下列路径是源码中的存储边界，供核验设计用。无需进入 Android 私有目录。范围为上表三个发布版本，源码位置相对 [Android 模块](../app/src/main/java/io/github/jackwener/dsh)。

| 数据 | 仓库证据 | 不同安装身份间可用的路线 |
|---|---|---|
| 普通工作文件、部分附件 | `core/platform/Workspace.kt` 的 home 为 files/home，`WorkspaceProvider.kt` 提供系统文档根，`feature/settings/SettingsScreen.kt` 的 AgentSection 提供入口，`feature/conversation/Composer.kt` 写入 home/attachments | 仅复制用户已选的文件。文档提供者不会公开整个应用。 |
| 会话、消息、子任务、运行轨迹、用量、规则和运行记录 | `core/data/Database.kt` 的 dsh.db，sessions、events、usage、rules、rule_runs 表。引擎另有会话状态。两代都使用 Room schema 7。 | 旧版未提供可还原这些记录的全量导出。可在旧版保留和浏览，部分文字可通过 `feature/conversation/Stream.kt` 的复制操作留存。 |
| 引擎状态、账号、插件和配置 | `core/engine/EngineManager.kt` 分开设置 HOME 和 DSH_HOME，后者为 files/dsh-home。另见 [引擎架构](ARCHITECTURE.md)、[插件存储](PLUGINS-CONTRACT.md)、`core/account/AccountRepository.kt` | 工作目录不含引擎私有状态。新安装重新登录，从可信来源重新安装扩展并重新审批。不能把插件或命令自动导入作为迁移方式。 |
| 设置、模型路由、SSH 主机、MCP 与凭据 | `core/data/SettingsRepository.kt` 和 `core/remote/RemoteHostStore.kt` 使用两个 DataStore。`core/data/SecretStore.kt` 用 Android Keystore 和 noBackupFilesDir 保护秘密。`core/extensions/McpConfig.kt` 在 0.3.12 改为按端点绑定。 | 跨安装不能依靠复制密文恢复。重新配置并核对接收方。即使同签名升级，旧 MCP 秘密头也需要重新输入。 |
| 截图、应用经验和设备授权 | `core/capability/ShotStore.kt`、`AppNotes.kt`、`core/platform/adb/LocalAdb.kt` 及系统设置 | 旧版的 shots、app_notes.json 和配对材料不在工作区。保留旧版，新版重新核准必要权限并按需重新配对。 |
| 系统备份与诊断 | [Manifest](../app/src/main/AndroidManifest.xml) 关闭 allowBackup，另有 [提取排除规则](../app/src/main/res/xml/data_extraction_rules.xml)。`core/diagnostics/DiagnosticsExport.kt` 是诊断入口。 | 不依赖系统备份、换机工具或诊断日志还原用户数据。不同 Android 版本与厂商的设备转移行为可能不同。诊断文件不是对话备份。 |

## 可选的离线文件备份与比对

只需要在手机上复制文件时，上述系统入口就能使用。以下电脑辅助工具适合需要可复核副本的情况。它们不会连接设备、调用模型、安装应用或上传文件。请先将审核过的文件副本放进一个专用、静止、受信任的本地文件夹。不要指向整个用户主目录、外部同步目录、应用目录或未受信任的共享磁盘。

使用 Python 3.11 或更高版本。备份工具需要 Python 的 `cryptography` 包，验证环境用的是 50.0.0。以下示例从仓库根目录开始，使用 macOS 或 Linux 终端。请先在仓库外的本地私密目录 `$HOME/DSH-personal` 中准备好 `selected` 文件夹。明文、加密包和恢复目录都不要放进 Git 工作区。备份文件和恢复目标应在选区外，并使用全新名称。

```sh
TOOL="$PWD/tools/dsh_workspace.py"
cd "$HOME/DSH-personal" || exit 1
python3 -m venv .venv-dsh
. .venv-dsh/bin/activate
python3 -m pip install cryptography==50.0.0
python3 -B "$TOOL" export selected documents.dshw
python3 -B "$TOOL" verify documents.dshw --against selected
python3 -B "$TOOL" restore documents.dshw recovered
python3 -B "$TOOL" verify documents.dshw --against recovered/files
```

- 只在本地可信终端输入确认词和独立长口令。不要使用账号密码或 API key。口令不会回显。加密包无法在口令丢失时恢复，请另行安全保管。原选区及恢复后的文件都是明文。
- 仅支持常见个人文档、图片和音视频，具体后缀见 [工具](../tools/dsh_workspace.py) 的 DOCUMENTS。后缀不能证明文件安全或不含密钥，处理前请人工审查。单批最多 1000 个文件、64 MiB 内容，超限请分批。拒绝隐藏目录、链接、特殊文件、危险或重复路径。空目录、时间戳、所有者、文件权限等元数据不迁移。
- 版本 1 使用随机盐、scrypt 派生密钥和 AES-256-GCM 认证加密，文件名、相对路径、摘要与内容一同加密。不解压外来 ZIP。导出完成前回读并比对原副本，需要支持硬链接的本地文件系统。恢复先验证版本、认证、路径及大小，再写到全新临时目录，核对每个 SHA-256 后才发布为 `files`。错误时清理暂存，不覆盖现有目标。突然断电可能留下临时副本，请保护本地磁盘。
- 若要验证手机上的最终复制结果，请将新文件夹中的文件另行复制回电脑的全新目录，以该目录再运行一次 `verify --against`。只核对指定的文件集合，不能证明私有会话或应用数据完整。

## 同签名升级前的只读检查

在仓库根目录打开另一个终端，将示例文件名换成 APK 的实际路径。

```sh
python3 -B tools/dsh_upgrade.py original.apk
python3 -B tools/dsh_upgrade.py original.apk candidate.apk
```

第一个命令仅核对 APK 文件 SHA-256。已下载的 APK 不一定就是手机当前安装的版本。第二个命令需要官方 Android SDK Build Tools 的 aapt2、apksigner 及 Java 在 PATH 内，核对两份 APK 签名、同一包名、相同签名证书、非调试 ARM64 包和递增的 versionCode。未知原包、不同签名、未经验证的证书轮换一律不放行。只做保守预检，不保证安装或兼容性。

原签名持有人应在自己的受保护环境核对公开证书指纹，保留加密的离线恢复副本。遵循 [签名配置](../app/build.gradle.kts) 的本地私有配置或受控签名服务。正式身份使用原包名并关闭预览后缀，禁止用一次性证书替代。签名密钥与密码不进入仓库、聊天、构建产物或日志。在隔离测试设备上安装对应的真实旧安装包，用虚拟数据建立会话、工作文件、停用规则和测试配置，覆盖安装候选版后复核记录、附件、权限、登录和规则，再决定能否发布。缺少原私钥时，新的长期密钥只能保证从新身份开始的后续签名一致，不能恢复原身份。

本分支只增补离线工具、测试和说明，不更改已安装的应用。可用 `python3 -B tools/test_dsh_transfer.py` 在临时目录验证备份往返、拒绝异常输入和失败回滚。未进行真机覆盖安装、系统文件选择器或真实用户数据测试。
