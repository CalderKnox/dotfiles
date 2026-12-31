# 验证与回归

[文档索引](../../README.md) · [维护指南](../maintenance.md) · [优化记录](../optimization.md)

**提交前先跑严格套件；推送后看同一提交的 `accept` 作业。** 本地严格套件检查源码与隔离运行时，不包含全部 CI 步骤，也不会把配置写进真实家目录。

```sh
python3 docs/validation/check.py --strict
```

从仓库根目录执行。需要 Python 3.11+、zsh、fish、luac、git、chezmoi、ssh、sh、tmux 和 Neovim。先看结果末尾：用例数应大于零，命令退出码应为零，且没有跳过项。**只看到 `OK` 不够**：普通模式允许跳过缺失的依赖，`--strict` 会因此返回非零。

[定位 CI 失败阶段](#主要验收入口) · [复现历史故障](#历史对照negative-controls) · [确认检查范围](#验证边界)

## 主要验收入口

[CI 工作流](../../.github/workflows/ci.yaml)在主分支推送、拉取请求、合并队列和手动触发时运行。`test`、`verify`、`evaluate` 并行执行，`confirm` 核对证据，`accept` 汇总放行。失败时先查最早失败的作业与对应日志，不要只看最后一行。

| 阶段 | 要回答的问题 | 排查入口 |
| --- | --- | --- |
| `test` 测试 | 当前源码、[部署边界](managed-targets.txt)、文档入口与隔离运行时是否符合预期？ | `check.log`，对照[源码检查](check.py)与[运行时回归](runtime_checks.py) |
| `verify` 验证 | 工作流语法和真实 fzf 行为是否正确？ | `actionlint -color` 的 `actionlint.log` 与[原生 fzf](#原生-fzf-行为) 的 `fzf.log` |
| `evaluate` 评估 | 旧缺陷是否全部复现？ | `negative_controls.log` 与[历史对照](#历史对照negative-controls) |
| `confirm` 确认 | 三份证据是否属于本次提交，且日志、计数与结果一致？ | `confirm-evidence` 中的 `chain.log` 与 `result.json` |
| `accept` 验收 | 前四个作业与各自的结果记录是否全部成功？ | `acceptance.json` 按阶段列出作业结果与证据状态 |

文档检查会核对 README 索引、CI 入口命令，以及各篇指南和更新日志中的相对链接。链接到小节时，使用 `[说明](文件.md#标题锚点)` 形式；改标题后记得更新引用。检查不访问外部网址。

新增或删除部署目标时，先核实源名到目标名的映射，再审阅清单差异。不要为消除失败而直接接受本机的全部目标。两个 Shell 的 `uv_resync` 目前均为未启用的注释模板，套件不执行真实同步。

## 历史对照（negative controls）

```sh
python3 docs/validation/negative_controls.py
```

[负对照脚本](negative_controls.py)从 Git 读取基线 `b4e8bac` 的指定文件，在临时目录用当前测试验证旧缺陷，不切换分支。也可用 `--revision` 指定包含旧目录布局的提交。浅克隆若缺失该提交，先补齐历史。

这里的成功标准与普通回归相反：**每项都必须触发预期的断言失败**。例如，旧规则漏掉了嵌套目录中的日志，当前测试必须能发现它。测试意外通过、报错、跳过或对应方法已删除，都会使对照失效。遇到 `INVALID CONTROL` 时先看具体用例，不要把依赖缺失当作成功复现。

## 原生 fzf 行为

```sh
python3 docs/validation/fzf_runtime.py
```

[真实 fzf 测试](fzf_runtime.py)用临时伪终端检查占位符引用、编辑器参数和 Zsh 专用预览。它需要已安装的 fzf 与可用的 PTY。若出现 `out of pty devices` 或 tmux 创建 socket 时出现 `Operation not permitted`，先检查运行环境是否允许分配 PTY 和绑定 Unix socket。

## 实际 tmux 插件版本的离线集成

以下检查只在本机按需运行。**只传入可信的插件副本**：[集成脚本](tmux_plugins.py)会在临时家目录执行其初始化代码，不校验版本，也没有内核级网络隔离。

```sh
python3 docs/validation/tmux_plugins.py \
  --plugin-root ~/.tmux/plugins \
  --tpm-source ~/.config/tmux/plugins/tpm
```

第一个目录应含 Catppuccin 的 `tmux`、`tmux-cpu` 和 `tmux-battery`；第二个指向 TPM。状态栏采集器由替身命令代替。结果只适用于传入的版本，历史验证版本见[优化记录](../optimization.md)。

## 终端 parser 与窄场景性能实验

| 本机检查 | 命令 | 结果能说明什么？ |
| --- | --- | --- |
| [原生解析器](terminal_parsers.py) | `python3 docs/validation/terminal_parsers.py` | 本机 Ghostty 和 kitty 能解析配置，不代表字体、窗口和快捷键符合预期 |
| [补全缓存](benchmark_cache.py) | `python3 docs/validation/benchmark_cache.py --revision b4e8bac` | 替身程序时间戳超前时，重复加载是否复用缓存；[不是完整启动计时](../optimization.md) |

## 验证边界

- 回归测试使用临时目录、隔离的 `HOME` 与 XDG 路径、私有 tmux socket 和不加载用户配置的 Neovim。脚本不主动联网，不执行 `chezmoi apply`、插件引导、真实更新器或进程终止操作。
- 真实部署、网络、插件下载、语言服务器及 GUI 需要另做[应用后检查](../maintenance.md#验收清单)。链接模板依赖 `HOME`，只改 `chezmoi --destination` 不能隔离真实家目录。
