<!-- Modified by the independent DSH project. See MODIFICATIONS.md. -->
# DSH Stable 签名与更新

固定包名 `app.dsh.harness.stable`，0.3.13（31）仅做分支验证，未签发。新候选为 0.3.14（32），首个正式发行号锁定为 32。**只有 release/signer.sha256 中登记的当前证书才可签发稳定版。** 初始值 `UNCONFIGURED` 会阻止签发及发布。不要把未签名候选当作安装包。旧 0.3.11 和 0.3.12 预览证书不能用于此渠道。首次安装须保留旧应用，参见[数据保留指南](PRESERVE-DATA.md)。

## 一次性准备，由发行人完成

请使用发行人控制的私密电脑，开启磁盘加密。不要使用云端临时构建机。需要 JDK 21、Python 3.11+、Bash、Android SDK 平台 37.2 与 Build Tools 37.0.0。设置 ANDROID_HOME，运行下列命令时位于已核对的仓库根目录。不要开启终端录制、共享屏幕或命令跟踪。密码只在本地工具隐藏输入框中提供。

1. 若已有为此稳定身份专门保管的 PKCS12，请直接验证并继续使用，不要重新生成。仅在首次建立新身份时执行下列命令。密码用密码管理器产生的高强度独立随机值。把恢复信息和密钥分开保管。

```bash
umask 077
mkdir -p "$HOME/.dsh-signing"
key="$HOME/.dsh-signing/stable.p12"
test ! -e "$key" && keytool -genkeypair -storetype PKCS12 -keystore "$key" \
  -alias dsh-stable -keyalg RSA -keysize 4096 -validity 15000 -dname "CN=DSH Stable"
```

2. 将这个加密文件复制到发行人控制的独立、加密、离线介质。建议再保留一份异地副本。断开、重新连接介质后，从该备份恢复到受保护电脑上的**不同文件**，例如 `$HOME/.dsh-signing/restored.p12`。确认两个文件均只允许本人读写。不要把备份放在项目内、聊天附件或 CI 产物中。一次复制到同一块盘不能防止整盘丢失。
3. 运行恢复验证。工具分别用两份文件签署无代码测试包，再用官方 apksigner 检查签名和证书指纹。只输出可公开的 SHA-256。它能确认两份文件可用，无法识别它们是否真的来自不同物理介质。

```bash
copy="$HOME/.dsh-signing/restored.p12"
chmod 600 "$key" "$copy"
python3 -B tools/stable_release.py recover "$key" "$copy"
```

4. 用 `keytool -list -v -keystore "$key" -alias dsh-stable` 在本机独立核对 SHA-256。只将验证通过的 **64 位小写十六进制公开指纹** 写入 [release/signer.sha256](../release/signer.sha256)，该文件只允许一行指纹。把备份实测成功的日期单独记录在发行审核记录中。不得上传密钥文件、密码、私密恢复材料或终端截图。把公开指纹另外记录在可信的发行记录中。保护 main、工作流和签名校验文件的变更权限。审核首个身份和备份恢复情况后才合并。

## 每次更新

1. 保持原包名和证书，递增 `app/build.gradle.kts` 的 versionCode，更新 versionName 和 [发布说明](../release/notes.md)。先通过分支测试。禁止复用旧版本号和未发布完成的标签。版本名称使用三段数字。
2. 由有权限的维护者在 GitHub Actions 中手动运行 **Test unsigned stable ARM64**，选择已审核的 main。分支 push 运行仅供验证。CI 只有仓库读取权限，不接触私钥，不自动发布。它执行依赖及许可检查、JS 与引擎测试、合成签名验证、Android 单元测试、Release 构建和 APK 核验。七个 ARM64 运行库从固定 SHA-256 及证书的 0.3.12 版本提取。原生输入发生变化时需按 [原生构建文档](../native/README.md) 重建、审核并更新固定值。
3. 在联网发布机使用干净的 main 检出和已授权的 GitHub CLI（支持 `gh api --slurp`）。将 RUN 设置为本次成功运行的数字 ID。下面命令要求全新的工作目录。它检查当前 main、工作流身份、完整历史稳定标签、既有已发布 APK 的实际签名及版本号，并验证下载的候选摘要。

```bash
work="$HOME/DSH-candidates/$RUN"
mkdir -p "$HOME/DSH-candidates"
python3 -B tools/publish_stable.py prepare "$RUN" "$work"
```

4. 将候选目录复制到受控签名机的本机私有目录（文件系统需支持硬链接），在相同提交的干净检出中执行以下操作。签名机可离线。从联网发布机的 prepare 终端独立记录 APK 的 64 位 SHA-256 和提交号。不要从传输过来的候选目录读取核对值。核实源代码、提交号及证书。确认本次恢复副本来自真实备份。不要从候选目录执行代码。

```bash
read -r -p '输入 prepare 终端显示的 APK SHA-256 值 ' digest
python3 -B tools/stable_release.py sign "$key" "$copy" "$work" --sha256 "$digest"
```

5. 在独立 ARM64 测试设备安装上一个稳定版，使用虚拟文件、测试会话和停用的规则验证覆盖安装后数据仍在。首次发行需验证与两款历史包并存。检查登录回调、快捷方式、工作目录、模型授权、更新入口。不要用真实用户数据做测试。将**已签名 APK**复制回联网机，密钥和恢复副本始终留在发行人处。
6. 对已审核的签名包运行下列发布命令。仅在准备正式公开时输入完整标签确认。工具重新下载经过核验的 CI 产物，逐项比对签名前后的 APK 内容，校验 16 KB 对齐、签名和历史版本。上传草稿后核对全部 GitHub 摘要并再次检查 main。通过后正式发布，回读标签和所有资产。若遇到网络中断，先核对草稿、标签、下载摘要与发布状态，不自动重试写入或覆盖资产。

```bash
python3 -B tools/publish_stable.py publish "$RUN" "$work/DSH-Stable-0.3.14-arm64.apk"
```

发布包含 APK、SHA-256、公开证书指纹、第三方声明和 update.json。稳定版读取本仓库 latest Release 的更新清单。新的稳定包必须有相同包名、更高版本号、相同当前证书和匹配的文件摘要。安装仍由 Android 和用户确认。正式版本名变化时同步调整上述文件名。

## 恢复与停发条件

- 主设备损坏时，在干净设备上从独立备份恢复。按上面的恢复步骤验证两个副本及外部保存的指纹，再签发。如果缺少匹配的可用密钥、怀疑泄露或指纹不一致，停止发行并调查。不能用新生成的证书伪装成旧身份。
- CI Secrets 不承担灾难恢复。当前流程不要求把签名材料交给 GitHub。若将来改用托管签名，必须先审核独立恢复机制和最小授权、环境审批与审计。不要在公共流水线中注入私钥。
- 本分支没有修改既有安装。0.3.11 安全优化预览签名已经按旧工作流删除，无法用此新证书覆盖旧安装。新身份只能从首个正式签名的稳定版本开始保持更新连续性。
