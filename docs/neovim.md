# Neovim：LazyVim 配置

[文档索引](../README.md) · [安装与首次启动](../dot_config/nvim/README.md) · [开发工具链](dev-tools.md)

**要跨机器保留编辑行为，修改 `dot_config/nvim/`；要更新或恢复插件，在目标机操作。** chezmoi 将静态配置部署到 `~/.config/nvim/`，不分发插件或 `lazy-lock.json`。因此，同一份配置在两台机器上可能加载不同版本的插件。

[定位配置](#本地配置) · [判断更新范围](#插件与更新边界) · [验证结果](#验证)

## 本地配置

| 想改什么 | 从哪里改 | 当前行为 |
| --- | --- | --- |
| 编辑选项与 Python LSP | [options.lua](../dot_config/nvim/lua/config/options.lua) | 选择 Pyrefly；第 120 列仅作参考线；禁用 modeline |
| 退出插入模式的快捷键 | [keymaps.lua](../dot_config/nvim/lua/config/keymaps.lua) | 在插入模式连按 `jk` 等同于按 `Esc` |
| 光标行高亮 | [autocmds.lua](../dot_config/nvim/lua/config/autocmds.lua) | 仅在普通模式高亮，切换窗口时重新判断 |
| 语言支持及其他 LazyVim extras | [lazyvim.json](../dot_config/nvim/lazyvim.json) | 声明启用的功能；若用 `:LazyExtras` 修改，先核对目标文件差异，再把需要的变更合回源文件 |
| 插件与覆盖项 | [lua/plugins/](../dot_config/nvim/lua/plugins/) | 使用 Gruvbox，扩展 Mason 工具清单，关闭 Sidekick 的下一步编辑建议（NES） |

维护高亮逻辑时不要只监听 `InsertLeave`：按 `Ctrl-C` 退出插入模式不会触发它。当前实现监听 `ModeChanged` 和 `WinEnter`，按窗口更新 `cursorline`，重新加载时清空旧回调。

## 插件与更新边界

**更新前若需要回退，先备份本机的 `lazy-lock.json`。** `:Lazy restore` 读取的是现有锁文件；`:Lazy update` 会改写它，切换 dotfiles 的 Git 提交也不会找回旧锁文件。

| 目标 | 操作 |
| --- | --- |
| 只查看插件状态 | `:Lazy`。后台检查已开启，但不弹出更新通知 |
| 更新插件并记录新版本 | `:Lazy update` |
| 回到已保存的插件版本 | 先放回对应的 `lazy-lock.json`，再执行 `:Lazy restore` |
| 同时安装缺失插件、清理多余插件并更新 | `:Lazy sync` |

[插件加载配置](../dot_config/nvim/lua/config/lazy.lua)先导入 LazyVim 默认插件，再导入本地规格。Shell 的 `update-all` 不更新这些插件。若插件已加载但语言工具缺失，另查 [Mason 工具清单](../dot_config/nvim/lua/plugins/mason.lua)、对应语言 extra 和外部 registry 的可用性。

## 验证

在仓库根目录运行[离线验证](validation/README.md)：

```sh
python3 docs/validation/check.py --strict
```

- [源码检查](validation/check.py)用 `luac` 和 Neovim 的 LuaJIT 分别编译每个 Lua 文件，并检查布局、extras 和映射声明。增删 extras 或键位时，同步核对测试中的数量约束。
- [运行时检查](validation/runtime_checks.py)用 `nvim --headless -u NONE -i NONE -n` 单独加载本地配置，模拟实际按键、切换窗口和重复加载，并断言选项、映射和插件规格。

**离线通过不代表插件可用。** 测试不执行首次启动，也不连接 Mason 或 LSP。涉及这些功能时，在目标机正常启动 `nvim`，运行 `:checkhealth`，再打开对应语言的文件验证。版本差异与运行时写回见[兼容性说明](optimization.md)。
