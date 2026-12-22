# 文件映射与命名约定

[文档索引](../README.md) · [安装步骤](getting-started.md) · [部署验证](validation/README.md)

**要改配置，先找到真正的源文件；要判断是否部署，查目标路径而不是 Git 状态。**
本仓库是 chezmoi 源目录，默认位于 `~/.local/share/chezmoi`。`chezmoi apply` 根据源文件名和排除规则生成 `$HOME` 下的目标。

| 要回答的问题 | 从哪里查 | 如何判断 |
| --- | --- | --- |
| 该编辑哪个文件？ | `chezmoi source-path ~/.config/zsh/.zshrc` | 得到 `dot_config/zsh/dot_zshrc`。换成 `~/.zshrc` 查到的是链接模板。 |
| 哪些目标会被管理？ | `chezmoi managed`、`chezmoi ignored` | 对照[已审阅的目标清单](validation/managed-targets.txt)，逐条检查本机多出或缺少的路径。 |
| 这次会改什么？ | `chezmoi diff` | 核对内容、链接及权限；有意外差异时暂停应用，按[维护指南](maintenance.md)处理。 |

[TOC]

## chezmoi 命名约定速查

按路径逐级解读属性。以 `private_dot_ssh/private_config` 为例：`private_dot_ssh` 声明目录 `~/.ssh`，`private_config` 单独声明其中的 `config` 文件。

| 标记 | 目标含义 | 仓库示例 |
| --- | --- | --- |
| `dot_` | 名称以 `.` 开头 | `dot_gitconfig` → `~/.gitconfig` |
| `private_` | 收紧当前文件或目录的访问权限，不递归，也不加密 | `private_dot_ssh` 为 `0700`，`private_config` 为 `0600` |
| `symlink_` | 文件内容是链接指向的路径 | `symlink_docker.fish` → 指向 OrbStack 补全文件的链接 |
| `.tmpl` | 渲染模板后再生成目标 | `symlink_dot_zshrc.tmpl` 用 `{{ .chezmoi.homeDir }}` 生成绝对路径 |
| 无标记 | 保留名称 | `fish_plugins` → `~/.config/fish/fish_plugins` |

本仓库未标记为 `private_` 的普通目录和常规文件默认分别为 `0755`、`0644`。例如 `~/.config/fish/` 和 `~/.pi/agent/` 都不是私有目录。以上是[验证脚本](validation/check.py)核对的目标属性，不是对本机现有权限的测量。

## 完整映射表

下表按功能列出源文件和目标；同名目录按组列出，逐文件路径见[部署清单](validation/managed-targets.txt)。**仅供参考**表示仓库保留样例，但 `apply` 不写入该文件。目录本身仍可能受管理，例如 `~/.codex/` 和 `~/.config/kitty/`。

### Shell 与 Git

| 源文件 | 目标路径 | 修改时关注 |
| --- | --- | --- |
| [symlink_dot_zshrc.tmpl](../symlink_dot_zshrc.tmpl) | `~/.zshrc` → `~/.config/zsh/.zshrc` | 兼容 Zsh 默认入口。修改启动内容请编辑下方的真实文件。 |
| [symlink_dot_zimrc.tmpl](../symlink_dot_zimrc.tmpl) | `~/.zimrc` → `~/.config/zsh/.zimrc` | 让 zimfw 读取同一份模块清单。 |
| [dot_gitconfig](../dot_gitconfig) | `~/.gitconfig` | 提交身份、编辑器、LFS、推送行为和 `safe.directory`。Git 访问 `https://github.com` 固定使用 `socks5h://127.0.0.1:7890`，不自动直连。 |
| [dot_gitignore_global](../dot_gitignore_global) | `~/.gitignore_global` | 由 `core.excludesfile` 加载，跨仓库忽略系统文件、编辑器产物、日志和缓存。项目特有规则放入各仓库的 `.gitignore`。 |

### SSH

[private_dot_ssh/private_config](../private_dot_ssh/private_config) → `~/.ssh/config`。这里只部署客户端配置，**不部署密钥**。

- `Include ~/.orbstack/ssh/config` 放在所有 `Host` 块之前。`dev`、`tst`、`ops`、`sec` 和跳板机条目是示例，使用前替换主机与密钥路径。
- `github.com` 和 `ssh.github.com` 都连接 `ssh.github.com:443`。`ProxyCommand` 先探测 `127.0.0.1:7890`，端口可达时使用 SOCKS5，探测失败才直连。此行为与 Git HTTPS 不同。
- `ControlPath` 在 `~/.ssh/` 下使用短路径。同一端点的不同身份用固定前缀区分连接，避免复用错误的会话。

### ~/.config/zsh/（XDG 收敛：入口 + 三模块）

[dot_config/zsh/](../dot_config/zsh/) 下的真实文件部署到 `~/.config/zsh/`。入口显式加载三个模块，增加一个 `.zsh` 文件并不会让它自动执行。

| 源文件 | 目标文件 | 职责 |
| --- | --- | --- |
| `dot_zshrc` | `.zshrc` | 引导 Zim、设置 PATH、初始化工具，再按下表顺序加载三个 `.zsh` 模块。 |
| `dot_zimrc` | `.zimrc` | zimfw 据此生成 `init.zsh`，不是第四个启动模块。 |
| `aliases.zsh` | `aliases.zsh` | 设置编辑器默认值、别名、代理和更新函数。 |
| `fzf.zsh` | `fzf.zsh` | 探测安装前缀，定义搜索与预览。`Ctrl-G` 绑定使用前一步设置的 `$EDITOR`。 |
| `sdk.zsh` | `sdk.zsh` | 设置 SDK 路径，在补全系统初始化后注册 Docker、kubectl 等补全。 |

加载顺序和依赖见 [Shell 指南](shell.md)，函数用法见 [Zsh 速查](../dot_config/zsh/README.md)。

### 终端与提示符

| 源文件 | 目标路径 | 启动方式及本机依赖 |
| --- | --- | --- |
| [dot_config/ghostty/config](../dot_config/ghostty/config) | `~/.config/ghostty/config` | `command = direct:/bin/zsh -l`，主题 `Gruvbox Dark`，字体 `JetBrainsMonoNL Nerd Font Mono`。 |
| [dot_config/alacritty/alacritty.toml](../dot_config/alacritty/alacritty.toml) | `~/.config/alacritty/alacritty.toml` | 交互式 Zsh 执行 `/opt/homebrew/bin/tmux new -A -s main`，新建或接入会话，不覆盖 `[env] PATH`。 |
| [dot_tmux.conf](../dot_tmux.conf) | `~/.tmux.conf` | 保留 tmux 默认 shell，启用鼠标和十万行历史。Catppuccin 状态栏及其他 TPM 插件需在本机安装。 |
| [dot_config/kitty/kitty.local.conf](../dot_config/kitty/kitty.local.conf) | 仅供参考 | 匹配 `**/*.local.*`。要使用这份 Fish 配置，在本机维护 `~/.config/kitty/kitty.local.conf`，并在 `kitty.conf` 中加入 `include kitty.local.conf`。 |

Zsh 和 Fish 都能初始化 Starship，但 `~/.config/starship.toml` 不在仓库中。字体、插件目录选择和快捷键见[终端指南](terminals.md)。

### 编辑器与开发工具

| 源文件 | 目标路径 | 修改时关注 |
| --- | --- | --- |
| [dot_config/nvim/](../dot_config/nvim/) | `~/.config/nvim/` | `init.lua` 启动，`lua/config/` 管理编辑器行为，`lazyvim.json` 声明 extras，`lua/plugins/` 存放插件配置，`stylua.toml` 约束格式。详见 [Neovim 指南](neovim.md)。 |
| [dot_config/mise/config.toml](../dot_config/mise/config.toml) | `~/.config/mise/config.toml` | 工具与版本以 `[tools]` 为准。部署清单不等于安装运行时。 |
| [dot_codex/config.toml](../dot_codex/config.toml) | 仅供参考 | `~/.codex/config.toml` 由各机维护。`~/.claude/settings.json` 同样不部署，且仓库没有对应源文件。 |

### Fish（辅助）

[dot_config/fish/](../dot_config/fish/) → `~/.config/fish/`。仓库部署手写配置与插件清单，Fisher 把插件本体安装到独立的 `~/.config/fish/fisher/`。

| 源目录下的路径 | 目标或用途 |
| --- | --- |
| `conf.d/` | 同名目录，编号文件依次设置环境、激活工具、定义系统与开发别名。 |
| `config.fish` | 同名入口，加入 Fisher 函数和补全路径，交互模式下初始化 Starship 与 zoxide。 |
| `fish_plugins` | 同名插件清单，供 `fisher update` 同步。 |
| `functions/*.fish`、`completions/kubecolor.fish` | 同名手写函数与补全，按需加载。 |
| `completions/symlink_{docker,kubectl,orbctl}.fish` | 生成 `completions/` 下三个去掉 `symlink_` 的链接，指向 OrbStack 应用内的补全文件。 |
| `themes/`、`conf.d/`、`functions/` 中的 `.keep` | Git 目录占位文件，不部署。`fish_variables` 是本机通用变量状态，也不部署。 |

### pi coding agent（四个已跟踪配置）

| 源文件 | 目标路径 | 用途 |
| --- | --- | --- |
| `dot_pi/agent/settings.json` | `~/.pi/agent/settings.json` | 默认提供方、扩展包和交互设置 |
| `dot_pi/agent/pi-goal.json` | `~/.pi/agent/pi-goal.json` | Goal 扩展 |
| `dot_pi/agent/extensions/pi-automode/config.json` | `~/.pi/agent/extensions/pi-automode/config.json` | Automode 扩展 |
| `dot_pi/workflows/settings.json` | `~/.pi/workflows/settings.json` | `ultracode` 触发、并发和预算 |

**这四项是 Git 的跟踪范围，不是部署白名单。** `.chezmoiignore` 只排除列出的运行时路径。其他本地 `dot_pi/` 文件即便被 Git 忽略，仍可能进入家目录。上述配置也不提供沙箱或工具权限隔离，详见[开发工具指南](dev-tools.md)。

## .chezmoiignore —— 排除部分源文件不参与部署

[.chezmoiignore](../.chezmoiignore) 匹配相对家目录的**目标名**，例如 `.config/fish/fish_variables`，而不是 `dot_config/fish/fish_variables`。精确路径按根定位；要覆盖任意深度的同类文件，使用 `**/` 前缀。

| 排除对象 | 代表性规则 |
| --- | --- |
| 文档和许可 | `docs/`、`**/*.md`、`**/LICENSE`，包括嵌套 README。 |
| 本地覆盖、备份和构建产物 | `**/*.local`、`**/*.local.*`、`**/*.bak`、`**/.DS_Store`、`**/*.log*`、`**/node_modules/`、`**/.pnpm-store/`、`**/xcrun_db`。 |
| 敏感文件名 | `**/*token*`、`**/*secret*`、`**/*credential*`、`**/*auth.json*`、`**/hosts.yml`。名称匹配不会检查文件内容。 |
| 机器状态 | Fish 通用变量、Codex 和 Claude 本地配置；Pi 的 permission-mode、sessions、npm、missions、tasks、models-store 和工作流状态。 |
| 编辑器与工作区 | `**/.orca`、`**/.vscode` 防止对应目标部署；仓库根的 `.vscode/` 本身不是 `dot_vscode/` 映射。 |

[.gitignore](../.gitignore) 则匹配 Git **源路径**，不改变已跟踪文件的状态。比如 `kitty.local.conf` 可由 Git 保存但不部署。反过来，Git 忽略的文件也可能被 chezmoi 部署。两套规则都不能代替提交前审阅。

## 仓库特性说明

- **配置与安装分开**：只有两个 Zsh 兼容链接使用 `.tmpl`，没有 `run_*` 安装脚本。`.github/`、`.gitignore`、`.chezmoiignore` 等仓库管理文件不写入家目录。
- **运行时文件由相应工具管理**：Zim 使用 `~/.zim/`，Zsh 缓存默认在 `~/.cache/zsh/`。`lazy.nvim` 安装的插件默认在 `~/.local/share/nvim/`，运行时生成的 `lazy-lock.json` 不入库。
- **密钥和凭据留在本机**：SSH 私钥、`~/.config/gh/hosts.yml` 和 `~/.config/gh/config.yml` 不随仓库分发。需要迁移时应单独配置，不要把整个目录导入源树。
