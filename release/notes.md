# DSH Stable 0.3.14

Android 10 及以上，ARM64。使用独立身份 app.dsh.harness.stable。首次安装请保留旧版，旧版私有记录不会自动迁移。参见[数据保留指南](https://github.com/wangyuko/dsh/blob/main/docs/PRESERVE-DATA.md)。

- 更新至 DeepSeek Harness 0.4.0-rc.2，保留 Android 及 SSH 新建文本的私有权限，数据库缺少迁移路径时停止打开并保留原库。
- 协作审批完成时复核授权与任务，内核升级后暂停的插件仍需手动恢复。
- 独立的登录回调、文件提供方和桌面快捷方式。
- 更新前核对包名、当前签名证书、版本号和文件摘要。
- 保留 0.3.12 的安全加固及已知限制。SSH 兼容库仍有未修复的上游公告，建议暂缓使用 SSH 私钥。
