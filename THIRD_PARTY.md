# 组件与许可

本仓库以 [Apache 2.0](LICENSE) 分发 DSH-Android 派生部分。带有独立许可的代码继续适用各自条款。根目录 [NOTICE](NOTICE) 和 [修改记录](MODIFICATIONS.md) 说明了来源与变更。

| 组件 | 来源和用途 | 许可与声明 |
| --- | --- | --- |
| DSH-Android | [jackwener 和原贡献者](https://github.com/jackwener/DSH-Android/tree/41f35c61812f0c7e3669cdaecae41321d60bbd04) 的 Android 客户端及构建工具 | [Apache 2.0](LICENSE)，各包另有声明的按包处理 |
| Android JavaScript 包 | [配置包和插件](js/packages/) 沿用原项目各自的 MIT 声明 | [MIT](app/src/main/assets/licenses/Android-plugins-MIT.txt) |
| DeepSeek Harness | [上游实验版本](https://github.com/deepseek-ai/deepseek-harness/tree/dsh-v0.4.1-alpha.1)，通过 npm 安装并在构建时应用补丁 | [MIT](app/src/main/assets/licenses/DeepSeek-Harness-MIT.txt) · [原始第三方说明](app/src/main/assets/licenses/DeepSeek-Harness-THIRD-PARTY.md) |
| dsh-llm-service-lite | [snnh](https://github.com/snnh/dsh-llm-service-lite)，第三方模型适配器 | [原始 MIT 许可及署名](js/packages/llm-service-lite/LICENSE) |
| Node.js 24.24.0 | [Node.js](https://nodejs.org/) 及其依赖，构建参考 [Termux](https://github.com/termux/termux-packages) 与 [nodejs-mobile](https://github.com/nodejs-mobile/nodejs-mobile) | [Node 许可汇编](app/src/main/assets/licenses/Node.js.txt) |
| 原生插件 | 终端与文件锁模块 | [node-pty](app/src/main/assets/licenses/node-pty.txt) · [node-addon-api](app/src/main/assets/licenses/node-addon-api.txt) · [node-addon-system](app/src/main/assets/licenses/node-addon-system.txt) |
| pnpm | [pnpm](https://github.com/pnpm/pnpm) 插件包管理器 | [MIT](app/src/main/assets/licenses/pnpm.txt) |
| Shizuku | [RikkaApps](https://github.com/RikkaApps/Shizuku)，可选的 Android 权限工具 | [Apache 2.0](app/src/main/assets/licenses/Shizuku.txt) |
| ripgrep | [BurntSushi](https://github.com/BurntSushi/ripgrep/tree/16.0.0)，文件检索 | [MIT](app/src/main/assets/licenses/ripgrep-MIT.txt) |
| magpie | [yetone](https://github.com/yetone/magpie)，模型提供商配置的参考 | [MIT](app/src/main/assets/licenses/magpie-MIT.txt) |

远程连接还使用 Apache MINA SSHD（Apache 2.0）及 EdDSA-Java（CC0）。完整依赖版本请查看 [Gradle 目录](gradle/libs.versions.toml)、[Android 模块](app/build.gradle.kts) 和 [npm 锁文件](js/engine/package-lock.json)。上游第三方说明覆盖上游工作区，文中的相对链接基于其源码树，具体打包范围以实际构建结果为准。

此清单用于源码分发。重新分发 APK、原生库或引擎包时，应另行核对该版本实际打入的依赖、字体、资源与许可证，随附适用的声明。构建脚本会把本项目收录的声明作为 Android assets 一同打包。

### 0.3.12 依赖调整

- MCP TypeScript SDK client、core、server 2.3.0 的[许可与过渡说明](app/src/main/assets/licenses/MCP-SDK.txt)。
- tar 8.2.3 的 [Blue Oak Model License](app/src/main/assets/licenses/node-tar.md)。
- fflate 0.8.4 的 [MIT 许可](app/src/main/assets/licenses/fflate.txt)。
- ARM64 运行库来自本仓库已发布的 0.3.11 预览构建，来源和校验值见 tools/preview-native.sh。Node 和原生扩展的许可仍适用。
