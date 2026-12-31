# Shell 栈：Zsh / Zim / Starship / Fish

**先确认当前运行的 shell，再改对应配置。** Ghostty 直接启动登录 Zsh（`command = direct:/bin/zsh -l`）；Alacritty 用交互式 Zsh 启动 tmux，但窗格里的 shell 由 tmux 选择；kitty 的本地配置示例指定 Fish。三者的入口见[终端配置](terminals.md)。

[文档索引](../README.md) · [Zsh 函数速查](../dot_config/zsh/README.md) · [维护指南](maintenance.md)

[启动异常](#启动链路) · [别名失效](#双侧别名与运行环境) · [选择器异常](#fzf-集成要点fzfzsh) · [更新后验证](#更新与验证)

## 双侧别名与运行环境

| 要做什么 | Zsh | Fish |
| --- | --- | --- |
| 重新加载或切换到 Zsh | `zshsource` 重新读取 `~/.zshrc` | `zshsource` 执行 `exec zsh`，替换当前进程 |
| 启动新的 Fish | `fishsource` 执行 `exec fish` | 同左，替换当前进程而非重复加载配置 |
| 修改开发快捷命令 | [aliases.zsh](../dot_config/zsh/aliases.zsh) | [20_dev.fish](../dot_config/fish/conf.d/20_dev.fish) |
| 修改 Kubernetes 入口 | `aliases.zsh` 定义别名，[sdk.zsh](../dot_config/zsh/sdk.zsh) 提供着色和补全 | [21_k8s.fish](../dot_config/fish/conf.d/21_k8s.fish) |

交互式 Zsh 和 Fish 均启用 `rm`/`cp`/`mv` 的 `-i` 确认。Fish 的应用别名在非交互 fish 中也定义，覆盖常用系统命令的别名则仅在交互模式定义。

- **目录操作**：两侧都能用 `mkcd <目录>` 创建目录并进入，或用 `mkcode <目录>` 创建目录并调用 VS Code 的 `code` 命令打开。已有目录也可用。需要独立的临时目录时，运行 `mktd` 创建并进入。
- **开发命令**：两侧共享 Go、Maven、pip、pnpm、Cargo 和数据库快捷别名（共 29 个）。`ruff_auto [dir]` 默认处理当前目录。Fish 独有的 `pip_tsinghua_mirror 包名` 仅为本次安装指定清华镜像。
- **Kubernetes**：`k` 调用 `kubectl`，`kk` 调用 `kubectl krew`。两侧都在 `kubecolor` 可用时着色，否则使用原生 `kubectl`。别名存在不代表工具已安装。
- **环境变量**：两侧仅在 `LANG`、`EDITOR`、`VISUAL` 未设置或为空时设置默认值，依次为 `zh_CN.UTF-8`、`nvim`、`nvim`。若语言与预期不同，先检查上游：Ghostty 和 Alacritty 都显式传入 `LANG=zh_CN.UTF-8`。

## Starship 提示符（机器本地 starship.toml）

**换机时单独迁移 `~/.config/starship.toml`。** 仓库只配置启动方式，不分发提示符样式。若 `starship prompt` 能渲染但外观不同，先核对本地文件；只有图标缺失时，检查[终端字体](terminals.md#字体安装与校验)。

Zsh 有两个入口：Zim 的 `joke/zim-starship --if-command starship` 和 `dot_zshrc` 中显式的 `starship init zsh`。切换提示符时要同时检查两处。Fish 则在交互式 `config.fish` 中执行 `starship init fish`。

## fzf 集成要点（fzf.zsh）

Zsh 的快捷键、候选列表和预览都在 [fzf.zsh](../dot_config/zsh/fzf.zsh)。先区分是**进不了选择器**、**列表缺项**，还是**选中后动作不对**。

### 全局键位与选项

- **命令行中**：`Ctrl-R` 查历史，`Ctrl-T` 选文件，`Alt-C` 切目录。
- **普通选择器中**：`Tab` / `Shift-Tab` 切换多选，`Ctrl-P` 切换预览，`Ctrl-Y` 复制当前项，`Ctrl-G` 用 `$EDITOR` 打开当前项。编辑器在加载配置时确定；改了 `$EDITOR` 后需重新加载。`Ctrl-E` 的 VS Code 绑定未启用。

### 文件/目录列表命令

默认搜索和 `Ctrl-T` 共用文件列表；`Alt-C` 单独列目录。安装了 `fd` 时两者都限制为五层并应用排除清单，只有文件列表显式包含隐藏项。没有 `fd` 时改用 `rg`，目录由文件路径推导，因此空目录不会出现。预览文件用 `bat`，预览目录用 `lsd`。

### 前缀探测与缓存

快捷键失效时，先用 `command -v fzf` 确认实际执行的程序。模块依次探测 `/opt/homebrew/opt/fzf`、`/usr/local/opt/fzf`、`~/.fzf`、`/usr`，只把缺少的 `bin` 目录**追加**到 `PATH`，不会覆盖排在前面的版本。

`${ZDOTDIR:-$HOME}/.cache/zsh/fzf_prefix` 缓存安装前缀；缓存指向的程序不可执行时会重新探测。Zim 的 `zimfw/fzf` 初始化键位和补全，`fzf.zsh` 负责搜索和预览选项。

### fzf-tab

若只有按 `Tab` 补全时异常，检查 Zim 是否在 `completion` 之后加载了 `Aloxaf/fzf-tab`。普通 fzf 动作用 `sh -c`，补全预览需要 Zsh 语法，因而在 `fzf-flags` 中单独指定 `zsh -f -c`。这里 `Tab` 表示接受当前项，而非多选。

### 交互函数

搜正文用 `frg`，切换 tmux 会话用 `ftm`，查看端口占用用 `flnet`。参数、依赖和发送进程信号前的注意事项见 [Zsh 函数速查](../dot_config/zsh/README.md#函数速查)。

## 启动链路

`~/.zshrc` 和 `~/.zimrc` 分别链接到 `~/.config/zsh/` 下的同名文件。排查启动顺序时，从 [dot_zshrc](../dot_config/zsh/dot_zshrc) 依次检查：

1. **历史与 Zim**：历史写入 `${ZDOTDIR:-$HOME}/.zsh_history`，不会自动迁移 `.zhistory`。历史容量先于 Zim 设置，`environment` 模块可能覆盖它；用 `echo "$HISTSIZE $SAVEHIST"` 查看最终值。
2. **路径与初始化**：Zim 先加载，随后才补齐 `~/bin`、Homebrew、`/usr/local/bin` 和 `~/.local/bin` 等目录。因此要启用 `zimfw/homebrew`，启动前 `PATH` 就得能找到 `brew`。`zoxide`、`mise`、`starship` 各自成功生成初始化脚本后才执行；接着按目录是否存在补入 Cargo 和 rustup 路径。
3. **个人模块**：按 `aliases.zsh` → `fzf.zsh` → `sdk.zsh` 顺序逐文件加载。前者先导出编辑器供 `Ctrl-G` 使用，最后一个模块依赖 Zim 已初始化的补全系统。末尾另设 `PNPM_HOME` 及其 `bin` 路径。

## Zim 模块清单（dot_config/zsh/dot_zimrc）

修改插件请编辑 [dot_zimrc](../dot_config/zsh/dot_zimrc)，不要改生成的 `~/.zim/init.zsh`。首次启动缺少 `zimfw.zsh` 时会尝试下载；`init.zsh` 缺失或不比 `.zimrc` 新时，启动脚本会尝试安装缺失模块并重建它。

补全按 `zsh-completions` → `completion` → `fzf-tab` 加载。当前高亮由 `fast-syntax-highlighting` 提供，不是 `zsh-syntax-highlighting`；提示符只启用方案 B，其他方案均为注释。排查插件冲突时以生效的 `zmodule` 行及其条件为准。

## Fish 的角色

[23_fzf.fish](../dot_config/fish/conf.d/23_fzf.fish) 提供与 Zsh 相同的搜索、预览和八个辅助函数。交互启动时在 Fisher 之后加载 `fzf --fish`，用 `bind ctrl-r`、`bind ctrl-t` 和 `bind alt-c` 检查绑定。Tab 仍由 Fish 原生补全处理。

两侧均可用 `gwl` 列出 Git 工作树，用 `scr` 启动投屏。Fish 兼容 `scrcpyd`。`bak file.txt` 生成 `file_YYYYmmdd_HHMMSS.txt`，同名备份已存在时跳过。

Fish 不读取 Zsh 模块。若切换后只有插件快捷键缺失，先确认已安装 Fisher，再在 Fish 中运行 `fisher update`，根据 [fish_plugins](../dot_config/fish/fish_plugins) 安装或更新 `fzf.fish`、`fzf_zoxide.fish` 等插件。

- [config.fish](../dot_config/fish/config.fish) 从 `~/.config/fish/fisher` 加载插件的函数、补全和启动脚本；交互模式下再初始化 Starship 和 zoxide。不要把插件副本放进仓库的 `functions/`。
- [conf.d](../dot_config/fish/conf.d) 按编号组织环境、mise 激活、系统命令、开发、Kubernetes 和逆向工具。[functions](../dot_config/fish/functions) 中的 `update-all`、`onproxy`、`y`、`serve` 等函数按需加载；[completions](../dot_config/fish/completions) 包含 kubecolor 补全和指向 OrbStack 的链接。

## 更新与验证

### 包管理更新函数（aliases.zsh）

只更新 Zim 模块用 `update-all zimfw`。要选择多个目标，直接传给 `update-all`；不要传给 `auto-update`，它会尝试开启代理并执行全量更新。两侧都接受 `rustup` 和 `pnpm`，Fish 兼容旧名称 `rust`。更多更新选项见[开发工具链](dev-tools.md)。

改动共享别名后，在仓库根目录运行 `python3 docs/validation/check.py --strict`。`test_shell_alias_inventory_parity` 会归一化引号、家目录和进程 ID 等写法再比较两侧定义；`zshsource`、文件操作确认等差异需显式登记。手动检查见[维护指南](maintenance.md)。
