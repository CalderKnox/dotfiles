# 验证与回归

[文档索引](../../README.md) · [维护指南](../maintenance.md) · [优化记录](../optimization.md)

验证只读取仓库源码，使用临时目录、隔离 HOME/XDG 与 stub 命令。**不会**执行
`chezmoi apply`、bootstrap 插件、运行真实更新器/进程 killer 或主动访问网络。
私有 tmux socket 与 `nvim -u NONE -i NONE -n` 不连接用户现有实例。

> 隔离说明：“不联网”靠 stub 与隔离环境实现，不是内核级网络沙箱。个别入口
> （如 `tmux_plugins.py`）会执行调用者提供的插件目录中的代码，无法保证
> 任意外部代码不联网；只应传入可信的插件副本。

[TOC]

## 主要验收入口

[CI](../../.github/workflows/ci.yaml) 另运行 `actionlint -color`。
本文其余入口（terminal parsers、tmux plugins、benchmark）需手动运行；
terminal parsers 与 tmux plugins 需 macOS GUI 应用与本机插件副本，只在本地运行。
negative controls 既在 CI 评估阶段运行，也可用下文命令对任意历史 revision 手动运行。

所有测试入口（`check.py` / `fzf_runtime.py` / `negative_controls.py` / `terminal_parsers.py` /
`tmux_plugins.py`）在**任何 skip 时都返回非零**——缺依赖会显式失败而不是让门变绿。
`negative_controls.py` 还会把失效控制项（绑定的测试被重命名/删除）计为 `INVALID CONTROL`
并以非零退出，评估阶段因此不会静默退化成空断言。
测试需要 unix socket 绑定（tmux）与 PTY（fzf）；在受限容器/沙箱中会以
`Operation not permitted` / `out of pty devices` 失败，这是环境能力限制而非用例缺陷。

```sh
python3 docs/validation/check.py --strict
```

需要 Python 3.11+、zsh、fish、luac、git、chezmoi、ssh、sh、tmux、Neovim。
普通运行允许缺少可选解析器时 skipped；`--strict` 将**任何 skipped 视为失败**。

[源码检查](check.py)和[运行时回归](runtime_checks.py)列出全部用例。
部署目标变动可对照[审阅清单](managed-targets.txt)。
两个 shell 的 `uv_resync` 均未启用。

## 历史对照（negative controls）

```sh
python3 docs/validation/negative_controls.py --revision b4e8bac
```

把指定 Git revision 的源码复制到临时目录，运行当前的选定回归。
仅当每个控制都产生**断言失败**、没有 infrastructure errors/skips 时命令成功。
不 checkout、不修改当前 worktree。默认基线为 `b4e8bac`；也可指定包含兼容旧布局源码的其他历史 commit。
控制清单包含 `.chezmoiignore` 根锚定卫生规则（基线含 `**.log` 等失效写法，故当前测试必须对其失败）。

## 原生 fzf 行为

```sh
python3 docs/validation/fzf_runtime.py
```

需要 macOS/POSIX PTY 与 fzf；使用不可见的临时控制终端，不是 GUI 自动化。
验证真实 fzf 占位符 quoting、editor 参数以及 plugin-specific Zsh shell 覆盖。

## 实际 tmux 插件版本的离线集成

```sh
python3 docs/validation/tmux_plugins.py \
  --plugin-root ~/.tmux/plugins \
  --tpm-source ~/.config/tmux/plugins/tpm
```

输入目录需包含 Catppuccin 的 `tmux`、`tmux-cpu`、`tmux-battery` 与 TPM。
复制到 disposable HOME 后运行实际 initializer；所有 status collectors 被 stub，
不会主动调用真实 CPU/battery/network 工具。脚本会执行所给插件目录中的代码，
不校验其 Git revision 是否等于 [optimization.md](../optimization.md) 所列
（该表仅为已知良好版本，非自动断言），因此只应传入可信副本；测试只证明这些
输入版本的契约，不能保证所有未来上游版本。

## 终端 parser 与窄场景性能实验

```sh
python3 docs/validation/terminal_parsers.py
python3 docs/validation/benchmark_cache.py --revision b4e8bac
```

前者用本机 Ghostty/kitty parser 校验配置，不开 GUI；后者只测量 stub 二进制
未来 mtime 场景的多次补全加载，报告调用次数和耗时。它**不是**真实 Shell
启动基准，不支持“整体提速百分比”结论。

## 验证边界

不保证插件下载、LSP/registry、网络、GUI、真实 HOME 权限/部署或所有历史工具版本。
HOME 与 destination 必须一起隔离：仓库 SSH 初始化脚本与 symlink 模板使用 HOME，
单改 `chezmoi --destination` 并不构成 apply 沙箱。
