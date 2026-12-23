# 安装与快速开始

[文档索引](../README.md) · [文件映射](layout.md) · [维护指南](maintenance.md)

**在 Apple Silicon Mac 上，先审阅全局 Git 和 SSH 配置，再把配置写入家目录。**
`chezmoi apply` 会部署仓库里的提交身份、编辑器和 GitHub 代理设置，但不会安装应用、插件或密钥。
先完成第 1、2 节，再按第 5 节检查：新终端启动 Zsh 无报错，`chezmoi diff` 没有意外差异，即可开始使用。第 3、4 节供排查启动问题和选装工具时查阅。

[准备依赖](#1-安装-homebrew-与前置依赖全部在-chezmoi-apply-之前) → [预览并应用](#2-应用配置) → [验证结果](#5-应用后验证清单)

## 1. 安装 Homebrew 与前置依赖（全部在 `chezmoi apply` 之前）

在 macOS 自带的终端中操作。已安装 Homebrew 可跳过第一行；若访问 GitHub 需要代理，先按第 2 节设置当前终端的网络环境。

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
eval "$(/opt/homebrew/bin/brew shellenv)"
brew install chezmoi
```

部署只需 Git 和 chezmoi。为了首次启动就能使用搜索、提示符、目录跳转和工具链，建议一并安装：

```bash
brew install fzf fd ripgrep starship zoxide mise
brew install --cask font-jetbrains-mono-nerd-font
```

如果从 Alacritty 启动，**先执行 `brew install tmux`**。它会直接运行 `/opt/homebrew/bin/tmux`；没有该文件时，请改用系统终端或 Ghostty。Fish、Neovim 等按第 4 节选装。

## 2. 应用配置

### 弱网环境：bootstrap 前先设代理（可选但推荐）

**先决定用代理还是直连。** 初始化仓库、Zsh 下载 Zim 模块、Neovim 安装插件都需要访问 GitHub。即使第一步能直连，部署后的 Git 也可能走另一条路径。

- **使用本机代理**：先确认端口在监听。以下示例假设同一端口支持 HTTP 和 SOCKS5；若探测失败，先修复代理，不要继续导出变量。
- **使用直连**：跳过下面的命令。初始化后、应用前，在自己的 [dot_gitconfig](../dot_gitconfig) 中移除 GitHub 专用的 `proxy` 设置。仅清空环境变量不会取消该设置。

```bash
nc -z 127.0.0.1 7890 && echo '代理端口可达' || echo '代理端口不可达，请先检查代理'
```

```bash
export https_proxy=http://127.0.0.1:7890
export http_proxy=http://127.0.0.1:7890
export all_proxy=socks5h://127.0.0.1:7890
```

| 请求 | 部署后的行为 |
| --- | --- |
| Git 访问 `https://github.com` | 固定走 `socks5h://127.0.0.1:7890`，代理离线时不会自动直连。 |
| SSH 访问 `github.com` | 连接 `ssh.github.com:443`；仅在本地端口探测失败时改为直连。 |
| `curl` 下载 Zim、`gh` 访问 `api.github.com` | 不适用 Git 的 GitHub 专用规则。需要代理时保留当前 shell 的代理变量。 |

### 初始化与执行

**已有源目录就跳过初始化。** 新机器使用下列命令；维护自己的副本时请替换仓库地址。

```bash
chezmoi init https://github.com/CalderKnox/dotfiles.git
```

先预览，不要把首次初始化和应用合并为一步。默认源目录为 `~/.local/share/chezmoi`。

```bash
chezmoi status
chezmoi diff
```

确认以下三项后再继续。需要保留本机内容时先备份或合并到源文件，修改后重新预览。

1. `~/.gitconfig` 的姓名、邮箱、`core.editor`、代理和 `safe.directory` 适用于本机。默认编辑器是 `code --wait`，若没有 VS Code 的 `code` 命令，请换成已安装的编辑器；仅设置 `EDITOR` 不会覆盖它。
2. `~/.ssh/config` 保留了所需的主机配置；[SSH 源文件](../private_dot_ssh/private_config) 里的示例主机和密钥路径不能替代本机密钥。
3. `~/.zshrc`、`~/.zimrc` 将成为指向 `~/.config/zsh/` 的符号链接。若旧文件里有自定义内容，请先迁移到相应的真实入口。

```bash
chezmoi apply
```

应用成功后另开终端，或在当前终端执行 `exec zsh`。如果临时代理只在当前会话中生效，优先用 `exec zsh` 保留环境。

### .chezmoiignore 的影响

`docs/`、Markdown 文档、`*.local.*` 本地覆盖以及 `.config/fish/fish_variables`、`.codex/config.toml`、`.claude/settings.json` 不部署。`.orca/`、`.vscode/` 也有防御性排除规则。

如果预览里缺少预期文件，用 `chezmoi ignored` 和 `chezmoi managed` 区分排除项与管理项。**Git 未跟踪不等于不会部署**，已有源目录尤其要留意本地 `dot_pi/` 文件。详见[文件映射与排除规则](layout.md)。

## 3. 首次启动会发生什么

| 触发时机 | 自动完成 | 仍需手动处理 |
| --- | --- | --- |
| 首次启动交互式 Zsh | 下载缺失的 zimfw，按 [模块清单](../dot_config/zsh/dot_zimrc) 初始化 Zim。已装 `fzf` 时可加载 `fzf-tab`。 | 下载失败先排查第 2 节的网络路径，再重启 Zsh。 |
| 每次启动交互式 Zsh | 设置 PATH，按需初始化 zoxide、mise、Starship，依次加载 `aliases.zsh` → `fzf.zsh` → `sdk.zsh`。 | `mise` 激活不等于安装运行时。核对[工具清单](../dot_config/mise/config.toml)后按需执行 `mise install`。 |
| 首次启动 Neovim | 从 GitHub 克隆 `lazy.nvim` 的 `stable` 分支，按插件配置安装缺失项。 | 等待安装完成；`lazy-lock.json` 不入库，各机的插件版本可能不同。 |
| 首次启动 Fish | 读取环境、别名和已安装的插件；交互模式下按需启用 Starship、zoxide。 | 安装 Fisher 后，在 Fish 中运行 `fisher update` 同步插件。 |

Zsh 只加载[入口文件](../dot_config/zsh/dot_zshrc)中明确列出的模块。调整顺序或停用某一项应修改源文件，而不是删除家目录里的副本。详见 [Shell 启动链路](shell.md)。

## 4. 依赖清单

### 条件依赖

普通 Git 仓库操作不依赖 `git-lfs`。处理 LFS 跟踪文件前执行 `brew install git-lfs && git lfs install`；仓库的 Git 配置将 LFS 过滤器标为必需。

### 启动必需（缺失会导致功能明显退化；已随 §1 安装，此处为清单备查）

以下工具对应第 1 节的推荐安装项。缺少某项时，相关功能不可用，不必为此中断整个部署。

| 功能 | 依赖与回退 |
| --- | --- |
| 历史、文件、目录搜索 | `fzf` 提供 `Ctrl-R`、`Ctrl-T`、`Alt-C`；Zim 管理 `fzf-tab`，无需单独安装。 |
| 文件列表与内容搜索 | 优先用 `fd`，缺失时默认列表改用 `rg --files`。`frg` 需要 `ripgrep`；此回退不覆盖所有依赖 `fd` 的函数。 |
| 提示符与目录跳转 | `starship` 渲染提示符，`zoxide` 提供 `z`。个性化 `~/.config/starship.toml` 需自行迁移。 |
| 语言运行时 | `mise` 读取 `~/.config/mise/config.toml`；版本策略见[开发工具](dev-tools.md)。 |

### 体验增强（别名 / 函数指向的目标，未安装时对应别名退化）

按需选择，不必整批安装。特别是 `ls`、`top`、`vi` 等别名，能查到定义不代表实际命令可用。

| 使用场景 | 安装命令 |
| --- | --- |
| `ls` / `tree`、`top`、`ff`、文件预览、`y` | `brew install lsd htop fastfetch bat yazi` |
| `vi` / `vim`、`gopen`、`lg`、命令速查 | `brew install neovim gh lazygit tldr` |
| Fish 与插件、`netcheck` 下载测速 | `brew install fish fisher`；测速另装 `brew install speedtest-cli` |
| Python 工具与 `ruff_auto`、Rust 工具链 | `brew install uv ruff rustup` |
| `jdx`、`scr` | `brew install jadx scrcpy` |
| `makes`、`xargsp` 按半数 CPU 并行 | `brew install coreutils` 提供 `nproc`；缺失时回退到 `sysctl -n hw.ncpu`。 |

### 可选组件（按 shell 守卫或调用时使用）

- Zsh 与 Fish 都无条件定义 `k=kubectl`。执行 `k` 需要 `kubectl`；安装 `kubecolor` 后两边都会用它着色。
- 两个 shell 只在 `~/.cargo/bin` 存在时把它加入 PATH，不会 source `~/.cargo/env`。
- Docker、pnpm、Android NDK 按项目需要安装。Fish 的 Docker、kubectl 和 orbctl 补全链接指向本机 OrbStack 应用。

### 终端模拟器（二选一即可，建议都装）

| 入口 | 安装命令 | 启动结果 |
| --- | --- | --- |
| Ghostty | `brew install --cask ghostty` | 直接进入登录 Zsh。 |
| Alacritty | `brew install --cask alacritty` | 通过交互式 Zsh 启动 tmux，新建或接入 `main` 会话；tmux 不强制使用 Fish。 |

字体、tmux 插件与 kitty 本地配置见[终端指南](terminals.md)。

## 5. 应用后验证清单

先检查部署结果，再检查真正要用的功能。以下命令会读取真实家目录；首次启动应用可能联网。

```bash
chezmoi doctor
chezmoi diff
zsh -ic 'type k auto-update update-all; echo "$EDITOR"'
```

- **部署**：排查 `doctor` 的异常，`diff` 应为空或仅含有意保留的差异。
- **Zsh**：启动无报错，能找到别名与更新函数。未指定编辑器时 `EDITOR` 默认为 `nvim`，已有非空值则保留。
- **Git 与 SSH**：用 `git config --get-regexp proxy` 和 `ssh -G github.com` 核对第 2 节选择的路由。配置解析通过不代表代理或密钥可用。

| 已安装的组件 | 检查 | 预期结果 |
| --- | --- | --- |
| fzf | `zsh -ic 'echo "$FZF_DEFAULT_COMMAND"; type frg fkill ftm'` | 列表命令以 `fd` 或 `rg` 开头，函数已加载。 |
| Starship | `starship prompt` | 提示符可渲染。 |
| mise | `mise ls`、`mise doctor` | 区分已声明与已安装的工具，按需补装。 |
| Neovim | 完成首次插件安装后运行 `nvim --headless +qa` | 启动时没有插件加载错误。 |
| Git LFS | `git lfs version` | 能读取版本。 |

后续修改、升级或处理差异时，按[维护指南](maintenance.md)操作；无需为验证安装而运行全量更新。
