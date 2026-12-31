# 用 Android Termux 保管 DSH 的长期签名

仅在自己控制、系统可信、开启锁屏及设备加密的手机上操作。这个助手不会生成密钥、上传文件或发布版本。GitHub 只需要证书的公开 SHA-256。绝对不要发送口令、私钥、备份文件、终端录屏或包含秘密的截图。

**先保留已安装的 0.3.11。** 旧预览签名的私钥已经丢失，新包将独立安装。新身份无法自动取得旧应用的聊天、配置或 Android Keystore 凭据。不要卸载或清除数据。

## 已有 stable.p12 时升级旧助手

在 f42c2a8 遇到 os.link 报错时，保留原密钥和所有现存备份。无需重新生成密钥。下面的命令只从官方仓库取出工具副本，不合并分支，不改写原脚本。已签出的版本不符合下列摘要时请停止并核实版本。

```sh
umask 077
store="$HOME/.dsh-signing"
channel=stable
repo="$HOME/dsh-owner"
helper=$(mktemp "$HOME/dsh-owner-fixed.XXXXXXXX") &&
git -C "$repo" fetch https://github.com/wangyuko/dsh.git refs/heads/tools/termux-owner &&
git -C "$repo" show FETCH_HEAD:tools/termux_owner.py > "$helper" &&
printf '%s  %s\n' '403348412ffb7836391a4800fafd4adbd7d14af09c756d5ae75fe60ec82779af' "$helper" | sha256sum -c - &&
printf 'Verified helper %s\n' "$helper"
```

仅在出现 OK 和 Verified helper 后，在同一终端继续。重新打开终端后须重新指定并核对 helper 文件。

- 若已有用 age -p 直接加密的备份，保留它并直接按下文验证离线副本。不要覆盖或重复创建。原文件名可以不同。
- 若还没有任何备份，运行 `python3 -I "$helper" backup stable`。新文件只会写入 `~/.dsh-signing/stable.age`，口令仅按本机提示输入。请勿留空或复用已披露的口令。
- 从独立介质实际取回的备份请存入私有目录，建议文件名为 stable-returned.age。若已有此文件，使用未占用的新名字并相应更新 returned 变量。恢复成功后独立核对公开证书指纹。切勿上传任何密钥、口令、备份或终端截图。
- 备份与签名输出现在均以 0600 权限排他创建，写入后同步并回读核对 SHA-256。发生可捕获异常或 Ctrl+C 时只清理本次创建且文件身份仍一致的输出。突然断电或被系统强制终止可能留下不完整文件。不要仅凭文件存在就认定成功，请保留原件并单独验证。不要在操作中切换目录、替换文件或同时运行多个助手。

## 只需先准备一个渠道

建议先完成 stable，稍后单独为 experimental 重复。已存在的密钥不要覆盖。如果曾在聊天或其他地方暴露过口令，停用该口令。如不确定密钥库是否用过已披露的口令，请保留现有文件，在本地查明并妥善处理前暂停正式登记和签名。若已有发行历史，必须先核对历史证书，不能擅自换钥。

从 [Termux 官方发行渠道](https://github.com/termux/termux-app#installation) 安装。关闭会话录制、键盘云同步和调试跟踪。确认手机时间正确。只在 Termux 私有 HOME 操作，不在共享存储、Git 仓库或云同步目录中保管密钥。

```sh
pkg update
pkg install python git openjdk-21 apksigner aapt aapt2 openssl-tool age
umask 077
mkdir -p "$HOME/.dsh-signing"
chmod 700 "$HOME/.dsh-signing"
cd "$HOME"
git clone --single-branch --branch tools/termux-owner https://github.com/wangyuko/dsh.git dsh-owner
git -C dsh-owner rev-parse HEAD
sha256sum dsh-owner/tools/termux_owner.py
```

核对以上提交和脚本摘要，查看源码后再运行，不要直接执行网上下载的命令流。重复操作使用已核对的副本。可以先将手机断网。下方各段使用同一个终端窗口。

```sh
channel=stable
store="$HOME/.dsh-signing"
helper="$HOME/dsh-owner/tools/termux_owner.py"
key="$store/$channel.p12"
```

稳定渠道使用 stable.p12 和别名 dsh-stable。实验渠道须另设 channel=experimental，重新执行以上变量赋值，对应 experimental.p12 和 dsh-experimental。使用不同口令。以下命令只在密钥尚不存在时创建，已有合格密钥直接跳过。不要把口令放入命令行、环境变量或脚本。

```sh
if [ ! -e "$key" ]; then
  keytool -genkeypair -storetype PKCS12 -keystore "$key" -alias "dsh-$channel" \
    -keyalg RSA -keysize 4096 -validity 15000 -dname "CN=DSH $channel"
fi
chmod 600 "$key"
python3 -I "$helper" backup "$channel"
```

age 会要求输入另一条强口令，请用独立的随机长口令，勿留空。助手仅在私有目录生成加密的 stable.age 或 experimental.age，已有文件时停止。将两条口令妥善保存于自己可独立恢复的密码管理器或离线保管处，与密钥介质分开。不要把唯一的密钥和口令都留在同一手机。

## 验证离线副本

1. 将 **仅有 .age 后缀的加密文件** 复制到自己控制的离线 U 盘或其他独立介质，最好另存第二份。不要复制 .p12 到共享目录。可通过系统“文件”应用的 Termux 文档提供器操作。若系统不支持，可先用 termux-setup-storage 授权并仅将加密文件暂放在未同步的本机目录，完成复制后清理该中间副本并收回权限。
2. 弹出并重新接入介质，实际从介质把文件复制回 Termux 私有目录，命名为 stable-returned.age 或 experimental-returned.age。不要直接复制同一手机的原件。下面的 RESTORED 确认只在已完成上述步骤后输入。程序不能自行证明介质归属和存放地点。

```sh
returned="$store/$channel-returned.age"
chmod 600 "$returned"
python3 -I "$helper" recover "$channel" "$returned"
```

3. 按本地提示解密备份，输入密钥库口令。程序用恢复的密钥生成并验证临时证书请求，比较恢复前后的密钥库、签名公钥和证书，拒绝已知旧证书、渠道间重复和本地记录不一致。私有临时目录正常退出时自动清理。仅当看到 Recovered public certificate SHA-256、渠道和 64 位摘要才算成功。请独立保存该公开值。可以向维护者提供渠道、**这一个公开值** 和已从独立介质验证恢复的确认。无需发送其他文件或信息。
4. 设备丢失后，在新设备重新安装工具并核实脚本。取回加密文件，在新的空白私有目录中用 age -d -o 解密到原渠道的 .p12，设置 600 权限，再运行 recover。与历史公开证书和已安装 APK 比对。若丢失备份或口令、证书不一致或恢复失败，停止签发。不要替换历史登记。

## 等候新候选后再签

当前未登记密钥的候选仅供验证，不可签发。必须先完成上述独立恢复验证，并由维护者核对两个渠道和历史发布的公开证书。稳定版登记 release/signer.sha256 后，在审核过的 main 手动启动全新工作流。实验版登记 release/experimental-signer.sha256 后，在 release/experimental 的确切提交通过独立工作流。两个身份永远不得共用一把密钥。

联网准备端使用该提交的 tools/publish_stable.py 或 tools/publish_experimental.py 的 prepare，验证 GitHub 工作流、来源、历史、证书、候选包和元数据，得到一个 prepared 目录，包括 approval.txt、candidate.apk、candidate.commit、candidate.sha256、notices.zip。可以由维护者或另一台受信任的 Linux 电脑使用 GitHub CLI、Python 3.11+ 和 Android SDK 完成。准备和发布均不需要手机上的私钥或口令。不要在持钥手机上运行未经审核的项目代码。不要把从 Actions 解压的普通 ZIP 当作经过 prepare 授权的目录。

在手机的私有 HOME 放置复核过的 Git 源码检出 dsh-reviewed 和完整 prepared 目录。独立比对 GitHub 运行编号、提交、APK 的 SHA-256 和登记的公开指纹。下方大写参数必须替换为实际已核实的公开值。检查摘要后可断网。

```sh
chmod 700 "$HOME/prepared"
sha256sum "$HOME/prepared/candidate.apk"
git -C "$HOME/dsh-reviewed" rev-parse HEAD
python3 -I "$helper" sign "$channel" "$returned" "$HOME/dsh-reviewed" "$HOME/prepared" \
  --commit COMMIT_40_HEX --run RUN_ID --sha256 UNSIGNED_APK_SHA256
```

签名时再次验证备份，确认渠道和输出文件名后才对已固定的副本签名。Android 端检查包名、ABI、递增版本收据、16 KB 对齐、v1/v2/v3 签名和签名前后完整载荷。只将输出的已签 APK 和公开摘要交给联网准备端。发布前由 publish 重新下载对应受测候选，与签名后包的载荷和历史版本比较，并要求人工确认。手机助手不会联网核验 GitHub 权限或鉴别伪造的本地收据，独立核对和联网复验不可省略。

## 验证范围

- 静态核对 Termux 官方 aarch64 Python 3.14.11 的 pyconfig.h、libpython 和 termios 模块。该构建关闭了 HAVE_LINK，保留 O_CREAT、O_EXCL、fsync、fstat、lstat、getuid、geteuid 与终端回显控制。新助手移除了硬链接依赖，使用流式 SHA-256。无法验证文件属主、私有权限或密码回显控制时会停止。
- 在 Linux 上显式移除 os.link、os.getuid 和 hashlib.file_digest 后，完成两个渠道的交互式合成测试及直接 age -p 备份恢复。tools/test_termux_output.py 另测权限、软链接、重复写入、损坏、同步失败、中断和同名文件替换。

- 核对 Termux 官方 aarch64 软件包清单和 .deb 内容，aapt 16.0.0.4-4 提供 zipalign 并支持 -P 16。aapt2 单独安装。apksigner 37.0.0 的 JAR 与 Google Build Tools 37.0.0 文件一致，SHA-256 为 2defad215d7ff52968a409cde528cdaef7918b115e276b8e3378ca7a178e4180。若镜像版本不同，先核对实际来源、功能和版本。
- Linux 上通过交互式伪终端运行 tools/test_termux_owner.py。测试只在临时目录生成两套两天有效的虚拟密钥，使用独立的 org.example.testfixture 应用身份。仅使用合成 APK，模拟备份、损坏、拒绝覆盖、证书请求、错误凭据元数据、签名和验签。运行测试需 Linux、Python 3.11+、pexpect、age、OpenSSL、JDK 21、ANDROID_HOME 下的 Android 37.2 平台，且 PATH 中含 Build Tools 37.0.0 和 JDK 工具。
- 本次主机使用 Linux age 1.2.1。未实际在 Android Termux 运行其 ARM64 二进制、age 1.4.0 或操作 USB 介质。未接触正式密钥、正式签名或真实用户数据。合成测试无法代替持有人亲自验证可恢复性。
