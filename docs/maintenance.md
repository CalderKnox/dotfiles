# 维护指南

[文档索引](../README.md) · [文件映射](layout.md) · [验证与回归](validation/README.md)

**改配置时编辑源文件，部署前审阅差异，提交前只暂存本次改动。**
`git diff` 回答“仓库改了什么”，`chezmoi diff` 回答“应用后家目录会改什么”。两边都符合预期，才适合把同一份配置同步到其他机器。

| 当前任务 | 下一步 | 完成标准 |
| --- | --- | --- |
| 修改配置 | 找到真实源文件，先跑离线检查，再决定是否部署。 | 检查通过，受影响的功能在目标机可用。 |
| 同步另一台机器 | 先看[变更记录](../CHANGELOG.md)，检查本机差异，再更新源目录。 | 需要保留的内容没有被覆盖，旧配置不再重复加载。 |
| 只更新工具或插件 | 用 `update-all` 指定目标，不必重新部署整套配置。 | 核对实际执行、跳过和失败的目标，不能只看退出码。 |

## 日常修改流程

以下命令以默认源目录和修改 Zsh 入口为例。在同一终端中分步运行，发现意外差异就停下来处理。

**1. 确认起点。** `git status` 检查源目录中已有的工作，`chezmoi status` 检查本机目标差异。同步其他机器时，先处理两边尚未保存的改动，再用 `git pull --ff-only` 更新源目录；只同步时跳过编辑与提交。

```bash
cd ~/.local/share/chezmoi
git status --short
chezmoi status
```

**2. 编辑真实入口。** `~/.zshrc` 对应单行链接模板。要改启动逻辑，应编辑它指向的文件，或直接编辑仓库中的 `dot_config/zsh/dot_zshrc`。

```bash
chezmoi source-path ~/.config/zsh/.zshrc
chezmoi edit ~/.config/zsh/.zshrc
git diff -- dot_config/zsh/dot_zshrc
```

**3. 先验证再预览。** 按下方验收清单运行离线检查。只改文档时无需部署；配置变更则检查所有将被写入的目标，不仅是刚编辑的文件。

```bash
chezmoi diff
```

**4. 确认后应用。** `apply` 会写入真实家目录。完成后再次检查差异，按受影响的组件选择手动验证。

```bash
chezmoi apply
chezmoi diff
```

**5. 按意图提交。** 只暂存本次修改的文件或片段，检查整个暂存区。若还包含无关改动、机器状态或凭据，先不要提交。

```bash
git add -p -- dot_config/zsh/dot_zshrc
git diff --cached --check
git diff --cached
```

每次提交只解决一个问题。提交说明写清动机；行为变更在正文记录验证命令、结果和未验证的范围。

## 常用命令

| 任务 | 命令 | 注意事项 |
| --- | --- | --- |
| 定位源文件 | `chezmoi source-path <目标>`、`chezmoi edit <目标>` | 传入家目录路径。例如 `chezmoi edit ~/.config/nvim/lua/config/options.lua`。 |
| 判断管理范围 | `chezmoi managed`、`chezmoi ignored` | 清单也含目录；按路径核对，不按总数验收。 |
| 检查待应用变更 | `chezmoi status`、`chezmoi diff`、`chezmoi apply --dry-run` | 分别查看概览、内容和试运行结果。 |
| 纳入新文件 | `chezmoi add <文件>` | 先检查内容和权限。需要模板或加密时另行评估 `--template`、`--encrypt`。 |
| 停止管理 | `chezmoi forget <文件>` | 会删除对应源文件，不等于删除家目录中的副本。 |
| 检查环境 | `chezmoi doctor`、`zimfw info` | 后者在 Zsh 中查看 Zim 版本和模块状态。 |
| 重建 Zim 入口 | `zimfw init` | `.zimrc` 变动后通常重启 Zsh 即可；启动逻辑按时间戳判断是否重建 `init.zsh`。 |
| 更新 Zim | `zimfw update`、`zimfw upgrade` | 前者更新模块，后者升级管理器本身。两者都会改变本机状态。 |

## 验收清单

### 源文件离线检查（建议提交前先跑）

从仓库根目录执行。严格模式下跳过用例也算失败，缺少依赖时先按[验证指南](validation/README.md)补齐。

```sh
python3 docs/validation/check.py --strict
```

这一步在隔离的 HOME 中检查源码和配置约定，不会向真实家目录部署，也不运行真实更新器。新增或移除目标时，对照[部署清单](validation/managed-targets.txt)逐项解释差异。涉及性能的改动另看[实验范围](optimization.md)。

### 应用后检查（手动选择，不是离线测试）

以下操作使用**真实家目录**。首次打开交互式 shell 或 Neovim 可能下载插件，终端测试可能打开窗口。只选相关项目，不要整段放进 CI。

**先处理旧版 Fish 配置。** 从旧布局迁移时，检查 `~/.config/fish/conf.d/` 下的 `00_aliases.fish`、`01_dev.fish`、`01_rev.fish`、`02_mise.fish`。源文件删除后，本机旧副本可能仍会加载。确认无独有内容后将旧文件移出 `conf.d/`，再打开新的 Fish 会话。全新安装无需这一步。

**修改 shell 后逐文件解析。** 下面的循环在 Zsh 中运行；给 `zsh -n` 或 `fish -n` 一次传多个脚本，不能保证每个文件都被检查。两组命令分别在子 shell 内执行，失败不会退出当前终端。

```zsh
(
  for f in ~/.config/zsh/{aliases,fzf,sdk}.zsh ~/.config/zsh/.zshrc ~/.config/zsh/.zimrc; do
    zsh -n "$f" || exit 1
  done
)
```

```zsh
(
  for f in ~/.config/fish/config.fish ~/.config/fish/conf.d/*.fish; do
    fish --no-config -n "$f" || exit 1
  done
)
```

**再按组件验证实际行为。** 更新命令会改变安装状态，不能替代以下检查。

| 组件 | 手动检查 | 判断依据 |
| --- | --- | --- |
| Zsh / Zim | `zsh -ic 'type ls df du auto-update update-all; echo "$EDITOR"'`、`zsh -ic 'zimfw info'` | 启动无报错，定义和模块可见。未设置或清空 `EDITOR` 时默认为 `nvim`。 |
| Starship | `starship prompt`、`starship explain` | 提示符能渲染，已启用模块符合预期。 |
| Ghostty | `ghostty +show-config` | 检查实际加载值。CLI 不在 PATH 时使用 `/Applications/Ghostty.app/Contents/MacOS/ghostty`。 |
| Alacritty | `alacritty -e true`，再正常打开一次 | 前者检查启动与解析，覆盖了默认命令；只有正常打开才能验证 tmux `main` 会话。 |
| Neovim | `nvim --headless +qa` | 首次安装完成后启动无加载错误。具体排查见 [Neovim 指南](neovim.md)。 |
| Git | `git config --get core.editor`、`git config --get safe.directory`、`git config --get-regexp proxy` | 确认编辑器、受信任目录和代理与本机需求一致。 |
| mise | `mise doctor`、`mise ls` | 对照[工具声明](../dot_config/mise/config.toml)：Bun、Deno、Go、Bazelisk 使用 `latest`，Node.js 跟踪主版本 `24`，Java 使用 `temurin-21`。 |
| chezmoi | `chezmoi doctor`、`chezmoi diff` | 解释所有残留差异，特别是应用启动后自动写回的文件。 |

## 常见问题（FAQ）

### fzf 找不到 / 快捷键失效

先用 `command -v fzf` 确认可执行文件存在。能找到命令但文件列表为空时，检查 `fd` 或 `rg` 是否可用；只有补全菜单失效时，用 `zimfw info` 检查 `fzf-tab`。

[前缀探测逻辑](../dot_config/zsh/fzf.zsh) 会验证缓存指向的 `bin/fzf` 是否仍可执行，并在失效时重新探测。如果旧安装路径仍然有效但选错了版本，可在 Zsh 中清除缓存并重启：

```zsh
rm -f "${ZDOTDIR:-$HOME}/.cache/zsh/fzf_prefix" && exec zsh
```

### 换了代理端口 / 地址

默认端点是 `127.0.0.1:7890`。更换后同步修改四处，并更新引用该端点的指南，再运行离线检查。

1. [Git](../dot_gitconfig) 的 GitHub HTTPS 专用代理，离线时不自动直连。
2. [SSH](../private_dot_ssh/private_config) 的 `ProxyCommand`，端口探测和 SOCKS5 转发两处都要改。
3. [Zsh 的 `onproxy`](../dot_config/zsh/aliases.zsh) 和 [Fish 的 `onproxy`](../dot_config/fish/functions/onproxy.fish)，负责当前会话的环境变量。

`ofproxy` 只清除 shell 代理变量，不会改写 Git 或 SSH。若 SSH 正常而 Git HTTPS 失败，先核对 `git config --get-regexp proxy`；三条网络路径见[安装指南](getting-started.md)。

### auto-update 与 update-all 的区别

**指定目标用 `update-all`，需要先切换代理再全量更新才用 `auto-update`。** 二者都会实际运行更新器，不会拉取本仓库变更。

| 需求 | 命令 | 行为 |
| --- | --- | --- |
| 只更新指定工具 | `update-all brew mise` | 先验证全部目标名，出现未知名称时不会先更新一部分。 |
| 沿用当前网络环境全量更新 | `update-all` | Zsh 依次处理 `brew`、`zimfw`、`tldr`、`mise`、`rustup`、`uv`、`pnpm`、`pi`。Fish 不含 `pnpm`，Rust 目标名为 `rust`，也接受 `rustup`。 |
| 先启用代理再全量更新 | `auto-update` | 调用 `onproxy` 后委托无参的 `update-all`，不转发目标列表。 |

命令缺失计为跳过，不计入已执行数；全部跳过也可能返回成功。实际更新失败时会汇总失败目标并返回非零。排除原因后只重试失败项即可。各工具的具体更新操作见[开发工具指南](dev-tools.md)。

### Go / Python 路径强绑定个人环境

Zsh 的 [sdk.zsh](../dot_config/zsh/sdk.zsh) 和 Fish 的 [01_activate.fish](../dot_config/fish/conf.d/01_activate.fish) 都设置 `GOPATH=~/.local/share/go`、`GOPROXY=https://goproxy.cn,direct`。如需更换路径或镜像，请两边一起改。`sdk.zsh` 中的 `uv` 镜像示例是注释，不是当前生效的配置。

### `$HOME` 与仓库出现漂移（`diff` 有输出）

差异可能来自刚同步的源文件、本机手改，也可能是工具启动后写回。先对照 `git diff`、最近的提交和 `chezmoi diff`，再决定保留哪一边。

- **需要跨机共享**：把有用内容合并回源文件，重新预览、验证并提交。
- **仅本机需要**：备份后迁到应用支持的本地覆盖文件，确认它不再属于管理目标。
- **确认可丢弃**：审阅完整差异后再运行 `chezmoi apply`，不要用全量应用试探冲突结果。

### .chezmoiignore 生效范围

先区分两种问题：`git status` 看不到新文件，用 [git check-ignore](dev-tools.md#新文件未出现在-git-status-中) 定位项目或全局规则；`chezmoi diff` 里没有目标，查 [.chezmoiignore](../.chezmoiignore) 的目标名规则和 `chezmoi ignored`。

- 精确排除项包括 `.config/fish/fish_variables`、`.codex/config.toml`、`.claude/settings.json`。`.orca/`、`.vscode/` 另有防御性规则。
- 要覆盖嵌套路径，用 `**/` 前缀，例如 `**/*auth.json*`、`**/hosts.yml`。修改规则后用离线套件中的 `test_hygiene_rules_exclude_nested_targets` 检查嵌套样例。
- Pi 的部署规则只排除已知运行时路径。Git 默认只跟踪四份配置，不代表其余本地源文件都不会部署。详见[文件映射](layout.md)。

新增 Markdown 指南时请更新[根目录文档索引](../README.md)。`docs/` 不随配置部署，因此应在源目录中查阅和验证。

### 关于历史上的 `baseline` 标签

本仓库没有名为 `baseline` 的恢复点。旧版 conda、WezTerm 等配置来自更早的 `zsh-config` 仓库，请查原仓库历史，不要在此补建同名标签。
