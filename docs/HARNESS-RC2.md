# DSH 0.3.14（32）内核升级与安全复核

审查日期为 2026-12-30。基线为 [b9de003](https://github.com/wangyuko/dsh/commit/b9de003b505450837b737f4212f9ad0aac36ab0c)，安装身份保持 `app.dsh.harness.stable`。0.3.13（31）曾作为未签名分支候选，未发行。

## 来源与变更

- [npm 官方包](https://www.npmjs.com/package/@deepseek-ai/dsh/v/0.4.0-rc.2) 的 latest 和 next 指向 0.4.0-rc.2，发布时间为 2026-12-29 11:51 UTC。另一个 alpha 标签指向 0.4.1-alpha.1，此次不切换到实验渠道。rc.2 仍是上游候选版。
- [上游标签对应提交 29eacede](https://github.com/deepseek-ai/deepseek-harness/commit/29eacede0b60be1d4943f53ab40854d55a207ffd) · [rc.1 到 rc.2 的完整差异](https://github.com/deepseek-ai/deepseek-harness/compare/dsh-v0.4.0-rc.1...dsh-v0.4.0-rc.2) · [官方文件权限升级指南](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.4.0-rc.2/docs/upgrade-guide/v0.4.0-rc.2/new-text-file-permissions/guide.zh.md)。上游还调整了 Web 端布局和对话分支按钮。Android 使用自己的 Compose 界面。
- 实际分发采用 npm 产物。CLI 的 registry 元数据未提供 gitHead，客户端模块带有构建标记 327753d，不能据此证明 npm 产物可从该标签逐字节复现。保留 npm 注册表签名验证、锁文件 SHA-512 及实际产物对照。MIT 许可及上游第三方声明与 APK 许可副本逐字节相同。
- 锁文件中 382 项 Harness 依赖升至同一版本，保留其余 353 项及原有安全覆盖。对比前后裁剪目录中的 1060 个 Harness JS 文件，统一版本字符串后，差异集中在文件操作、执行主机内嵌副本和客户端构建标记。未发现本次 SDK、模型、子任务协议或 JSONL 格式变更。设备引擎继续使用 Node.js 24.24.0，满足上游版本范围。
- 复查 `native/build.sh` 实际读取的 node-pty、node-addon-api、node-addon-system 三项版本与完整性值均未变化。原生构建脚本及其余输入未变。更新 `tools/stable-native.sh` 对整份锁文件和原生源树的校验值，沿用原先按 SHA-256 及签名验证的七个 ARM64 库。未重新编译 libnode。APK 验收检查引擎内外版本、嵌套包、权限补丁、守卫和插件启动代码、原生 ABI 与 16 KB 对齐。

## 风险与改动

| 优先级 | 可达入口及影响 | 处理与验证 |
|---|---|---|
| 高 | 模型或插件经 write、apply_patch 或执行主机新建文本时，rc.2 默认申请 0644。在其他用户可进入的目录，常见掩码可能允许读取。 | `js/patches/27-private-text-files.patch` 同时覆盖两份实现。POSIX 新建文本申请 0600，尊重更严格掩码，省去额外的 stat 和权限恢复操作。保留替换时的原权限、并发创建保护及同步。SSH 启动脚本限制组和其他用户权限，校验实例和环境名称。测试覆盖宽松及严格掩码、二进制、重复创建、原权限和远端启动。共享存储、ACL、第三方插件自行写入及远端自行调整掩码仍受宿主控制。 |
| 高 | 旧版在引擎版本变化时会重新选中被安全模式暂停的第三方插件。插件在应用权限下运行。 | `js/packages/plugin-extensions/boot.js` 保留暂停状态，清理仍被选中的暂停项。用户可通过扩展页明确恢复。测试覆盖旧状态、清单不一致、恢复及按构建统计的崩溃保护。 |
| 高 | 显式协作模型在审批等待期间可能被撤销、目标或任务改变。 | `js/packages/plugin-guard/index.js` 在审批后复核模型、任务、会话与只读权限，继续拒绝后台、嵌套、无审批通道及未授权目标。明确授权的模型仍会收到任务内容，请先脱敏。提示中的第三方文本可能诱发误操作，继续保留工具层审批。 |
| 高 | 旧 Room 配置遇到未支持的早期版本或降级时允许清空数据库。 | `DatabaseModule` 移除破坏性回退，保留 v2 至 v7 的原地迁移。缺少迁移时拒绝打开，保留原文件。用 SQLite 测试旧版本及未来版本的哨兵数据。没有引入跨安装身份读取。 |
| 持续关注 | 旧版 SSH 兼容依赖 net.i2p.crypto:eddsa 0.3.0 仍匹配 [GHSA-p53j-g8pw-4w5f](https://github.com/advisories/GHSA-p53j-g8pw-4w5f)。 | 复核 OSV 和 Maven Central，该坐标未有更高发行版。优先本地工作区，暂缓在手机上使用 SSH 私钥。替换提供程序仍需 Android 版本和主机兼容性验证。未改 Gradle 依赖选择。 |

[0.3.12 复审](SECURITY-REVIEW-0.3.12.md) 中的跨源凭据、外部分享、日志、敏感设备权限及后台规则限制继续保留。npm 审计无已知问题不代表所有第三方组件或运行环境都安全。

## 可复核测试和交接

- 本地执行 `npm audit --omit=dev` 及 `npm audit signatures --omit=dev`，生产安装 663 项注册表签名通过，77 项有可验证的附加证明。独立执行签名与模拟发布 10 项、迁移工具 14 项。签名测试只用合成证书。
- `js/test/host-e2e.mjs` 的 A/C/F 通过实际 Android 引擎入口和回环服务测试。将环境变量 E2E_PREVIOUS_ENGINE_DIR 指向从可信基线构建的旧引擎根目录，F 阶段先在旧引擎创建合成会话，再用新引擎恢复并续聊，核对前一轮消息、设置和测试文件。未指定时回归当前版本重启。无真实用户记录及付费 API 调用。
- [分支 CI 与未签名候选](https://github.com/wangyuko/dsh/actions/workflows/stable-candidate.yml?query=branch%3Arelease%2Fstable-signing) 以对应提交的日志和摘要为准。Android 10 x86_64 模拟器上的合成安装测试不能替代 ARM64 实机的 DSH、Shizuku、厂商系统、真实账号或付费模型验证。
- 现有 0.3.11 安全优化预览版的私钥已删除。请保留旧安装及其存储。首次稳定安装无法读取旧应用的私有数据，见[数据保留指南](PRESERVE-DATA.md)。
- 正式发行须由持有人在可信设备上验证加密离线备份，登记公开指纹，审核并重新测试后才可合并。之后从 main 手动运行全新候选，核实来源及独立摘要，离线签名，并在 ARM64 设备检查安装、升级和数据保留。详见[签名与发布](RELEASE.md)。分支产物不能用来正式发布。
