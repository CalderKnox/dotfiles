# Dotfiles

这套 [chezmoi](https://www.chezmoi.io/) 配置面向 Apple Silicon Mac，管理从终端、Shell 到编辑器和开发工具的日常环境。**它会改写全局 Git 和 SSH 配置，但不会替你安装应用或迁移凭据。** 首次安装先核对身份与代理；升级时还要检查全局规则会让哪些项目文件重新出现。

| 你要做什么？ | 从这里开始 | 何时可以继续？ |
| --- | --- | --- |
| 在新机器上安装 | 按[安装指南](docs/getting-started.md)准备依赖，再[预览部署](#快速开始) | `chezmoi diff` 中的文件、链接和权限都符合预期 |
| 更新已有环境 | 先读 [Unreleased](CHANGELOG.md#unreleased)，再按[维护指南](docs/maintenance.md)同步 | 旧配置已备份，已核对[项目文件可见性](docs/dev-tools.md#新文件未出现在-git-status-中) |
| 修改或贡献配置 | 查[源文件映射](docs/layout.md)，改源文件并运行[离线验证](docs/validation/README.md) | 检查通过，暂存区只包含本次改动 |

## 快速开始

准备好 Homebrew、chezmoi 和[启动依赖](docs/getting-started.md)后，在新机器上初始化。已有源目录时跳过第一行；使用自己的副本时替换仓库地址。

```sh
chezmoi init https://github.com/CalderKnox/dotfiles.git
chezmoi diff
```

**在这里停下来检查差异。** [Git 配置](dot_gitconfig)会让 Git 通过 `127.0.0.1:7890` 代理访问 GitHub HTTPS；[SSH 配置](private_dot_ssh/private_config)则先探测该端口，失败时直连。若不使用这套代理，先调整源文件再预览，否则首次下载插件可能失败。

确认后再写入家目录：

```sh
chezmoi apply
exec zsh
```

首次启动 Zsh 会在需要时下载 Zim，首次打开 Neovim 会安装缺失的插件。新终端启动无报错后，再运行 `chezmoi diff`，确认没有意外写回。遇到问题时，先查[安装后的检查清单](docs/getting-started.md#5-应用后验证清单)，不要重复覆盖本机文件。

## 仓库结构与目标映射

默认源目录为 `~/.local/share/chezmoi`。**编辑源文件，检查部署目标，最后审阅提交。** 三个步骤涉及不同的文件范围：

- **源文件**：`~/.zshrc` 和 `~/.zimrc` 是指向 `~/.config/zsh/` 的链接。修改启动逻辑请编辑 [dot_zshrc](dot_config/zsh/dot_zshrc)，修改 Zim 模块请编辑 [dot_zimrc](dot_config/zsh/dot_zimrc)。
- **部署目标**：用 `chezmoi managed` 对照[审阅清单](docs/validation/managed-targets.txt)。用 `chezmoi ignored` 排查缺失项；[部署规则](.chezmoiignore)排除 Markdown、`docs/`、本地覆盖和备份等。
- **提交内容**：[Git 忽略规则](.gitignore)不决定部署范围，也不保护已跟踪或强制添加的文件。提交前单独检查 `git diff --cached`。

## 📚 文档索引

| 任务 | 指南与参考 |
| --- | --- |
| 安装与升级 | [安装与快速开始](docs/getting-started.md) · [维护与故障排查](docs/maintenance.md) · [CHANGELOG.md](CHANGELOG.md) |
| 确认部署范围 | [文件映射与命名约定](docs/layout.md) · [完整目标清单](docs/validation/managed-targets.txt) |
| 选择终端与 Shell | [Ghostty、Alacritty、kitty 与 tmux](docs/terminals.md) · [Zsh、Zim、Fish 与提示符](docs/shell.md) · [Zsh 函数速查](dot_config/zsh/README.md) |
| 配置编辑器 | [Neovim 安装](dot_config/nvim/README.md) · [LazyVim 定制与插件回退](docs/neovim.md) |
| 管理开发工具 | [Git、gh、mise、Codex 与 Pi](docs/dev-tools.md) |
| 验证改动 | [本地检查与 CI](docs/validation/README.md) · [性能证据与兼容性边界](docs/optimization.md) · [仓库指令盲评记录](docs/validation/context-audit.json) |

## 安全与隐私

- **复用前**：替换 Git 姓名、邮箱和代理，检查 SSH 主机配置。`gh` 登录状态、SSH 密钥与 Starship 样式留在本机。
- **存放凭据前**：`private_` 仅收紧对应目标的权限。这里的 `~/.ssh/` 为 `0700`、`~/.ssh/config` 为 `0600`；`~/.pi/` 没有相同保护。
- **运行代理工具前**：仓库只跟踪四份 Pi 配置，不提供进程隔离。其他本地 Pi 文件即使被 Git 忽略，仍可能部署。参见 [Pi 安全边界](docs/dev-tools.md#安全边界)。

## License

Apache-2.0。仓库目前没有完整的 `LICENSE` 文件，分发前请补齐许可文本。
