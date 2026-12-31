# Zsh 函数与依赖速查

**改命令看 [aliases.zsh](aliases.zsh)，改选择器看 [fzf.zsh](fzf.zsh)，改工具链路径和补全看 [sdk.zsh](sdk.zsh)。** 三者按此顺序加载：先确定 `$EDITOR`，再绑定 `Ctrl-G`，最后注册依赖 Zim 的补全。目标环境为 Apple Silicon macOS、Homebrew（`/opt/homebrew`）和 Zsh 5.9。

[文档索引](../../README.md) · [Shell 启动链路](../../docs/shell.md) · [维护指南](../../docs/maintenance.md)

命令已加载但执行失败时，先查[使用限制](#注意事项)。若提示找不到外部程序，再核对[依赖清单](#依赖清单)。

## 函数速查

| 任务 | 调用 | 结果与限制 |
| --- | --- | --- |
| 搜索正文 | `frg 模式` | `rg` 搜索，`bat` 预览，回车用 `nvim` 跳到匹配行。行号须为正整数；文件名含冒号时定位不可靠。 |
| 找大文件 | `find_large_files [大小]` | 默认列出大于 `100M` 的文件，优先用 `fd`，缺失时回退 `find`。 |
| 切换 tmux 会话 | `ftm [会话名]` | 无参用 fzf 从已有会话中选；给定名称时可新建。已在 tmux 内则切换客户端，不嵌套会话。 |
| 查看文件占用 | `flf`、`flnet`、`fluser [用户]` | 从 `lsof` 结果中分别浏览打开的文件、网络连接或指定用户的文件；用户默认为自己。 |
| 发送信号 | `fkill [信号]`、`flkill` | 分别从 `ps` 和 `lsof` 选择进程。**`fkill` 默认发信号 9，`flkill` 固定发信号 9**；只想查看时用上一行。 |
| 切换目录 | `y [参数…]` | Yazi 成功退出后，切换到最后浏览的有效目录。 |
| 修复 Python 代码 | `ruff_auto [目录]` | 先自动修复 lint 问题，再格式化；默认直接修改当前目录下的代码。 |
| 并行构建或处理输入 | `makes [参数…]`、`xargsp [参数…]` | 为 `make` 或 `xargs` 分配约一半 CPU，至少一个并行任务。 |
| 启动 Android 工具 | `jdx [参数…]`、`scr [参数…]` | 在后台启动 `jadx-gui` 或 `scrcpy`，丢弃标准输出与错误输出。 |
| 切换终端代理 | `onproxy`、`ofproxy` | 设置或清除当前 shell 的代理及回环豁免变量，不启动代理服务。 |
| 选择更新范围 | `update-all [目标…]`、`auto-update` | 前者无参时全量更新；后者先尝试 `onproxy`，再全量更新，不转发目标参数。 |

### 按需更新

例如，`update-all mise zimfw` 只更新指定目标。可选目标为 `brew`、`zimfw`、`tldr`、`mise`、`rustup`、`uv`、`pnpm`、`pi`。`update-all` 在执行前校验全部名称：拼错目标会直接退出，不会先更新一部分。

命令未安装时跳过，不计入失败；即使全部跳过也会返回成功，因此要看结尾的统计。某项执行失败时会显示错误摘要、继续其他任务，最后返回非零。缺少 `buo/homebrew-cask-upgrade` 时只跳过 `brew cu` 步骤。更多更新范围和跨 shell 差异见[开发工具链](../../docs/dev-tools.md)。

## 注意事项

1. **`uv_resync` 是禁用的注释模板。** 若启用，Zsh 版本会在检查 `uv` 后删除 **`$HOME/.venv` 和 `$HOME/uv.lock`**，再执行 `uv sync`；[Fish 模板](../fish/conf.d/20_dev.fish) 删除的是当前目录下的同名文件。两者不可互换。
2. **发信号前先核对选择。** `fkill` 和 `flkill` 会先验证全部 PID 均为正整数、再去重；任何一项无效都不发送信号。合法 PID 仍可能指向不应终止的进程。
3. **交互式别名会改变系统命令。** `ls` 经 `l` 使用 `lsd`，`top` 使用 `htop`，`rm`、`cp`、`mv` 加上 `-i`。这些确认提示不适用于脚本内直接调用的原生命令。

## 依赖清单

### 启动必需（缺失会导致功能缺失）

| 症状 | 先检查 |
| --- | --- |
| `Ctrl-R`、`Ctrl-T`、`Alt-C` 不能打开选择器 | 检查 `fzf` 是否可执行、`zimfw/fzf` 是否加载。重复执行 `fzf --zsh` 的输出会覆盖 fzf-tab 的 Tab 绑定。 |
| 选择器可用，只有 `Tab` 补全菜单失效 | [dot_zimrc](dot_zimrc) 中 `completion` 是否先于 `Aloxaf/fzf-tab` 加载。后者由 Zim 管理，要求能找到 `fzf`。 |
| pnpm、Docker、kubectl 都没有补全 | 先检查 Zim 是否完成 `compinit`、提供 `compdef`。`sdk.zsh` 找不到 `compdef` 时跳过相关注册。 |

### 有守卫的可选组件（未安装时静默跳过）

`sdk.zsh` 分别检查 pnpm、Docker、kubectl、kubecolor 和 krew 路径。`k` 别名由 `aliases.zsh` 定义；缺少 `kubecolor` 不影响原生 `kubectl`，缺少 `kubectl` 则无法使用 `k`。

**替换 Docker 或 kubectl 后通常无需清缓存。** 补全缓存在 `${ZDOTDIR:-$HOME}/.cache/zsh/`，按真实程序路径和文件元数据判断是否重建。每个工具有独立文件锁，覆盖检查、生成、发布和加载。等锁超过一秒，或新补全生成、校验失败时，本次启动跳过该工具，不加载不匹配的旧版本。编译字节码时使用最终源码文件名。

### 运行时工具（对应别名/函数调用时才需要）

文件和目录预览分别依赖 `bat`、`lsd`；文件列表优先用 `fd`，缺失时使用 `rg`。`frg` 始终需要 `rg`，并且回车固定打开 `nvim`，与普通选择器的 `Ctrl-G` 不同。`makes` 和 `xargsp` 优先通过 `nproc` 获取 CPU 数，缺失时改用 macOS 的 `sysctl`。其余工具见[安装指南](../../docs/getting-started.md)。

### 环境变量

迁移到另一台机器时，先核对 [dot_zshrc](dot_zshrc) 中的 Homebrew、Cargo、rustup 和 pnpm 路径，再核对 `sdk.zsh` 中的 `GOPROXY`、`GOPATH`、`GOBIN` 和 `ANDROID_NDK_HOME`。Cargo 只在目录存在时添加 `~/.cargo/bin`，不读取 `~/.cargo/env`。

`LANG` 由 `dot_zshrc` 设置，`EDITOR` 与 `VISUAL` 由 `aliases.zsh` 设置，均保留非空的继承值。排查编辑器或路径差异时，请在新的交互式 Zsh 中检查，避免把旧会话继承的值误判为新配置的默认值。
