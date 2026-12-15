# 终端：Ghostty（主力）、Alacritty（备用）与 kitty

[文档索引](../README.md) · [Shell 启动链路](shell.md) · [安装步骤](getting-started.md)

三套配置可独立安装、互不依赖；Ghostty 与 Alacritty 使用 `JetBrainsMonoNL Nerd Font Mono`，kitty 使用 `JetBrainsMono Nerd Font Mono`。Ghostty 为日常主力（支持热重载、Quick Terminal），Alacritty 为轻量备用，kitty 仅以增量个人配置 `kitty.local.conf` 入库作参考、不部署（目标机文件机器本地维护，在新机生成的默认 `kitty.conf` 末尾 `include` 引入即可，见下文）。各入口的 shell 配置为：Ghostty `command = direct:/bin/zsh -l`、Alacritty 经 Zsh 启动 `tmux`、kitty `shell = fish`；tmux 不覆盖 `default-shell` / `default-command`，由 tmux 根据启动环境选择默认登录 shell（终端模拟器使用固定路径）。

> **分工**：本文件只解释终端模拟器自身的配置思路与日常使用，不重复具体数值。提示符与配色方案的完整定义（Starship `catppuccin_mocha`、powerline 格式与各段样式）见 [shell.md — Starship 提示符](shell.md#starship-提示符机器本地-starshiptoml)。所有实际配置值（字体、透明度、键位、配色等）一律以源文件为唯一权威：Ghostty 见 `dot_config/ghostty/config`，Alacritty 见 `dot_config/alacritty/alacritty.toml`，kitty 见 `dot_config/kitty/kitty.local.conf`。

---

[TOC]

## Ghostty — `dot_config/ghostty/config`

部署到 `~/.config/ghostty/config`。查看最终生效值用 `ghostty +show-config`（`--default --docs` 可对照默认值）；CLI 默认不在 PATH，需在 Ghostty 菜单 → "Install CLI tool" 安装，或用全路径 `/Applications/Ghostty.app/Contents/MacOS/ghostty`。

- **启动即 Zsh 登录 shell**：`command = direct:/bin/zsh -l`（direct 模式不经 shell 再解析；`working-directory = ~/workspaces` 设置初始目录，`window-inherit-working-directory = true` 使新窗口继承当前目录）。
- **外观与 macOS 集成**：Gruvbox Dark 主题、JetBrainsMonoNL Nerd Font Mono、毛玻璃与窗口装饰策略；具体数值（透明度、字号、padding、光标样式等）见源文件。
- **键位**：基本沿用 Ghostty 默认，并叠加若干自定义绑定（标签 / 分屏 / 字号 / Quick Terminal 等）；完整 `keybind` 列表以源文件为准。
- **安全与剪贴板**：允许系统剪贴板读写并启用粘贴保护；paste protection 与 bracketed-paste 安全处理均由源配置启用。
- **Quick Terminal**：顶部下拉、失焦自动收起，并显式设置 `quick-terminal-animation-duration = 0.12`。
- **性能与存储**：`window-save-state = always`；`scrollback-limit` 与 `image-storage-limit` 均不再显式赋值，改由 Ghostty 1.3.1 默认决定（每 surface 10,000,000 字节；图像每屏幕 320,000,000 字节，取消注释即回落旧的 256 MiB 上限）。

> 历史上曾存在重复赋值的键，已按 Ghostty「末次赋值生效」语义去重为单次赋值，实际行为不变。

## Alacritty — `dot_config/alacritty/alacritty.toml`

轻量备用，使用 Catppuccin Mocha 配色（Ghostty 使用 Gruvbox Dark；Dracula 调色板整块注释保留为模板），与 Ghostty 互为独立配置，切换无需改另一文件。

- **启动即 tmux（无则新建，有则 attach）**：`alacritty.toml` 顶部配置如下；`-A` 会在 `main` 会话不存在时新建，存在时直接 attach。使用 tmux 的绝对路径可避免从 Dock/Finder 启动时因 GUI 启动环境尚未经过交互式 Zsh 的 Homebrew `PATH` 收敛而立即退出。

  ```toml
  [terminal.shell]
  program = "/bin/zsh"
  args = ["-ic", "exec /opt/homebrew/bin/tmux new -A -s main"]
  ```

  仅右 Option 作 Alt 等键盘策略与 Ghostty 一致。
- **PATH**：Alacritty 不覆盖 `[env] PATH`；启动命令使用 tmux 的绝对路径，避免 GUI 启动环境尚未包含 Homebrew 目录时连 tmux 本身都找不到。`-ic` 让 Zsh 读取 `~/.zshrc`、完成 PATH 收敛后再以绝对路径 `exec` tmux，使 tmux server 与 TPM/Catppuccin 脚本继承 Homebrew `PATH`。
- **字体**为 JetBrainsMonoNL Nerd Font Mono、`size = 16`；Ghostty 使用相同字体族。
- **配色**：活跃调色板为 Catppuccin Mocha（`colors.primary / normal / bright` 的 `#1e1e2e` / `#f38ba8` 系列）；Dracula 块整体注释保留，需要时取消注释切换。实际 hex 值以源文件 `alacritty.toml` 的 `[colors]` 为准。
- **键位**：复用交给 tmux，故屏蔽 `Cmd+T` / `Cmd+N`、保留 `Cmd+Enter` 切换全屏；其余自定义绑定见源文件。
- **编辑器 schema**：文件头的 `#:tombi schema.strict = false` 与 `# schema: <URL>` 注释是面向 Tombi 的编辑器指令；这表示源文件意图提供 schema 与宽松校验提示，但需由目标编辑器支持。它们不是 Alacritty 的 `[[schemas]]` 配置项，Alacritty 将其作为注释忽略。

## kitty — `dot_config/kitty/kitty.local.conf`（仅仓库参考，不部署）

仓库中的 `kitty.local.conf` 仅入库作参考、**不部署**：`.chezmoiignore` 的 `**/*.local.*` 已将其排除（`chezmoi ignored` 含 `.config/kitty/kitty.local.conf`，`chezmoi managed` 不含该文件）。目标机的 `~/.config/kitty/kitty.local.conf` 为机器本地维护文件，新机需从仓库版本手工拷贝或自建，并在 kitty 首次启动生成的 `~/.config/kitty/kitty.conf` 末尾手工添加一行 `include kitty.local.conf` 引入（kitty 不会自动读取该文件名；仓库有意不含 `kitty.conf`，避免整份覆盖上游默认值，此操作一次即可）。之后可用 `Cmd+,`（`edit_config_file`）编辑、`Ctrl+Cmd+,`（`load_config_file`）热重载。

- **启动即 Fish**：`shell = /opt/homebrew/bin/fish --login --interactive`（默认取自 `$SHELL`/passwd，本机为 zsh，故显式固定为 Fish，kitty 单独固定为 Fish；tmux 保留默认登录 shell）。
- **字体与外观**：JetBrainsMono Nerd Font Mono、Catppuccin Mocha 配色、powerline 标签栏与 minimal 边框；具体数值见源文件。
- **布局**：`enabled_layouts splits:split_axis=horizontal,*` 让方向分屏快捷键在新标签默认的 splits 布局中生效，并保留其他布局。
- **键位**：`Cmd+T` 在 `~/workspaces` 开新标签页、`Cmd+D` / `Cmd+Shift+D` 横纵分屏、`Cmd+Shift+Enter` 在相邻位置开窗、`Cmd+1`–`Cmd+9` 标签跳转等；完整 `map` 列表以源文件为准。

## tmux 插件初始化

新分屏和窗口使用 `%`、`"`、`c` 绑定从当前 pane 目录打开，避免回落到启动目录。

`dot_tmux.conf` 先选择 TPM 根目录并在可用时加载 Catppuccin，再构造 status-right，最后运行 TPM 以让 tmux-cpu/tmux-battery 替换占位符。选择规则避免只有 TPM 的目录覆盖包含 Catppuccin 的插件根：若 XDG 目录只有 TPM，而 `~/.tmux/plugins` 同时具备 TPM 与 Catppuccin，则使用传统目录；两个位置都具备这两者时仍优先 XDG。CPU/RAM/battery 不是全部由 Catppuccin 独立提供：RAM 使用已安装 `tmux-cpu` 的 `ram_percentage`。首次使用时，TPM 本身必须先通过上游说明安装到 `~/.config/tmux/plugins/tpm` 或 `~/.tmux/plugins/tpm`；配置里的 `prefix+I` 只能在 TPM 已存在时安装插件，不能安装 TPM 自身。重载会去重 terminal-overrides/features，不会不断追加相同能力。

## 字体安装与校验

```bash
brew install --cask font-jetbrains-mono-nerd-font
ghostty +show-config            # 查看 Ghostty 最终生效值（CLI 需先经 Ghostty 菜单 "Install CLI tool" 安装，
                                #   或用全路径 /Applications/Ghostty.app/Contents/MacOS/ghostty）
ghostty +show-config --default --docs | grep -E "font-family|theme|background-opacity"
alacritty --help | head         # 确认 Alacritty 可执行
```

Ghostty、Alacritty 与 kitty 配置均要求 Nerd Font 变体——Starship 提示符与 `lsd`（含 fzf 预览）等工具依赖其中的图标字形（powerline 箭头、OS logo、目录图标）。Starship 渲染细节与调色板说明见 [shell.md](shell.md)。
