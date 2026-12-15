# Shell 栈：Zsh / Zim / Starship / Fish

[文档索引](../README.md) · [Zsh 模块](../dot_config/zsh/README.md) · [终端配置](terminals.md)

[TOC]

## 启动链路

Zsh 使用 `${ZDOTDIR:-$HOME}/.zsh_history`，不会自动迁移旧的 `.zhistory`。
历史容量在 Zim 启动前设置，environment 模块可能覆盖它。可用 `echo "$HISTSIZE $SAVEHIST"` 查看生效值。
若要加载 Homebrew 模块，请确保启动 Zsh 前 `PATH` 中已有 `brew`。

交互式 zsh 启动时按以下顺序执行（`~/.zshrc` 经 `symlink_dot_zshrc.tmpl` 指向 `~/.config/zsh/.zshrc`，源码为 `dot_config/zsh/dot_zshrc`）。顺序即语义——同名定义后加载者生效；`k` 在 `aliases.zsh` 定义，`sdk.zsh` 提供可选着色和补全。

1. **Zim 引导**：缺失时下载 zimfw，随后 `zimfw init` 生成并加载 `~/.zim/init.zsh`（含补全、高亮、自动建议等）。
2. **PATH 注入**：前置 `~/bin`、Homebrew、`/usr/local/bin`、`~/.local/bin` 等，并按目录存在性守卫注入 cargo/rustup 路径。
3. **工具初始化**：`zoxide` / `mise` / `starship` 按 `command -v` 守卫顺序 `eval` 初始化，未安装静默跳过；`brew shellenv` 由 Zim 的 `zimfw/homebrew` 模块在 init.zsh 阶段注入（早于 rustup 守卫，避免重复 eval）；`fzf` 键位由 Zim 的 `fzf` 模块（`dot_zimrc`）与 `fzf.zsh` 分别初始化；`~/.zshrc` 不再重复。
4. **三模块加载**：依次 `source` `aliases.zsh`（导出 `$EDITOR`/`$VISUAL`）→ `fzf.zsh`（依赖 `$EDITOR` 的 Ctrl-G 绑定）→ `sdk.zsh`（缓存补全等）。
5. **SDK 环境**：`sdk.zsh` 无条件加载，内部逐项守卫（kubectl/docker 补全缓存）。补全缓存按真实路径/stat 身份失效；每工具内建 flock 覆盖检查、发布与加载，compiled artifact 以最终源码名生成。

完整命令与守卫细节以 `dot_config/zsh/dot_zshrc` 与三模块源文件为准，模块契约详见 [`dot_config/zsh/README.md`](../dot_config/zsh/README.md)。

> **环境变量说明**：Zsh/Fish 都只在 `LANG`、`EDITOR` 或 `VISUAL` 未设置或为空时设置默认值；非空的继承值会保留。Ghostty 则显式设置 `LANG=zh_CN.UTF-8`。`$EDITOR`/`$VISUAL` 由 `aliases.zsh` 导出。

## Zim 模块清单（dot_config/zsh/dot_zimrc）

Zim 模块由 `dot_config/zsh/dot_zimrc`（经 `symlink_dot_zimrc.tmpl` 部署为 `~/.zimrc` → `~/.config/zsh/.zimrc`）定义，按 00–16 编号分节组织（部分节下再分 x.y 小节），通过 `zimfw` 加载。核心包括基础环境（`environment`/`utility` 等）以及补全链（Homebrew 自适应路径、`zsh-completions`、`completion`、`fzf-tab`）。收尾模块为语法高亮、历史子串搜索与自动建议。提示符区（8.2）按方案组织：当前启用 Scheme B（`joke/zim-starship --if-command starship`），Scheme A（`prompt-pwd`/`duration-info`/`git-info`/`asciiship`）与备选 Scheme C/D（Powerlevel10k/Pure）已注释停用。完整清单、加载顺序与注释掉的未启用模块以 `dot_zimrc` 源码为唯一权威。

> 已设置 `ZSH_AUTOSUGGEST_MANUAL_REBIND=1` 以提升末尾模块性能；`ZSH_HIGHLIGHT_HIGHLIGHTERS=(main brackets)` 保留在 `dot_zshrc`，但 `zsh-syntax-highlighting` 模块未启用（当前使用 fast-syntax-highlighting）。

## Starship 提示符（机器本地 starship.toml）

Starship 在 zsh（`dot_zimrc` 的 `joke/zim-starship --if-command starship` 与 `dot_zshrc` 的 `eval "$(starship init zsh)"`）与 fish（`config.fish` 内 `starship init fish`）双侧初始化；提示符配置 `starship.toml` **不在仓库内**（已于 0ad1efc 移除），实际位于机器本地 `~/.config/starship.toml`（Catppuccin Mocha 单行 powerline 布局）。跨机迁移需自行拷贝该文件；仓库侧仅保证 starship 二进制与初始化路径可用。

## fzf 集成要点（fzf.zsh）

`dot_config/zsh/fzf.zsh` 统一管理 fzf 初始化、全局选项与交互函数，详见源文件与 [`dot_config/zsh/README.md`](../dot_config/zsh/README.md)。

### 前缀探测与缓存

fzf 前缀按平台自适应探测（Apple Silicon `/opt/homebrew` → Intel `/usr/local` → `~/.fzf` → `/usr`），结果缓存至 `~/.cache/zsh/fzf_prefix` 并支持自愈重探；探测后按需追加至 `$PATH`，随后带守卫地 `eval "$(fzf --zsh)"` 初始化键位与补全。该 `eval` 是 `fzf.zsh` 内的初始化点；Zim 的 `fzf` 模块（`dot_zimrc`）也会加载同一套键位。具体测试条件与缓存文件名以 `fzf.zsh` 为准。

### 文件/目录列表命令

`FZF_DEFAULT_COMMAND` / `FZF_ALT_C_COMMAND` / `FZF_CTRL_T_COMMAND` 的实际命令（含 `fd` 主力与 `rg` 兜底、排除列表）均在 `fzf.zsh` 中定义，通过 `exclude_list` 变量展开。以源文件 `dot_config/zsh/fzf.zsh` 为唯一权威。

### 全局键位与选项

`FZF_DEFAULT_OPTS`（布局、颜色、全部键位绑定）集中在 `fzf.zsh` 中定义——**键位绑定直接写在源文件里，以 `fzf.zsh` 源码为准**，本节不再逐字抄录。要点：

- 编辑器打开键位原为 `ctrl-o`，现改为 `ctrl-g`（`ctrl-g:execute($EDITOR -- {} >/dev/tty 2>&1)`，`$EDITOR` 由 `aliases.zsh` 导出）；
- 原 `ctrl-e:execute(code {} &> /dev/tty)` 的 VS Code 打开绑定已**注释**（仅保留注释行，不再生效）；
- 保留 Tab/Shift-Tab 默认多选切换行为，不重绑定为纯移动。

专项 `FZF_CTRL_R_OPTS` / `FZF_CTRL_T_OPTS` / `FZF_ALT_C_OPTS`（排序、预览、提示语等）亦在同文件中定义，以源文件为准。

### 交互函数

`fzf.zsh` 提供 `frg`（内容搜索预览并跳转）、`fkill`/`find_large_files`/`ftm`（进程/大文件/tmux 会话）以及 `flf`/`flkill`/`flnet`/`fluser`（`lsof` 浏览）等交互函数，函数列表与依赖见源文件 `dot_config/zsh/fzf.zsh`。预览共享 `LSOF_PREVIEW` 片段（直接使用 fzf 的 PID 字段，不再启动 awk）。`fkill`/`flkill` 在发信号前校验全部正整数 PID 并去重；`frg` 拒绝非正整数行号，避免文件名中的冒号变成 Neovim `+Ex` 命令，含冒号文件名仍不支持可靠导航。详见源文件。

### 包管理更新函数（aliases.zsh）

`auto-update` 与 `update-all` 定义于 `dot_config/zsh/aliases.zsh`，前者为兼容旧习惯的一键入口（可选 `onproxy` 后委托后者），后者为关联数组驱动的批量更新（支持参数过滤、失败计数与耗时统计）。覆盖目标、任务定义与彩色输出细节均以 `aliases.zsh` 源文件为准，详见 [dev-tools.md](dev-tools.md) 与源文件。

### fzf-tab

`Aloxaf/fzf-tab` 由 `dot_config/zsh/dot_zimrc` 经 zimfw 加载，`fzf.zsh` 仅保留 `zstyle` 配置（补全排序、描述格式、颜色、`fzf-preview`、`fzf-flags` 等）。完整 `zstyle` 列表以 `fzf.zsh` 与 `dot_zshrc` 的 配置为准。`dot_zshrc` 在 Zim 加载前设置 `matcher-list` 和 `menu`，completion 模块可能覆盖这两项。普通 fzf 动作使用 `sh -c`；fzf-tab 的 CLI flags 单独覆盖为 `zsh -f -c`，因为其预览初始化包含 Zsh 专属语法。

## Fish 的角色

Zsh 是 Ghostty 的登录 shell：Ghostty 以 `command = direct:/bin/zsh -l` 启动；Alacritty 经 `[terminal.shell]` 执行 `/bin/zsh -ic "exec /opt/homebrew/bin/tmux new -A -s main"`，不覆盖 Alacritty 的 `[env] PATH`，会话不存在时新建、存在时 attach；kitty 以 `shell = /opt/homebrew/bin/fish --login --interactive` 固定（kitty 主配置为机器本地维护，仓库仅保留 kitty.local.conf 作参考、不参与部署）。Zsh 栈（XDG 收敛 + Zim 三模块）用于 Ghostty 登录入口，也用于 Alacritty 的 `-ic` PATH 初始化（`~/.zshrc` 经 symlink 指向 `~/.config/zsh/.zshrc`）。仓库中 `dot_config/fish/`（部署后为 `~/.config/fish/`）提供：`config.fish` 在 interactive 时初始化 Starship 与 zoxide，`fish_plugins`（13 插件）声明插件清单，fisher 将插件安装于 `~/.config/fish/fisher`（`fisher_path`，退出 chezmoi 管理域），`config.fish` 把其 functions/completions/conf.d 注入搜索路径；`conf.d` 六文件分层（00_env/01_activate/10_sys/20_dev/21_k8s/22_rev）承载环境与别名，可调用大函数（update-all、onproxy、y、serve 等 18 个）在仓库 `functions/` 惰性加载（首次调用才 source），`completions/` 含 kubecolor 补全与 OrbStack docker/kubectl/orbctl symlink 补全。Fish 侧已初始化 Starship、zoxide（`config.fish` 的 `zoxide init fish` 与 fzf_zoxide 插件）与 fzf 键位（fzf.fish 插件经 fisher_path 生效，不写入仓库 functions/）；mise 已双侧接入（zsh 侧 `dot_zshrc` 的 `eval "$(mise activate zsh)"` + fish 侧 `conf.d/01_activate.fish` 守卫激活），详见 `dot_config/fish/` 源目录与 [layout.md](layout.md)。

## 双侧别名与运行环境

当 `biome` 在 `PATH` 中时，Fish 的 `format <文件路径>` 会将格式化结果写回文件，单个文件大小上限为 10 MiB。Zsh 未定义该别名，可直接运行 `biome format --write --files-max-size=10485760 <文件路径>`。

Fish 独有的 `pip_tsinghua_mirror 包名` 仅为本次 pip 安装指定清华镜像。

Fish 与 Zsh 共享常用个人别名，包括 Go 6 个、Maven 5 个、pip 5 个、pnpm 5 个、Cargo 6 个、数据库 2 个（共 29 个），以及两套 AI 配置入口名称。`k` 和 `kk` 通过 `kubectl`，安装 `kubecolor` 时两侧均使用彩色包装；未安装时回退到原生 kubectl。`ruff_auto [dir]` 在两侧接受相同目标。

`fishsource` 执行 `exec fish`；`zshsource` 在 zsh 中重新加载配置，在 fish 中执行 `exec zsh`，因为 fish 不能解析 zsh 配置。交互式 Zsh 启用 `rm`/`cp`/`mv` 的 `-i` 别名，删除前或覆盖目标前会提示确认。Fish 中这三个别名仍停用。Fish 的应用别名在非交互 fish 中也定义，覆盖常见系统命令的别名仅在交互 shell 定义；Zsh 的个人别名由交互式 `.zshrc` 加载。两侧还共享代理回环豁免和编辑器默认值守卫。

共享别名归一化后必须取值等价，引号风格、`${HOME}` 与 `~`、`$PWD` 的引用方式、`$fish_pid` 与 `$$` 的写法差异都落在归一化范围内。`zshsource` 在两侧有不同的定义，`rm`/`cp`/`mv` 仅在 Zsh 定义为别名。`docs/validation/check.py` 中的 `test_shell_alias_inventory_parity` 校验此约定。

非 alias 的 update-all 输出细节、Rust 目标名和 fzf 生态集成仍有差异。可通过 `python3 docs/validation/check.py --strict` 在隔离环境检验别名清单及实际参数转发。
