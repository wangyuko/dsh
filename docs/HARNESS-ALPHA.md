# DSH Experimental 0.3.15 (33) 复核记录

基线为 [稳定候选 43431bee](https://github.com/wangyuko/dsh/tree/43431bee2fd822b67300f53b59d92e2cd29f3dc8)。截至 2026-12-30 UTC，[npm](https://registry.npmjs.org/@deepseek-ai%2fdsh) 的 alpha 指向 0.4.1-alpha.1，latest 和 next 指向 0.4.0-rc.2。[官方标签](https://github.com/deepseek-ai/deepseek-harness/tree/c66d0951286d8351e85186dc50d660ae2703ba4c) 与 CLI 版本一致。npm 元数据没有 gitHead，不能断言已从 Git 逐字节重建 npm 发布物。

[上游差异](https://github.com/deepseek-ai/deepseek-harness/compare/29eacede0b60be1d4943f53ab40854d55a207ffd...c66d0951286d8351e85186dc50d660ae2703ba4c) 涉及 3996 个文件。[17 项迁移说明](https://github.com/deepseek-ai/deepseek-harness/tree/c66d0951286d8351e85186dc50d660ae2703ba4c/docs/upgrade-guide/v0.4.1-alpha.1) 覆盖账户、文件、权限、会话模式、Cordis、工具和生命周期。以下按 Android 实际可达路径复核，未逐行审计所有第三方代码。

| 范围 | 检查及处理 | 剩余风险 |
| --- | --- | --- |
| 高，文件创建 | js/patches/27 在本地和执行宿主对新文件采用 createMode 与 0700 的交集，再应用 umask。保留已有文件模式、独占创建及版本守卫。js/test/private-file-mode.test.mjs 覆盖二进制、执行位、失效守卫和旧接口拒绝 | 外部 SSH 主机使用自己的内核和权限。旧插件须传入 options.createMode 和 options.expected。不得自动丢弃写入守卫重试 |
| 高，审批与多模型 | js/packages/bundle-android/cordis.patch.yml 保持 android 的 ask、plugin-guard 和父任务路由限制。未引入桌面 Auto 审核插件。保留 plugin-device 的设备审批和子代理拒绝策略。检查插件未依赖旧 recompose、isBailed 和被删除的凭据接口 | Android shell 没有第二层桌面沙箱。运行第三方插件仍属高信任操作，需人工核对来源。Cordis 的 false 现在会中止 bail 或 serial 事件 |
| 高，凭据及传输 | plugin-account 使用登录、状态、资料、余额与退出接口。保留补丁 26 的模型密钥与源隔离、补丁 23 的工具历史处理。测试仅用回环模拟服务及虚构密钥 | 未验证真实登录、外部模型、第三方 MCP、ADB 或 Shizuku 设备授权。不要将含凭据的工作区发送给额外评审模型 |
| 中，会话和工具 | 补丁 04 适配拆分后的 bash-local。真实引擎入口在 Linux 上从 rc.2 测试目录切换至 alpha.1，A/C/F 共 52 项通过。未变更 Room schema、迁移或插件暂停逻辑 | 共用合成目录验证格式兼容。不同包名的 Android 私有数据不会跨应用迁移。旧插件的会话预设、消息投影和自动化需单独验证 |
| 高，发布 | app/build.gradle.kts、UpdateManifest.kt 和 tools/check-experimental.sh 固定包、渠道、快捷方式及回调。仅接受专用下载 URL。发布前重验已登记证书、历史版本和实包 | 未配置正式证书，当前候选不可安装。旧 0.3.11 预览签名丢失。请保留旧版 |
| 供应链 | npm 锁定来源和 SHA-512，666 件生产安装包签名通过，80 件有证明，审计未报告已知漏洞。MIT 许可和第三方通知同步。Node 24.24.0 满足 ^24.22.3，node-pty、node-addon-api 与 node-addon-system 版本和完整性值未变，继续逐项验证原生输入和 0.3.12 原生来源 | 复用已校验的 ARM64 库。Android 依赖未升级，继承 [稳定复核](HARNESS-RC2.md) 的残余风险。npm 审计不覆盖所有原生库或运行期插件 |

每个候选的实际结果以 [只读 CI](https://github.com/wangyuko/dsh/actions/workflows/experimental-candidate.yml) 和对应提交为准。手机操作及更新流程见 [发布说明](RELEASE.md)。
