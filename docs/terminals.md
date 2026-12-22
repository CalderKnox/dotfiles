# 终端：Ghostty（主力）、Alacritty（备用）与 kitty

**日常用 Ghostty；想回到同一个 tmux 会话用 Alacritty；想单独用 Fish，可手动启用 kitty 示例。** 三者互不依赖，按需安装即可。

[文档索引](../README.md) · [安装步骤](getting-started.md) · [Shell 启动链路](shell.md)

[TOC]

| 入口 | 启动后进入 | 配置归属 |
| --- | --- | --- |
| Ghostty | 登录 Zsh，首个工作目录为 `~/projects` | chezmoi 部署 [config](../dot_config/ghostty/config) |
| Alacritty | tmux 的 `main` 会话，无则新建，有则 attach | chezmoi 部署 [alacritty.toml](../dot_config/alacritty/alacritty.toml) |
| kitty | 交互式登录 Fish | 手工引入 [kitty.local.conf](../dot_config/kitty/kitty.local.conf)，不随 `apply` 部署 |

## 字体安装与校验

新机先安装 `brew install --cask font-jetbrains-mono-nerd-font`。Ghostty 和 Alacritty 选用 `JetBrainsMonoNL Nerd Font Mono`，kitty 示例选用 `JetBrainsMono Nerd Font Mono`，注意前两者名称中的 `NL`。

如果 `lsd` 和提示符都出现方框，先核对终端实际使用的字体。如果图标正常、只有提示符布局不同，检查[机器本地的 Starship 配置](shell.md#starship-提示符机器本地-starshiptoml)，不必改终端主题。

## Ghostty — `dot_config/ghostty/config`

打开 Ghostty 后，用 `Cmd+T` 新建标签页，`Cmd+D` 向右分屏，`Cmd+Shift+D` 向下分屏，`Cmd+Option+方向键` 移动焦点。`Ctrl+反引号` 全局切换顶部的 Quick Terminal；失焦自动收起，动画设置为 `quick-terminal-animation-duration = 0.12`。

**若启动目录或外观不符，先看生效配置。** 在 Ghostty 菜单选择 “Install CLI tool”，或用 `/Applications/Ghostty.app/Contents/MacOS/ghostty` 代替下列 `ghostty`：

```bash
ghostty +show-config                  # 当前生效值
ghostty +show-config --default --docs # 对照当前版本的默认值和说明
```

核对 `~/.config/ghostty/config` 时注意以下区别：

- `command = direct:/bin/zsh -l` 直接启动登录 Zsh。`working-directory` 指定初始目录，但新窗口会继承当前目录，且配置启用了窗口状态保存。
- 终端主题是 **Gruvbox Dark**。仅右 Option 作为 Alt；选中文字即复制到系统剪贴板。配置允许剪贴板读写，同时开启粘贴保护。
- `scrollback-limit` 和 `image-storage-limit` 均未显式设置，实际限制随 Ghostty 版本而定。

## Alacritty — `dot_config/alacritty/alacritty.toml`

**窗口刚打开就退出时，先确认 `/opt/homebrew/bin/tmux` 存在且可执行。** `alacritty --help` 只能证明 Alacritty 可运行，不能验证下面的启动命令：

```toml
[terminal.shell]
program = "/bin/zsh"
args = ["-ic", "exec /opt/homebrew/bin/tmux new -A -s main"]
```

从 Dock 或 Finder 启动时，环境里未必有 Homebrew 路径。`-ic` 让 Zsh 先读 `~/.zshrc`，为新启动的 tmux 服务及插件准备 `PATH`，再以绝对路径执行 tmux。Alacritty 不在 `[env]` 覆盖 `PATH`。**这个 Zsh 只是启动入口**：[dot_tmux.conf](../dot_tmux.conf) 没有设置 `default-shell` 或 `default-command`，窗格不一定运行 Zsh。

窗口和分屏交给 tmux 管理，`Cmd+T`、`Cmd+N` 已禁用，`Cmd+Enter` 切换全屏。与 Ghostty 一样，仅右 Option 作为 Alt。当前配色为 Catppuccin Mocha；Dracula 仅是注释模板。文件头的 `#:tombi schema.strict = false` 和 `# schema:` 是编辑器提示，不是 Alacritty 配置项。

## tmux 插件初始化

1. **先装 TPM 本身。** 按 [TPM 安装说明](https://github.com/tmux-plugins/tpm#installation) 安装到 `~/.config/tmux/plugins/tpm` 或 `~/.tmux/plugins/tpm`。`prefix+I` 不能安装 TPM 自身。
2. **再安装声明的插件。** 在 tmux 中按 `prefix+r` 重读 `~/.tmux.conf`，再按 `prefix+I`（大写 I）。安装完成后再重载一次，让主题和状态栏生效。
3. **验证窗口与分屏。** 按前缀键后，`c` 新建窗口，`%` 左右分屏，`"` 上下分屏；三者都沿用当前窗格目录。

**状态栏缺项时先核对插件目录。** 配置尊重已有的 `TMUX_PLUGIN_MANAGER_PATH`。未指定时优先选 `~/.config/tmux/plugins/`；若这里只有 TPM，而 `~/.tmux/plugins/` 同时有 TPM 和 Catppuccin，就选后者。两处齐全时仍优先前者。

[dot_tmux.conf](../dot_tmux.conf) 先加载可用的 Catppuccin 主题，再构造 `status-right`，最后运行 TPM。主题负责样式，`tmux-cpu` 提供 CPU 和 RAM（`ram_percentage`），`tmux-battery` 提供电池数据。重载时不会重复追加相同的终端能力。

## kitty — `dot_config/kitty/kitty.local.conf`（仅仓库参考，不部署）

**`chezmoi apply` 后看不到 kitty 设置是预期行为。** [`.chezmoiignore`](../.chezmoiignore) 的 `**/*.local.*` 排除了这个文件，仓库也不提供主配置 `kitty.conf`。

1. 确认 `/opt/homebrew/bin/fish` 可执行。将示例复制到 `~/.config/kitty/kitty.local.conf`，或自行创建本地版本。示例指定 `shell /opt/homebrew/bin/fish --login --interactive`。
2. 在 `~/.config/kitty/kitty.conf` 末尾添加一次 `include kitty.local.conf`，保留原有主配置。重新打开 kitty；此后可用 `Cmd+,` 编辑，`Ctrl+Cmd+,` 重载。
3. 用 `Cmd+T` 在 `~/workspaces` 新建标签，`Cmd+D` / `Cmd+Shift+D` 分屏，`Cmd+Shift+Enter` 在相邻位置打开窗口。`Cmd+1` 至 `Cmd+8` 跳转指定标签，`Cmd+9` 跳到最后一个。

示例使用 Catppuccin Mocha 和 powerline 标签栏，默认布局为 `splits`，保留其他布局。与前两种终端不同，kitty 示例将**左** Option 作为 Alt。
