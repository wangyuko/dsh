<!-- Modified by the independent DSH project. See MODIFICATIONS.md. -->
# DSH 独立发布流程

首次提交仅分发源码。应用 ID 为 `app.dsh.harness`，与上游及早期本地测试包不同。请单独安装，不支持覆盖升级。切换前先备份需要的用户数据。

## 0.3.12 预览版

本次只分发独立包名的预览版。详见 [版本说明](PREVIEW-0.3.12.md)。使用 -Pdsh.preview=true 构建 release 变体。对 security/review-0.3.12 的推送运行候选工作流，含测试、经过校验的原生库、未签名候选包。合并后在 main 上手动运行 Publish verified preview 并指定候选运行编号，或由维护者从 main 建立 release/preview-0.3.12-<候选运行编号> 分支。发布工作流检查成功记录、合并父提交和目录树，再签名并预发布。不得为同一个身份重复生成不同签名。正式包仍应使用下文的持久离线签名和独立备份。

## 构建与签名

1. 按 [README](../README.md) 准备原生库与引擎，执行测试和 `python3 tools/check-distribution.py`。核对 [修改记录](../MODIFICATIONS.md)、[组件声明](../THIRD_PARTY.md) 和 APK 实际携带的依赖、资源及对应许可。
2. 设置应用版本号与递增的 versionCode。将独立发行密钥妥善备份，在用户私有 Gradle 配置或受保护的 CI 中设置 `dsh.signing.storeFile`、`dsh.signing.storePassword`、`dsh.signing.keyAlias` 和 `dsh.signing.keyPassword`。密钥、密码与本地配置不得提交。缺少发行密钥时生成未签名包，不得公开分发调试包或未签名包。
3. 将下面的 OWNER 替换为实际仓库所有者。默认关闭更新。只有公开仓库具备可访问的更新清单时，才配置 `dsh.releaseRepo`。在真机上检查首次启动、授权、快捷方式、插件和更新行为。

```bash
./gradlew :app:assembleRelease -Pdsh.releaseRepo=OWNER/DSH
apk=app/build/outputs/apk/release/app-release.apk
apksigner verify --verbose --print-certs "$apk"
sha256sum "$apk"
```

## 更新清单

核对证书与独立保存的发行证书指纹一致。准备中英文说明，将预期证书 SHA-256 放入环境变量 `SIGNER_SHA256`，执行以下命令。

```bash
python3 tools/make-update-manifest.py "$apk" --repo OWNER/DSH \
  --expect-signer "${SIGNER_SHA256:?missing signer fingerprint}" \
  --notes-zh notes-zh.md --notes-en notes-en.md -o update.json
```

在本仓库创建与版本匹配的 `v<versionName>` Release，附上同名 APK、校验值、许可声明和 `update.json`。确认下载地址、签名、应用 ID 和校验值无误后，再将清单同步至 main 分支的 `update/latest.json`。原生库的可选发布需另外明确配置 `GH_REPO=OWNER/DSH`，详见 [原生构建说明](../native/README.md)。
