# Dotfiles

基于 [chezmoi](https://www.chezmoi.io/) 管理的 macOS（Apple Silicon）个人开发环境配置。

- **新机安装**　按[安装指南](docs/getting-started.md)准备依赖，执行 `chezmoi diff` 审阅变更后再运行 `chezmoi apply`。
- **修改配置**　先查[文件映射](docs/layout.md)，在源目录中编辑，再按[验证指南](docs/validation/README.md)检查。
- **同步更新**　查看[未发布的变更](CHANGELOG.md#unreleased)，按[维护指南](docs/maintenance.md)处理本地差异。

默认源目录为 `~/.local/share/chezmoi`。两个符号链接模板将 `~/.zshrc` 和 `~/.zimrc`
指向 `~/.config/zsh/` 下的配置。部署时，`.chezmoiignore` 排除 Markdown 文档、许可文件、
`docs/`、本地覆盖文件和备份。

[TOC]

## ✨ 特性总览

| 领域 | 方案 | 说明 |
| --- | --- | --- |
| Shell | Zsh + [Zim](https://zimfw.sh/) + 自有模块 | `aliases.zsh` / `fzf.zsh` / `sdk.zsh` 三模块化加载；`update-all` 批量更新（pnpm 需单独安装，mise 不管理它）。更新目标包括（`brew`/`rustup`/`tldr`/`uv`/`pnpm`/`mise`/`pi`/`zimfw`，支持参数过滤与失败计数） |
| Fish | Fish + [Fisher](https://github.com/jorgebucaran/fisher) + Starship | Ghostty 直接启动 `/bin/zsh -l`（`direct:` 模式）；tmux 继承默认登录 shell；`fish_plugins` 声明插件（fzf.fish / forgit / autopair / done 等），`conf.d` 分层六文件（含 `01_activate.fish` 守卫激活 mise）设定 PATH/LANG/EDITOR 等环境，可调用大函数在 `functions/` 惰性加载，补全含 kubecolor 与 OrbStack docker/kubectl/orbctl 符号链接 |
| 提示符 | [Starship](https://starship.rs/) | Catppuccin Mocha powerline 风格（`starship.toml` 为机器本地文件，未入库） |
| 模糊搜索 | fzf + fzf-tab + fd | Ctrl-R 历史、Ctrl-T 文件、Alt-C 目录、`frg`/`fkill`/`ftm`/`fl*` 交互函数 |
| 终端 | Ghostty（主力）/ Alacritty（备用）/ kitty（本地配置） | Ghostty 与 Alacritty 使用 JetBrainsMonoNL；Ghostty 为 Gruvbox Dark，Alacritty 与 kitty 为 Catppuccin Mocha（Alacritty 保留 Dracula 注释模板） |
| 编辑器 | Neovim + [LazyVim](https://www.lazyvim.org/) | extras 由 `dot_config/nvim/lazyvim.json` 声明，本地插件见 `lua/plugins/`；插件由 lazy.nvim 自动安装（`lazy-lock.json` 未入库） |
| 运行时管理 | mise | 多运行时一键切换（工具清单见 `dot_config/mise/config.toml`） |
| Git 工作流 | git + gh (CLI) | LFS、GitHub 走本地 SOCKS5 代理、`push.default=current` + `autoSetupRemote` |
| SSH | OpenSSH `~/.ssh/config` | `ssh.github.com:443` + 自适应 `ProxyCommand`（探活 `127.0.0.1:7890` SOCKS5，失败直连）+ OrbStack `Include` |
| AI Agent | pi coding agent | `dot_pi/` 管理 agent、Goal、automode 与工作流四个配置；本仓库不提供操作系统级沙箱，详见 [dev-tools.md](docs/dev-tools.md) |

## 🚀 快速开始

### 前置要求

- macOS（Apple Silicon 优先；Intel 路径在 zsh/fzf 模块中有兼容分支）
- [Homebrew](https://brew.sh/)
- chezmoi ≥ 2.x：`brew install chezmoi`
- 字体：[JetBrainsMono Nerd Font](https://www.nerdfonts.com/) 包；Ghostty/Alacritty 使用 JetBrainsMonoNL Nerd Font Mono，kitty 参考配置使用 JetBrainsMono Nerd Font Mono：
  `brew install --cask font-jetbrains-mono-nerd-font`

完整依赖清单见 [docs/getting-started.md](docs/getting-started.md)。

### 新机器安装

按[安装指南](docs/getting-started.md)准备依赖。如果使用自己的副本，请替换仓库地址。

```bash
chezmoi init https://github.com/CalderKnox/dotfiles.git
chezmoi diff     # 检查将被覆盖的本地配置
chezmoi apply    # 确认无误后应用
exec zsh          # 重启 shell
```

首次启动 Zsh 会自动下载 [zimfw](https://github.com/zimfw/zimfw) 并初始化模块；
首次打开 Neovim 会自动 bootstrap lazy.nvim 并安装全部插件（需要网络）。

### 本机重新应用

源目录已就位时：

```bash
chezmoi diff     # 先预览将要发生的变更
chezmoi apply    # 确认无误后应用
```

日常修改配置请走「编辑源 → diff → apply → commit」流程，
详见 [docs/maintenance.md](docs/maintenance.md)。

### 目录创建快捷命令

zsh 和 fish 均支持以下命令：

| 命令 | 用途 |
| --- | --- |
| `mkcd <目录>` | 创建目录及父目录并进入 |
| `mkcode <目录>` | 创建目录及父目录并用 `code` 打开 |
| `mktd` | 创建唯一临时目录并进入 |

`mkcode` 需要安装 VS Code 的 `code` 命令；已有目录也可使用 `mkcd` 和 `mkcode`。

## 📁 仓库结构与目标映射

查看[源文件映射](docs/layout.md)和[部署清单](docs/validation/managed-targets.txt)。
在本机运行 `chezmoi managed` 核对目标，运行 `chezmoi ignored` 排查被排除的文件。

## 📚 文档索引

| 文档 | 内容 |
| --- | --- |
| [CHANGELOG.md](CHANGELOG.md) | 版本变更记录（Keep a Changelog 格式，当前按 Unreleased 累计） |
| [docs/getting-started.md](docs/getting-started.md) | 安装步骤、必需/推荐/可选依赖、应用后验证清单 |
| [docs/layout.md](docs/layout.md) | 全部源文件 → 目标路径映射、chezmoi 命名约定详解 |
| [docs/shell.md](docs/shell.md) | Zsh 启动链路、Zim 模块、Starship 提示符、Fish 的角色 |
| [docs/terminals.md](docs/terminals.md) | Ghostty、Alacritty 与 kitty 的启动方式、主题与键位 |
| [docs/neovim.md](docs/neovim.md) | LazyVim 键位、插件管理与升级 |
| [docs/dev-tools.md](docs/dev-tools.md) | git / gh / mise / codex / pi agent 配置说明 |
| [docs/maintenance.md](docs/maintenance.md) | 日常维护流程、常用命令、验收清单、常见问题 |
| [docs/validation/README.md](docs/validation/README.md) | 离线语法/部署边界/隔离回归检查 |
| [docs/validation/managed-targets.txt](docs/validation/managed-targets.txt) | 经过审阅的完整 chezmoi 部署目标清单 |
| [docs/optimization.md](docs/optimization.md) | tmux 插件验证版本与兼容性取舍 |
| [dot_config/zsh/README.md](dot_config/zsh/README.md) | Zsh 函数速查与依赖 |
| [dot_config/nvim/README.md](dot_config/nvim/README.md) | Neovim/LazyVim 使用说明 |
| [验证数据](docs/validation/context-audit.json) | 指令清单、盲评与文件读取记录 |


## 🔒 安全与隐私

- `private_` 前缀收紧对应一级权限：目录 `0700`（如 `~/.ssh/`），文件 `0600`（如 `~/.ssh/config`）。`dot_pi/` 无此前缀，不应假定部署后的 `.pi` 目录为 `0700`。
- `~/.config/gh/` 下的 `config.yml` 与 `hosts.yml` 均由 `gh auth login`
  在目标机器上生成，含凭据，不入仓库。
- Pi 通常以启动账户的权限运行；本仓库不含 `sandbox.json`、`landstrip.json` 或工具权限矩阵，不能保证拒绝敏感路径或高危命令。需要隔离时请单独配置容器/VM/OS 沙箱，见 [docs/dev-tools.md](docs/dev-tools.md)。
- `.gitignore` 对 Pi 源布局仅开放四个配置，其余运行时/凭据默认不入库；它不保护已跟踪或 `git add -f` 的文件，提交前仍需检查 diff。`.chezmoiignore` 只排除已知 Pi 运行时路径，并非部署 allowlist；本地其他 `dot_pi/` 文件若不匹配排除规则，仍可能部署。根级 `.vscode/` 仅跟踪 `extensions.json` 与 `settings.json`，其他工作区文件被 Git 忽略；此源码目录当前不是 chezmoi target。
- `dot_gitconfig` 与 `private_dot_ssh/private_config` 中包含本地代理地址（`socks5h://127.0.0.1:7890`，Git 与 SSH 均使用 7890，仅对 GitHub 生效）
  与个人身份信息，公开 fork 前请先脱敏。

## 🧾 环境

- 目标平台：macOS (Apple Silicon)，Homebrew 前缀 `/opt/homebrew`
- 本轮验证版本（2026-10）：chezmoi v2.73.1 · zsh 5.9 · Fish 4.9.3 · fzf 0.74.5 · tmux 3.8 · Neovim 0.12.6 · kitty 0.49.2（验证范围见 docs/optimization.md）
- 维护者：[CalderKnox](https://github.com/CalderKnox)

## License

Apache-2.0（根级 `LICENSE` 文件已删除，此处仅保留许可声明；分发前请自行补回完整许可文本）。
