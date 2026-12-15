# 优化验证记录

[文档索引](../README.md) · [离线检查](validation/README.md)

实际 tmux 集成采用本机源码的副本，不联网安装；collector 都被 stub：

| 插件 | 被检查的 revision |
| --- | --- |
| Catppuccin tmux | `b2f219c00609ea1772bcfbdae0697807184743e4`（2.1.3） |
| tmux-cpu | `bcb110d754ab2417de824c464730c412a3eb2769` |
| tmux-battery | `43832651ede43f54dcf0588727c1957fe648d57d` |
| TPM | `e261deb` |

## 保留边界与兼容性决定

- 未 apply 到真实 HOME，未执行真实更新器/killer，也未 bootstrap 编辑器或联网；
  native terminal parser 不等于 GUI 体验或字体渲染验证。
- `frg` 仍不提供可靠 colon 文件名导航；危险非数字行字段被拒绝，但完整 NUL/结构化
  协议属于另外的功能改造。
- executable stat 不是密码学内容 hash，也不识别保持不变的 shim 后端；这里的 Docker/
  kubectl 解析为实际本机二进制。锁文件保留是正确的稳定 inode 协议，不是泄漏。
- Fish conf.d 的非交互 aliases 边界与 alternate-XDG Fisher 迁移保持既有行为；所有测试
  必须同时隔离 HOME/XDG，不能只设 alternate XDG。
- `uv_resync`（Zsh 目标 HOME、Fish 目标项目目录）当前在两个 shell 中都以注释模板
  保留、**未启用**；对应测试只校验模板存在，启用后会自动恢复行为断言。将来若启用，
  它仍是主动调用的破坏性操作，不是无损同步。
- `bak` 保留 shell 原有命名与覆盖策略，不保证并发同一时间戳备份的事务性。
- symlink 模板使用 HOME；指定另一个 destination 而不隔离 HOME
  不构成安全 apply 沙箱。常规 HOME 部署契约没有改变。
- 浮动 mise/plugin 选择保留；本次验证覆盖所列本机版本，不保证所有历史或未来版本。
- **没有测量真实 shell 全链路启动时间，不声明整体提速百分比。** 可证明的性能收益是
  generator/提取子进程调用数、真实 bytecode 消费和不再增长的 reload 状态。
- LazyVim 会将版本与更新记录写回 `lazyvim.json`，Fisher 也会改写 `fish_plugins`。
  更新后用 `chezmoi diff` 区分需要保留的插件选择和本机生成的状态。
