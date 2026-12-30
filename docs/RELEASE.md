<!-- Modified by the independent DSH project. See MODIFICATIONS.md. -->
# 实验渠道与长期密钥

DSH Experimental 固定为 app.dsh.harness.experimental，首个 versionCode 为 33。保留旧版和稳定应用。独立密钥别名为 dsh-experimental，禁止复用稳定密钥。两个发行人登记处各自保留证书公开指纹和离线恢复记录。新建证书无法恢复丢失的旧签名。

1. 在自己掌控的设备上独立生成和保管实验密钥。保留加密的 PKCS12 外部备份并从独立介质恢复到私有目录。口令只在本机交互输入。使用 [Termux 助手](https://github.com/wangyuko/dsh/blob/tools/termux-owner/docs/TERMUX-SIGNING.md)，或在离线 Linux 电脑用 JDK 21 和 Android SDK 37.0.0、platforms/android-37.2 运行下列 recover 命令。不要使用 CI、公共电脑、聊天、临时云盘或源码目录保管密钥。确认恢复成功且证书与稳定版不同后，仅将公开的 64 位小写 SHA-256 登记至 release/experimental-signer.sha256。登记后不得换签。
2. 复核 release/experimental 分支提交、真实测试结果和 GitHub 操作权限。只读候选工作流仅由此分支的源码推送触发，排除单独更新清单的提交。稳定渠道仍须从 main 手动构建。维护者应保护两个分支并检查工作流变更。未登记前的产物不得复用。
3. 在干净的已审核提交上，使用已认证的 GitHub CLI 和 prepare 获取与当前分支 HEAD 一致的成功运行。将输出的提交、运行编号及 APK SHA-256 独立记下。将候选目录带到离线设备，复核摘要、证书和版本后签名。在线端只收取签名后的 APK，不接触密钥。publish 会重新获取原始候选、比对载荷和历史 APK，人工输入准确标签后创建草稿，核对内容再作为非 latest 的预发行发布并回下载。发生异常先检查现有草稿、标签和下载，不要直接重复操作。

```sh
python3 -B tools/experimental_release.py recover ~/.dsh-signing/experimental.p12 ~/.dsh-signing/experimental-restored.p12
python3 -B tools/publish_experimental.py prepare RUN_ID ../prepared
python3 -B tools/experimental_release.py sign ~/.dsh-signing/experimental.p12 ~/.dsh-signing/experimental-restored.p12 ../prepared --sha256 APK_SHA256
python3 -B tools/publish_experimental.py publish RUN_ID ../prepared/DSH-Experimental-0.3.15-arm64.apk
```

4. 首次及每次发布后，核对该标签的 update.json 与实际下载、摘要、证书和包名。按原字节复制至本分支 update/experimental.json，运行 python3 tools/check-distribution.py 并单独提交该文件。确认 GitHub raw 上的内容一致。客户端只读取此路径。正式发布前无清单，不会跟随稳定渠道。
5. 签名环境丢失后只可用独立备份恢复并重新核验证书。若无法恢复，停止发布并保留现有安装，不能用新证书覆盖。升级前应单独备份能合法导出的工作文件。模拟器脚本 tools/test_experimental_emulator.sh 仅测试合成身份和合成数据，不能替代 ARM64 实机验收。
