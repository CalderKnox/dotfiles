# 开发工具链：git / gh / mise / codex / pi agent

[文档索引](../README.md) · [维护指南](maintenance.md) · [验证与回归](validation/README.md)

**`chezmoi apply` 同步配置，不安装工具，也不迁移登录状态。** 换机时，先核对 Git 身份和 GitHub 连接方式，再安装 mise 声明的工具。`gh` 登录与 Codex 配置留在本机；Pi 会同步四份配置，但不会因此获得隔离环境。

[Git 身份与提交范围](#git--dot_gitconfig--gitconfig) · [GitHub 登录](#github-cli--gh) · [工具版本](#mise--dot_configmiseconfigtoml) · [Codex](#codex--dot_codexconfigtoml) · [Pi](#pi-coding-agent--dot_pi)

## Git — `dot_gitconfig` → `~/.gitconfig`

应用前先检查 [Git 配置](../dot_gitconfig) 中的 `user.name`、`user.email` 和 GitHub 代理。应用后在工作仓库中确认实际生效的配置及其来源：

```sh
git config --show-origin --get user.email
git config --show-origin --get core.editor
git config --show-origin --get core.excludesfile
```

- **提交时打不开编辑器**：`core.editor` 指定 `code --wait`，优先于 shell 的 `EDITOR=nvim`。确保 `code` 在 `PATH` 中，或在当前仓库覆盖 `core.editor`。
- **首次推送新分支**：新仓库初始分支为 `main`，默认推送当前分支并自动设置上游。此配置没有设置 `pull.rebase`。
- **检出 LFS 文件失败**：`filter.lfs.required` 为 `true`。处理这类文件需要 `git-lfs`，普通仓库不依赖它。

### 新文件未出现在 Git status 中

**先判断是目录被隐藏，还是文件名命中了规则。** [全局规则](../dot_gitignore_global)允许版本目录，但不会放行目录下的所有文件。

| 示例路径 | 默认结果 | 原因 |
| --- | --- | --- |
| `2026.01/report.txt` | 可见 | 数字开头且含点的目录可以遍历 |
| `2026.01/01.csv` | 忽略 | 文件名以数字开头且含点 |
| `2026.01/.env`、`.env.example` | 忽略 | 环境文件及模板默认不共享 |
| `2026.01 draft/report.txt` | 忽略 | 父目录名含空格 |

1. **定位**：在项目根目录运行 `git check-ignore -v -- 2026.01/01.csv`，将示例换成实际路径，查看规则来源和行号。
2. **例外**：确认模板不含凭据后，在项目 `.gitignore` 中加入 `!/.env.example`，只放行根目录模板。若父目录被忽略，先放行父目录。
3. **验收**：用 `git status --short --untracked-files=all` 确认新增文件符合预期，再按路径暂存。

## GitHub CLI — `gh`

每台机器单独执行 `gh auth login`。`~/.config/gh/` 下的 `hosts.yml` 和 `config.yml` 不随仓库同步；协议、别名和认证状态以本机为准。Zsh 和 Fish 都可用 `gopen`（`gh browse`）打开当前仓库。

**Git 能拉取代码，不代表 `gh` 能访问 API。** 连接失败时，先分清是哪条路径：

| 操作 | 连接方式 | 优先检查 |
| --- | --- | --- |
| Git 通过 HTTPS 访问 `github.com` | [Git 域名代理](../dot_gitconfig) 固定走 `socks5h://127.0.0.1:7890`，由代理解析域名 | 代理停机时不会自动直连；若不使用代理，部署前调整该配置 |
| Git 通过 SSH 访问 `github.com` | [SSH 配置](../private_dot_ssh/private_config) 转到 `ssh.github.com:443` | `ProxyCommand` 探测本机 7890 端口；探测失败才直连 |
| `gh` 访问 `api.github.com` | 不匹配 Git 的 `https://github.com` 代理规则 | 需要代理时，在当前 shell 用 `onproxy` 设置环境变量，结束后用 `ofproxy` 清除 |

## mise — `dot_config/mise/config.toml`

部署后运行 `mise install` 安装工具。[工具声明](../dot_config/mise/config.toml)中，Node.js 跟踪 `24` 主版本，Java 使用 `temurin-21`，Bun、Deno、Go 和 Bazelisk 使用 `latest`。这些选择器不保证各机安装相同补丁版本。pnpm 需另行安装。

工具已安装却找不到时，检查 [Zsh 启动文件](../dot_config/zsh/dot_zshrc) 或 [Fish 激活脚本](../dot_config/fish/conf.d/01_activate.fish)：两者都要先找到 `mise`，再加载成功生成的激活脚本。

### 包管理器更新：`aliases.zsh` 的 `auto-update` 与 `update-all`

**只更新指定工具时用 `update-all`，不要给 `auto-update` 传目标。** 后者先启用代理，再无参调用 `update-all`，不会转发参数。

| 需求 | 命令 | 范围与限制 |
| --- | --- | --- |
| 只升级开发工具和 Zim 模块 | `update-all mise zimfw` | Fish 通过非交互 Zsh 调用已安装的 `zimfw.zsh`；升级框架本身另用 `zimfw upgrade` |
| 更新 pnpm 全局包 | `update-all pnpm` | Zsh 和 Fish 均支持，不安装 pnpm 本身 |
| 执行全部任务 | `update-all` | 两种 shell 都接受 `brew`、`rustup`、`tldr`、`uv`、`mise`、`pnpm`、`pi`、`zimfw`；Fish 也接受 `rust` |
| 开代理后全量更新 | `auto-update` | 代理变量在当前 shell 中保留；不再需要时用 `ofproxy` |

全量更新会执行 Homebrew 升级和清理；仅在检测到 `brew cu` 时才调用它。两种 shell 都会先校验所有目标名，跳过未安装的工具，遇到更新失败则在汇总后返回非零。**全部跳过也会返回零**，请检查 `no runnable targets` 提示。

实现见 [Zsh 更新函数](../dot_config/zsh/aliases.zsh)、[Fish 更新函数](../dot_config/fish/functions/update-all.fish)和 [Fish 代理包装](../dot_config/fish/functions/auto-update.fish)。部署后可用 `zsh -ic 'type update-all auto-update'` 确认函数已加载，不必实际执行升级。

## Codex — `dot_codex/config.toml`

修改 provider、hooks 或项目 trust 时，检查本机 `~/.codex/config.toml` 和 cc-switch。仓库中的[配置快照](../dot_codex/config.toml)仅供参考：[部署排除规则](../.chezmoiignore)按目标名排除了 `.codex/config.toml`，修改快照再执行 `chezmoi apply` 不会改变本机配置。

## pi coding agent — `dot_pi/`

`ultracode` 是启用的显式关键词触发器；`defaultEffort: off` 关闭的是基于 effort 的自动触发。要调整 [Pi](https://github.com/earendil-works/pi) 的行为，在 `dot_pi/` 下选择对应源文件，部署后相对路径在 `~/.pi/` 下保持不变：

| 调整项 | 源文件 |
| --- | --- |
| 扩展包、默认 provider、交互与终端选项 | [dot_pi/agent/settings.json](../dot_pi/agent/settings.json) |
| Goal 连续执行上限与 RPC | [dot_pi/agent/pi-goal.json](../dot_pi/agent/pi-goal.json) |
| Automode 自动模式与分类器 | [dot_pi/agent/extensions/pi-automode/config.json](../dot_pi/agent/extensions/pi-automode/config.json) |
| 触发词、并发、重试、预算与进度面板 | [dot_pi/workflows/settings.json](../dot_pi/workflows/settings.json) |

### 安全边界

**不要把 Pi 的自动模式、项目 trust 或预算当成沙箱。** 仓库没有 `sandbox.json`、`landstrip.json` 或 `pi-permission-system` 权限矩阵。Pi、扩展和子进程通常拥有启动账户的权限。需要限制文件、凭据或网络访问时，另用容器、虚拟机或操作系统沙箱，并限制挂载。参见上游[安全说明](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/security.md)与[容器化指南](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/containerization.md)。

新增文件要分别检查两个范围：

- **提交范围**：[`.gitignore`](../.gitignore) 按源名仅放行上述四份 Pi 配置，但无法保护已跟踪或强制添加的文件。提交前检查 `git diff --cached`。
- **部署范围**：[`.chezmoiignore`](../.chezmoiignore) 按目标名排除已知运行时状态和敏感文件名，不是白名单。即使 Git 已忽略，本地源文件仍可能被部署。用 `chezmoi diff --recursive ~/.pi` 预览；这些目录和文件的默认目标权限分别为 `0755` 和 `0644`，不适合存放凭据。
