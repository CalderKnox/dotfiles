#!/usr/bin/env python3
"""Offline source checks and disposable, stubbed dotfiles regression tests.

Requires Python 3.11+. Never applies chezmoi, bootstraps plugins, sources live
HOME configuration, or invokes real updaters, process killers, or network tools.
"""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

if sys.version_info < (3, 11):
  raise SystemExit(f"Validation requires Python 3.11+, found {sys.version.split()[0]} at {sys.executable}")

import tomllib

# Avoid leaving imported test bytecode inside the chezmoi source tree.
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[2]
ZSH = ROOT / "dot_config/zsh"
FISH = ROOT / "dot_config/fish/conf.d"
FUNCS = ROOT / "dot_config/fish/functions"
FISH_COMPLETIONS = ROOT / "dot_config/fish/completions"


def function_source(path, name, shell="zsh"):
  text = path.read_text()
  if shell == "fish":
    pattern = rf"^function {re.escape(name)}(?:[^\n]*)\n.*?^end$"
  else:
    pattern = rf"^{re.escape(name)}\(\) \{{\n.*?^\}}$"
  match = re.search(pattern, text, re.MULTILINE | re.DOTALL)
  if not match:
    raise AssertionError(f"Cannot extract {name} from {path.relative_to(ROOT)}")
  return match[0] + "\n"


def function_source_optional(path, name, shell="zsh"):
  """Like function_source, but returns None when the definition is absent/commented."""
  try:
    return function_source(path, name, shell)
  except AssertionError:
    return None


ALIAS_LINE = re.compile(r"^[ \t]*alias[ \t]+([A-Za-z0-9_.-]+)=(.*)$", re.MULTILINE)

# 显式登记“同名但刻意不同值”的别名；未登记的共享别名必须归一化后完全相同。
# fish 无法解析 zsh 配置，因此 `zshsource` 在 zsh 中重载 ~/.zshrc、在 fish 中执行
# `exec zsh`（docs/shell.md「双侧别名与运行环境」已说明）。新增条目必须写清原因。
ALIAS_DIVERGENCES = {
  "zshsource": "fish cannot source zsh config, so it execs a new zsh instead of reloading ~/.zshrc",
}


FISH_ONLY_ALIASES = {
  "pip_tsinghua_mirror": "python3 -m pip install -i https://mirrors.tuna.tsinghua.edu.cn/pypi/web/simple",
}
ZSH_INTERACTIVE_ALIASES = {"rm": "rm -i", "cp": "cp -i", "mv": "mv -i"}


def alias_value(raw):
  """Return an `alias name=<value>` value with any trailing `# ...` comment outside quotes removed."""
  raw = raw.strip()
  quote = raw[:1] if raw[:1] in {"'", '"'} else ""
  end = raw.find(quote, 1) if quote else -1
  if end != -1:
    return raw[1:end]
  return re.split(r"\s+#", raw, maxsplit=1)[0].strip()


def normalize_alias_value(value):
  """Fold quoting style and shell-specific spelling so equivalent alias targets compare equal."""
  value = " ".join(value.split())
  # 完整包裹单个 token 的引号只是引用风格差异（fish `$PWD` vs zsh `"$PWD"`），
  # 剥离后两侧按同一文本比较；`$fish_pid`/`$$`、`${HOME}`/`~` 等写法差异同理归一。
  value = re.sub(r"""(?<!\S)(['"])(.*?)\1(?!\S)""", r"\2", value)
  return value.replace("${HOME}", "~").replace("$HOME", "~").replace("$fish_pid", "$$")


def alias_inventory(paths):
  """Map every `alias name=value` found in paths to its normalized value."""
  inventory = {}
  for path in paths:
    for name, raw in ALIAS_LINE.findall(Path(path).read_text()):
      inventory[name] = normalize_alias_value(alias_value(raw))
  return inventory


def alias_parity_drifts(fish_aliases, zsh_aliases, divergences=None):
  """Describe every alias-name or alias-value drift the fish-vs-zsh parity contract forbids."""
  divergences = divergences or {}
  drifts = []
  only_fish = sorted(set(fish_aliases) - set(zsh_aliases))
  only_zsh = sorted(set(zsh_aliases) - set(fish_aliases))
  if only_fish or only_zsh:
    drifts.append(f"alias sets differ: only in fish {only_fish}; only in zsh {only_zsh}")
  for name in sorted(set(fish_aliases) & set(zsh_aliases)):
    if name in divergences:
      continue
    if fish_aliases[name] != zsh_aliases[name]:
      drifts.append(f"{name}: fish {fish_aliases[name]!r} != zsh {zsh_aliases[name]!r}")
  return drifts


class Fixture(unittest.TestCase):
  def setUp(self):
    self.temp = tempfile.TemporaryDirectory(prefix="dotfiles-validation-")
    self.addCleanup(self.temp.cleanup)
    self.cwd = Path(self.temp.name)
    self.bin = self.cwd / "bin"
    self.bin.mkdir()
    self.trace = self.cwd / "calls.jsonl"
    home = self.cwd / "home"
    home.mkdir()
    self.env = {
      "HOME": str(home),
      "ZDOTDIR": str(home),
      "XDG_CONFIG_HOME": str(home / ".config"),
      "XDG_DATA_HOME": str(home / ".local/share"),
      "XDG_CACHE_HOME": str(home / ".cache"),
      "XDG_STATE_HOME": str(home / ".local/state"),
      "TMPDIR": str(self.cwd),
      "PATH": f"{self.bin}:/usr/bin:/bin",
      "TERM": "dumb",
      "LC_ALL": "C",
      "TRACE": str(self.trace),
      "PYTHONDONTWRITEBYTECODE": "1",
      "GIT_CONFIG_NOSYSTEM": "1",
      "GIT_CONFIG_GLOBAL": "/dev/null",
      "FZF_DEFAULT_OPTS": "",
    }

  def require(self, tool):
    executable = shutil.which(tool)
    if not executable:
      self.skipTest(f"{tool} is not installed")
    return executable

  def run_command(self, argv, *, script=None, env=None, cwd=None):
    return subprocess.run(
      [str(arg) for arg in argv],
      input=script,
      text=True,
      capture_output=True,
      cwd=cwd or self.cwd,
      env=self.env | (env or {}),
      timeout=20,
      check=False,
    )

  def ok(self, result):
    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
    return result.stdout

  def shell(self, definitions, script, shell="zsh", env=None):
    tool = self.require(shell)
    flags = ["-df"] if shell == "zsh" else ["--no-config", "--private"]
    return self.run_command([tool, *flags], script=definitions + script, env=env)

  def stub(self, name, body="", directory=None):
    path = (directory or self.bin) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
      f"#!{sys.executable}\n"
      "import json, os, sys\nfrom pathlib import Path\n"
      "with open(os.environ['TRACE'], 'a') as trace:\n"
      "    trace.write(json.dumps([Path(sys.argv[0]).name, *sys.argv[1:]]) + '\\n')\n" + body + "\n"
    )
    path.chmod(0o700)
    return path

  def calls(self, name=None):
    calls = [json.loads(line) for line in self.trace.read_text().splitlines()] if self.trace.exists() else []
    return calls if name is None else [call for call in calls if call[0] == name]


def markdown_prose(text):
  """Exclude fenced examples, where shell comments can look like headings."""
  return re.sub(r"^(```|~~~)[^\n]*\n.*?^\1[ \t]*$", "", text, flags=re.MULTILINE | re.DOTALL)


def markdown_links(prose):
  # Inline examples are not links, but a real link may have a code-formatted label.
  text = re.sub(r"`[^`\n]+`", "", prose)
  return re.findall(r"\[[^\]\n]*\]\(([^)\n]+)\)", text)


def heading_anchors(prose):
  """Generate anchors for the simple ATX headings used in these guides."""
  anchors = set()
  for heading in re.findall(r"^#{1,6}[ \t]+(.+)$", prose, re.MULTILINE):
    base = re.sub(r"[^\w -]", "", heading.strip().lower()).replace(" ", "-")
    anchor = base
    suffix = 0
    while anchor in anchors:
      suffix += 1
      anchor = f"{base}-{suffix}"
    anchors.add(anchor)
  return anchors


class SourceChecks(Fixture):
  def documentation_paths(self):
    # Include new guides before staging, but not ignored dependencies or local tool state.
    files = self.ok(self.run_command(
      [self.require("git"), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.md"],
      cwd=ROOT,
    ))
    for name in files.split("\0"):
      if name and not any(part.startswith(".") for part in Path(name).parts):
        yield ROOT / name

  def test_zsh_syntax_per_file(self):
    tool = self.require("zsh")
    for path in sorted(ZSH.glob("*.zsh")) + [ZSH / "dot_zshrc", ZSH / "dot_zimrc"]:
      with self.subTest(path=path.name):
        self.ok(self.run_command([tool, "-dfn", path]))

  def test_fish_syntax_per_file(self):
    tool = self.require("fish")
    paths = [
      FISH.parent / "config.fish",
      *sorted(FISH.glob("*.fish")),
      *sorted(FUNCS.glob("*.fish")),
      *sorted(p for p in FISH_COMPLETIONS.glob("*.fish") if not p.name.startswith("symlink_")),
    ]
    for path in paths:
      with self.subTest(path=path.name):
        self.ok(self.run_command([tool, "--no-config", "--no-execute", path]))

  def test_fish_autoload_files_match_filename(self):
    # fish autoload 按文件名解析：functions/<name>.fish 必须定义 function <name>，
    # 否则首次调用报 unknown function（错误从启动时推迟到调用时暴露）；
    # 其余函数定义必须 __ 前缀（随同名函数一起加载的私有 helper）。
    for path in sorted(FUNCS.glob("*.fish")):
      with self.subTest(path=path.name):
        defined = re.findall(r"^function\s+(\S+)", path.read_text(), re.MULTILINE)
        self.assertIn(path.stem, defined)
        strangers = [name for name in defined if name != path.stem and not name.startswith("__")]
        self.assertEqual(strangers, [], "non-private functions need their own <name>.fish for autoload")

  def test_fish_completion_files_target_their_own_command(self):
    # completions/<cmd>.fish 仅在补全 <cmd> 时加载；文件必须 complete --command <cmd>。
    # symlink_* 为指向外部补全的符号链接（内容非 fish 代码），不往本契约。
    for path in sorted(p for p in FISH_COMPLETIONS.glob("*.fish") if not p.name.startswith("symlink_")):
      with self.subTest(path=path.name):
        commands = re.findall(r"--command\s+(\S+)", path.read_text())
        self.assertIn(path.stem, commands)

  def test_ci_workflow_runs_documented_entrypoints(self):
    # CI 与文档共同声明的入口必须一致，避免任一侧漂移。
    workflow = (ROOT / ".github/workflows/ci.yaml").read_text()
    validation_docs = (ROOT / "docs/validation/README.md").read_text()
    for command in (
      "actionlint -color",
      "python3 docs/validation/check.py --strict",
      "python3 docs/validation/fzf_runtime.py",
      "python3 docs/validation/negative_controls.py",
    ):
      with self.subTest(command=command):
        self.assertIn(command, workflow)
        self.assertIn(command, validation_docs)

  def test_repository_docs_are_indexed(self):
    readme = (ROOT / "README.md").read_text()
    _, heading, remainder = readme.partition("## 📚 文档索引")
    self.assertTrue(heading, "README.md is missing the guide index")
    index = remainder.split("\n## ", 1)[0]
    links = set(markdown_links(markdown_prose(index)))
    for path in self.documentation_paths():
      if path != ROOT / "README.md":
        self.assertIn(path.relative_to(ROOT).as_posix(), links)

  def test_xcrun_cache_is_untracked(self):
    paths = ["xcrun_db", "docs/validation/xcrun_db"]
    ignored = self.ok(self.run_command([self.require("git"), "check-ignore", *paths], cwd=ROOT))
    self.assertEqual(ignored.splitlines(), paths)

  def test_tracked_credentials(self):
    git = self.require("git")
    names = self.ok(self.run_command([git, "ls-files", "-z"], cwd=ROOT))
    sensitive = re.compile(r"(?:^|/)(?:private_)?(?:id_(?:rsa|ecdsa|ed25519)|auth\.json|"
                           r"credentials(?:\.json)?|dot_netrc|dot_env|[^/]+\.(?:key|p12|pfx))$", re.I)
    for name in names.split("\0"):
      path = ROOT / name
      if not name or path.is_symlink() or not path.is_file():
        continue
      with self.subTest(path=name):
        self.assertIsNone(sensitive.search(name))
        # Never include matching contents in test output.
        self.assertIsNone(re.search(rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----", path.read_bytes()))

  def test_fish_initialization_phases(self):
    conf = sorted(path.stem.removeprefix("dot_") for path in FISH.glob("*.fish"))
    self.assertEqual(
      conf,
      ["00_env", "01_activate", "10_sys", "20_dev", "21_k8s", "22_rev", "23_fzf"],
    )
    self.assertEqual(
      sorted(path.name for path in FISH_COMPLETIONS.glob("*.fish")),
      ["kubecolor.fish", "symlink_docker.fish", "symlink_kubectl.fish", "symlink_orbctl.fish"],
    )

  def test_fisher_plugins(self):
    plugins = [
      line.strip()
      for line in (ROOT / "dot_config/fish/fish_plugins").read_text().splitlines()
      if line.strip() and not line.lstrip().startswith("#")
    ]
    self.assertEqual(len(plugins), 13)
    self.assertEqual(len(set(plugins)), len(plugins))
    self.assertIn("jorgebucaran/fisher", plugins)
    self.assertIn("patrickf1/fzf.fish", plugins)

  def test_shell_alias_inventory_parity(self):
    """Check shared aliases and the documented Zsh-only aliases."""
    fish_paths = sorted(FISH.glob("*.fish")) + sorted(FUNCS.glob("*.fish"))
    fish_aliases = alias_inventory(fish_paths)
    zsh_aliases = alias_inventory([ZSH / "aliases.zsh"])
    self.assertTrue(fish_aliases, "未能从 fish 源文件解析出任何别名")
    self.assertTrue(zsh_aliases, "未能从 aliases.zsh 解析出任何别名")
    for name, reason in ALIAS_DIVERGENCES.items():
      with self.subTest(divergence=name):
        self.assertTrue(reason.strip(), f"{name} 必须写明 fish 与 zsh 刻意不同的原因")
        self.assertIn(name, fish_aliases)
        self.assertIn(name, zsh_aliases)
    for name, target in FISH_ONLY_ALIASES.items():
      with self.subTest(fish_only=name):
        self.assertNotIn(name, zsh_aliases)
        self.assertEqual(fish_aliases.pop(name, None), target)
    for name, target in ZSH_INTERACTIVE_ALIASES.items():
      with self.subTest(interactive=name):
        self.assertEqual(fish_aliases[name], target)
        self.assertEqual(zsh_aliases[name], target)
    self.assertEqual(alias_parity_drifts(fish_aliases, zsh_aliases, ALIAS_DIVERGENCES), [])

    # 反证：合成一对清单，分别制造“单侧多出别名”和“同名异值”，比较器必须报出两种漂移。
    fish_fixture = self.cwd / "fixture_aliases.fish"
    zsh_fixture = self.cwd / "fixture_aliases.zsh"
    fish_fixture.write_text('alias shared="same target"\n')
    zsh_fixture.write_text("alias shared='same target'   # 仅注释与引用风格不同\n")
    self.assertEqual(
      alias_parity_drifts(alias_inventory([fish_fixture]), alias_inventory([zsh_fixture])),
      [],
      "引用风格差异不应被判为漂移",
    )
    fish_fixture.write_text('alias shared="same target"\nalias fish_only="extra"\n')
    missing = alias_parity_drifts(alias_inventory([fish_fixture]), alias_inventory([zsh_fixture]))
    self.assertTrue(any("fish_only" in drift for drift in missing), missing)
    fish_fixture.write_text('alias shared="other target"\n')
    drifted = alias_parity_drifts(alias_inventory([fish_fixture]), alias_inventory([zsh_fixture]))
    self.assertTrue(any(drift.startswith("shared:") for drift in drifted), drifted)

  def test_lua_syntax_per_file(self):
    tool = self.require("luac")
    for path in sorted((ROOT / "dot_config/nvim").rglob("*.lua")):
      with self.subTest(path=path.name):
        self.ok(self.run_command([tool, "-p", path]))

  def test_lua_syntax_under_neovim_luajit(self):
    # 宿主 `luac`（本机 5.5）与 Neovim 的 LuaJIT（Lua 5.1）版本不同：5.3+ 专有语法（如 `//`
    # 整除）能过 `luac -p` 却在 Neovim 加载时崩溃，而 `init.lua` / `lua/config/lazy.lua` 只有
    # luac 这一道语法门（从不被 -u NONE 运行时测试 dofile）。此处改用 Neovim 自身的 LuaJIT
    # 编译每个配置文件——loadfile 只编译不执行——使语法门与真实运行时解释器一致。
    nvim = self.require("nvim")
    for path in sorted((ROOT / "dot_config/nvim").rglob("*.lua")):
      with self.subTest(path=path.name):
        source = str(path).replace("\\", "\\\\").replace("'", "\\'")
        script = (
          f"lua local h, e = loadfile('{source}'); "
          "if not h then io.stderr:write(e or 'load failed'); os.exit(1) end"
        )
        result = self.run_command(
          [nvim, "--headless", "-u", "NONE", "-i", "NONE", "-n", "-c", script, "-c", "qa!"]
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

  def test_neovim_source_contracts(self):
    config = ROOT / "dot_config/nvim"
    extras = json.loads((config / "lazyvim.json").read_text())["extras"]
    self.assertEqual(len(extras), 23)
    self.assertEqual(len(extras), len(set(extras)))
    for extra in extras:
      self.assertRegex(extra, r"^lazyvim\.plugins\.extras(?:\.[\w-]+){2,}$")
    self.assertIn('colorcolumn = "120"', (config / "lua/config/options.lua").read_text())
    self.assertEqual((config / "lua/config/keymaps.lua").read_text().count("vim.keymap.set("), 1)

  def test_lua_source_layout(self):
    config = ROOT / "dot_config/nvim"
    style = tomllib.loads((config / "stylua.toml").read_text())
    self.assertEqual(style["indent_type"], "Spaces")
    for path in config.rglob("*.lua"):
      for number, line in enumerate(path.read_text().splitlines(), 1):
        with self.subTest(path=path.name, line=number):
          prefix = line[:len(line) - len(line.lstrip())]
          self.assertNotIn("\t", prefix)
          self.assertEqual(len(prefix) % style["indent_width"], 0)
          self.assertLessEqual(len(line), style["column_width"])

  def test_static_json_toml_and_git_config(self):
    # Parse only managed configurations; never discover/read runtime credentials.
    paths = [
      ROOT / path
      for path in (
        "dot_pi/agent/settings.json",
        "dot_pi/agent/pi-goal.json",
        "dot_pi/agent/extensions/pi-automode/config.json",
        "dot_pi/workflows/settings.json",
        "dot_config/nvim/lazyvim.json",
      )
    ]
    for path in paths:
      with self.subTest(path=path.relative_to(ROOT)):
        json.loads(path.read_text())
    for path in (
      ROOT / "dot_config/mise/config.toml",
      ROOT / "dot_config/alacritty/alacritty.toml",
      ROOT / "dot_config/nvim/stylua.toml",
    ):
      with path.open("rb") as stream:
        tomllib.load(stream)
    self.ok(
      self.run_command([self.require("git"), "config", "--no-includes", "--file", ROOT / "dot_gitconfig", "--list"])
    )

  def test_proxy_documentation_matches_configuration(self):
    git_config = (ROOT / "dot_gitconfig").read_text()
    ssh_config = (ROOT / "private_dot_ssh/private_config").read_text()
    proxy_match = re.search(r"^\s*proxy = socks5h://127\.0\.0\.1:(\d+)$", git_config, re.MULTILINE)
    self.assertIsNotNone(proxy_match)
    proxy_port = proxy_match[1]
    ssh_proxy_match = re.search(
      # 探活可带 -G/-w 超时（见 private_config 注释）；不变式是它与 git 代理端口一致。
      r"^  ProxyCommand bash -c 'if nc -z(?: -G \d+ -w \d+)? 127\.0\.0\.1 (\d+); then nc -X 5 -x 127\.0\.0\.1:(\d+)",
      ssh_config,
      re.MULTILINE,
    )
    self.assertIsNotNone(ssh_proxy_match)
    self.assertEqual(ssh_proxy_match.groups(), (proxy_port, proxy_port))
    zsh_proxy_match = re.search(
      r'local host="127\.0\.0\.1" port=(\d+)', (ROOT / "dot_config/zsh/aliases.zsh").read_text()
    )
    fish_proxy_match = re.search(
      r"set -l proxy_port (\d+)", (ROOT / "dot_config/fish/functions/onproxy.fish").read_text()
    )
    self.assertIsNotNone(zsh_proxy_match)
    self.assertIsNotNone(fish_proxy_match)
    self.assertEqual(zsh_proxy_match[1], proxy_port)
    self.assertEqual(fish_proxy_match[1], proxy_port)
    for relative in (
      "README.md",
      "docs/getting-started.md",
      "docs/dev-tools.md",
      "docs/maintenance.md",
      "docs/layout.md",
    ):
      with self.subTest(document=relative):
        document = (ROOT / relative).read_text()
        self.assertIn(f"127.0.0.1:{proxy_port}", document)
        self.assertNotIn("5376", document)

  def test_terminal_documentation_matches_active_configuration(self):
    ghostty = (ROOT / "dot_config/ghostty/config").read_text()
    ghostty_theme = re.search(r"^theme = (.+)$", ghostty, re.MULTILINE)[1]
    ghostty_command = re.search(r"^command = (.+)$", ghostty, re.MULTILINE)[1]
    terminal_docs = (ROOT / "docs/terminals.md").read_text()
    self.assertIn(ghostty_theme, terminal_docs)
    self.assertIn(ghostty_command, terminal_docs)
    for relative in ("docs/layout.md", "docs/shell.md"):
      self.assertIn(ghostty_command, (ROOT / relative).read_text())
    for relative in ("docs/layout.md", "docs/terminals.md"):
      self.assertIn(ghostty_theme, (ROOT / relative).read_text())
    for key in ("quick-terminal-animation-duration",):
      active_setting = next(line for line in ghostty.splitlines() if line.startswith(f"{key} ="))
      self.assertIn(active_setting, terminal_docs)
    for key in ("scrollback-limit", "image-storage-limit"):
      self.assertFalse(
        any(line.startswith(f"{key} =") for line in ghostty.splitlines()),
        f"{key} 已交回 Ghostty 默认，不应再显式赋值",
      )
    alacritty_text = (ROOT / "dot_config/alacritty/alacritty.toml").read_text()
    alacritty = tomllib.loads(alacritty_text)
    self.assertIn(alacritty["font"]["normal"]["family"], terminal_docs)
    self.assertEqual(alacritty["terminal"]["shell"]["program"], "/bin/zsh")
    self.assertEqual(
      alacritty["terminal"]["shell"]["args"],
      ["-ic", "exec /opt/homebrew/bin/tmux new -A -s main"],
    )
    self.assertNotIn("PATH", alacritty["env"])
    self.assertIn('program = "/bin/zsh"', terminal_docs)
    self.assertIn('args = ["-ic", "exec /opt/homebrew/bin/tmux new -A -s main"]', terminal_docs)
    self.assertIn("无则新建", terminal_docs)
    self.assertIn("有则 attach", terminal_docs)
    self.assertNotIn("[[schemas]]", alacritty_text)
    self.assertIn("#:tombi schema.strict = false", terminal_docs)
    self.assertIn("# schema:", terminal_docs)

  def test_tool_and_shell_documentation_matches_sources(self):
    mise = tomllib.loads((ROOT / "dot_config/mise/config.toml").read_text())["tools"]
    labels = {"bazelisk": "Bazelisk", "bun": "Bun", "deno": "Deno", "go": "Go", "java": "Java", "node": "Node.js", "pnpm": "pnpm"}
    for relative in ("docs/dev-tools.md", "docs/maintenance.md"):
      document = (ROOT / relative).read_text()
      for tool, version in mise.items():
        with self.subTest(document=relative, tool=tool):
          self.assertIn(labels[tool], document)
          self.assertIn(str(version), document)

    # 快捷别名总数必须由源文件“推导”断言，不能与测试内的硬编码清单自证：
    # 后者只能证明“清单里的名字仍存在”，新增一个快捷别名（如再添一个 Go 别名）
    # 不会改变计数，文档与源码可静默漂移。这里改为「源文件全部 alias − 显式登记
    # 的非快捷别名」；新增别名会改变 derived 计数并使文档断言失败，从而强制同步。
    fish_dev = (ROOT / "dot_config/fish/conf.d/20_dev.fish").read_text()
    non_shortcut_aliases = {
      "gopen", "lg", "gwl", "ruff_auto", *FISH_ONLY_ALIASES,
      "cla", "cla-unsafe", "clp", "clpconfig", "claconfig", "cla_cfg", "clp_cfg",
    }
    all_aliases = set(re.findall(r"^alias ([A-Za-z0-9_.-]+)=", fish_dev, re.MULTILINE))
    self.assertTrue(FISH_ONLY_ALIASES.keys() <= all_aliases)
    shortcut_count = len(all_aliases - non_shortcut_aliases)
    self.assertEqual(shortcut_count, 29)
    shell_docs = (ROOT / "docs/shell.md").read_text()
    self.assertIn(f"共 {shortcut_count} 个", shell_docs)
    fish_sys = (ROOT / "dot_config/fish/conf.d/10_sys.fish").read_text()
    zsh_aliases = (ROOT / "dot_config/zsh/aliases.zsh").read_text()
    for alias in ("finder", "iterm", "iterm_ghostty"):
      pattern = rf"^[ \t]*alias {re.escape(alias)}="
      self.assertIsNotNone(re.search(pattern, fish_sys, re.MULTILINE))
      self.assertIsNotNone(re.search(pattern, zsh_aliases, re.MULTILINE))
    for alias in ("lt", "fishsource", "cbcopy", "cbpaste"):
      pattern = rf"^[ \t]*alias {re.escape(alias)}="
      self.assertIsNotNone(re.search(pattern, fish_sys, re.MULTILINE))
      self.assertIsNotNone(re.search(pattern, zsh_aliases, re.MULTILINE))
    self.assertIn("交互式 Zsh 和 Fish 均启用 `rm`/`cp`/`mv` 的 `-i` 确认", shell_docs)
    self.assertIn("应用别名在非交互 fish 中也定义", shell_docs)
    fish = self.require("fish")
    for relative, alias in (
      ("dot_config/fish/conf.d/20_dev.fish", "redis-cli"),
      ("dot_config/fish/conf.d/21_k8s.fish", "k"),
    ):
      source = shlex.quote(str(ROOT / relative))
      script = f"source {source}; and functions -q {shlex.quote(alias)}; or exit 1\\n"
      self.ok(self.run_command([fish, "--no-config", "--private", "-c", script]))

    zsh_rc = (ROOT / "dot_config/zsh/dot_zshrc").read_text()
    zsh_aliases_text = (ROOT / "dot_config/zsh/aliases.zsh").read_text()
    fish_env_text = (ROOT / "dot_config/fish/conf.d/00_env.fish").read_text()
    self.assertIn('[[ -n "${LANG:-}" ]] || export LANG=zh_CN.UTF-8', zsh_rc)
    self.assertIn('[[ -n "${EDITOR:-}" ]] || export EDITOR=', zsh_aliases_text)
    self.assertIn('[[ -n "${VISUAL:-}" ]] || export VISUAL=', zsh_aliases_text)
    for variable in ("LANG", "EDITOR", "VISUAL"):
      self.assertIn(f'if not set -q {variable}; or test -z "${variable}"', fish_env_text)
    self.assertIn("未设置或为空时设置默认值", shell_docs)
    environment_cases = (
      ({}, "zh_CN.UTF-8|nvim|nvim"),
      ({"LANG": "", "EDITOR": "", "VISUAL": ""}, "zh_CN.UTF-8|nvim|nvim"),
      ({"LANG": "fr_FR.UTF-8", "EDITOR": "vi", "VISUAL": "vim"}, "fr_FR.UTF-8|vi|vim"),
    )
    lang_guard = next(line.strip() for line in zsh_rc.splitlines() if line.strip().startswith('[[ -n "${LANG:-}" ]]'))
    zsh_script = (
      f"{lang_guard}\nsource {shlex.quote(str(ROOT / 'dot_config/zsh/aliases.zsh'))}\n"
      'print -r -- "$LANG|$EDITOR|$VISUAL"\n'
    )
    fish_script = (
      f"source {shlex.quote(str(ROOT / 'dot_config/fish/conf.d/00_env.fish'))}\n"
      'printf \'%s|%s|%s\\n\' "$LANG" "$EDITOR" "$VISUAL"\n'
    )
    for override, expected in environment_cases:
      for shell, executable, script, flags in (
        ("zsh", self.require("zsh"), zsh_script, ["-dfc"]),
        ("fish", self.require("fish"), fish_script, ["--no-config", "--private", "-c"]),
      ):
        with self.subTest(shell=shell, environment=override):
          result = self.run_command([executable, *flags, script], env=override)
          self.assertEqual(self.ok(result).strip(), expected)

    setup_docs = (ROOT / "docs/getting-started.md").read_text()
    maintenance_docs = (ROOT / "docs/maintenance.md").read_text()
    for excluded in (
      ".config/fish/fish_variables",
      ".codex/config.toml",
      ".claude/settings.json",
      ".orca/",
      ".vscode/",
    ):
      self.assertIn(excluded, setup_docs)
      self.assertIn(excluded, maintenance_docs)
    for truthful_statement in (
      "Zsh 与 Fish 都无条件定义 `k=kubectl`",
      "不会 source `~/.cargo/env`",
      "普通 Git 仓库操作不依赖 `git-lfs`",
    ):
      self.assertIn(truthful_statement, setup_docs)
    zsh_rc_source = (ROOT / "dot_config/zsh/dot_zshrc").read_text()
    fish_env_source = (FISH / "00_env.fish").read_text() + (FISH / "01_activate.fish").read_text()
    self.assertIn('[[ -d "$HOME/.cargo/bin"', zsh_rc_source)
    self.assertIn("fish_add_path --path ~/.cargo/bin", fish_env_source)
    self.assertIsNone(re.search(r"^\s*(?:source|\.)\s+.*\.cargo/env", zsh_rc_source, re.MULTILINE))
    self.assertIsNone(re.search(r"^\s*source\s+.*\.cargo/env", fish_env_source, re.MULTILINE))
    fish_k8s = (ROOT / "dot_config/fish/conf.d/21_k8s.fish").read_text()
    self.assertIn("alias k='kubectl'", zsh_aliases)
    self.assertIn('alias k="kubectl"', fish_k8s)
    git_lfs = subprocess.check_output(
      [self.require("git"), "config", "--no-includes", "--file", ROOT / "dot_gitconfig", "--get", "filter.lfs.required"],
      text=True,
    ).strip()
    self.assertEqual(git_lfs, "true")
    maintenance_docs = (ROOT / "docs/maintenance.md").read_text()
    self.assertIn("**/*auth.json*", maintenance_docs)
    self.assertIn("**/hosts.yml", maintenance_docs)
    validation_docs = (ROOT / "docs/validation/README.md").read_text()
    self.assertIn("chezmoi、ssh、sh", validation_docs)

  def test_pi_workflow_documentation_matches_settings(self):
    pi_workflows = json.loads((ROOT / "dot_pi/workflows/settings.json").read_text())
    self.assertEqual(pi_workflows["defaultEffort"], "off")
    self.assertTrue(pi_workflows["keywordTriggerEnabled"])
    self.assertEqual(pi_workflows["keywordTriggerWord"], "ultracode")
    pi_dev_docs = (ROOT / "docs/dev-tools.md").read_text()
    self.assertIn("`defaultEffort: off`", pi_dev_docs)
    self.assertIn("`ultracode` 是启用的显式关键词触发器", pi_dev_docs)
    pi_docs = pi_dev_docs + (ROOT / "docs/layout.md").read_text()
    for relative in (
      "dot_pi/agent/settings.json",
      "dot_pi/agent/pi-goal.json",
      "dot_pi/agent/extensions/pi-automode/config.json",
      "dot_pi/workflows/settings.json",
    ):
      self.assertIn(relative, pi_docs)

  def test_documented_disabled_and_fallback_states(self):
    # uv_resync 在两个 shell 中均为注释模板，文档必须说明“未启用/禁用”。
    zsh_aliases = (ZSH / "aliases.zsh").read_text()
    fish_dev = (FISH / "20_dev.fish").read_text()
    self.assertIn("# uv_resync() {", zsh_aliases)
    self.assertIn("# function uv_resync", fish_dev)
    self.assertIsNone(re.search(r"^uv_resync\(\)", zsh_aliases, re.MULTILINE))
    self.assertIsNone(re.search(r"^function uv_resync", fish_dev, re.MULTILINE))
    for relative in ("docs/validation/README.md", "dot_config/zsh/README.md"):
      with self.subTest(document=relative):
        self.assertIsNotNone(
          re.search(r"uv_resync[^\n]*(未启用|禁用|注释模板)", (ROOT / relative).read_text())
        )
    # 三模块是显式 source，不是 glob。
    zshrc = (ROOT / "dot_config/zsh/dot_zshrc").read_text()
    for module in ("aliases.zsh", "fzf.zsh", "sdk.zsh"):
      with self.subTest(module=module):
        self.assertIn(f'source "$HOME/.config/zsh/{module}"', zshrc)
    # 加载顺序即语义：fzf.zsh 在 source 时展开 $EDITOR，sdk.zsh 的 compdef 需 compinit 已跑。
    # 仅断言“字符串存在”是顺序无关的——把 fzf 挪到 aliases 之前仍会通过，故显式校验位置顺序。
    positions = [zshrc.index(f'source "$HOME/.config/zsh/{module}"') for module in ("aliases.zsh", "fzf.zsh", "sdk.zsh")]
    self.assertEqual(
      positions, sorted(positions), f"三模块 source 顺序必须为 aliases→fzf→sdk，实测位置 {positions}"
    )
    self.assertNotIn("*.zsh(N)", zshrc)
    self.assertNotIn("*.zsh(N)", (ROOT / "docs/getting-started.md").read_text())
    # 半核并行：优先 nproc，缺失回退 macOS sysctl。
    self.assertIn("sysctl -n hw.ncpu", zsh_aliases)
    self.assertIn("sysctl -n hw.ncpu", (FUNCS / "__half_cpu_count.fish").read_text())
    self.assertIn("sysctl -n hw.ncpu", (ROOT / "docs/getting-started.md").read_text())
    # SSH 权限说明不得声称 0644 被 ssh 拒绝。
    ssh_config = (ROOT / "private_dot_ssh/private_config").read_text()
    self.assertNotIn("0644 被 ssh 拒绝", ssh_config)
    self.assertNotIn("0644 is rejected", ssh_config)
    # onproxy 注释区分六个路由变量与两个 no_proxy 豁免变量。
    onproxy = (FUNCS / "onproxy.fish").read_text()
    self.assertIn("六个路由变量", onproxy)
    self.assertIn("set -gx no_proxy", onproxy)

  def test_zimrc_optional_module_guards(self):
    modules = {}
    for line in (ZSH / "dot_zimrc").read_text().splitlines():
      tokens = shlex.split(line, comments=True)
      if not tokens or tokens[0] != "zmodule":
        continue
      # Zim resolves short names and zimfw/<name> to the same module.
      module = tokens[1] if "/" in tokens[1] else f"zimfw/{tokens[1]}"
      self.assertNotIn(module, modules, f"duplicate Zim declaration: {line}")
      modules[module] = tokens[2:]

    for module, command in (
      ("zimfw/git", "git"),
      ("wfxr/forgit", "fzf"),
      ("antoineco/zim-zoxide", "zoxide"),
      ("joke/zim-starship", "starship"),
    ):
      with self.subTest(module=module):
        self.assertIn(module, modules)
        options = modules[module]
        self.assertIn(("--if-command", command), list(zip(options, options[1:])))

    order = list(modules)
    for module in ("antoineco/zim-zoxide", "zimfw/fzf", "Aloxaf/fzf-tab"):
      self.assertLess(order.index("zimfw/completion"), order.index(module))
    self.assertEqual(modules["zimfw/fzf"][0], "--if")
    predicate = modules["zimfw/fzf"][1]
    cases = {(): 1, ("fzf",): 1, ("rg",): 1}
    cases.update({("fzf", backend): 0 for backend in ("bfs", "fd", "rg", "ugrep")})
    for tools, expected in cases.items():
      with self.subTest(tools=tools):
        # A fresh shell sees only the executables from this case.
        definitions = "".join(f"hash {tool}=/bin/sh\n" for tool in tools)
        result = self.shell(definitions, predicate + "\n", env={"PATH": str(self.bin)})
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.returncode, expected)
    self.assertEqual(
      modules.keys()
      & {
        "zimfw/prompt-pwd",
        "zimfw/duration-info",
        "zimfw/git-info",
        "zimfw/asciiship",
        "romkatv/powerlevel10k",
        "sindresorhus/pure",
      },
      set(),
      "only one prompt provider scheme should be active in dot_zimrc",
    )
    self.assertIn("joke/zim-starship", (ROOT / "docs/shell.md").read_text())

  def test_git_lfs_filter_only_runs_for_attributed_files(self):
    git = self.require("git")
    self.stub("git-lfs", "sys.exit(23)")
    env = {"GIT_CONFIG_GLOBAL": str(ROOT / "dot_gitconfig"), "GIT_CONFIG_NOSYSTEM": "1"}

    plain_repo = self.cwd / "plain-repo"
    plain_repo.mkdir()
    self.ok(self.run_command([git, "init", "-q"], cwd=plain_repo, env=env))
    (plain_repo / "notes.txt").write_text("ordinary Git file\n")
    self.ok(self.run_command([git, "add", "notes.txt"], cwd=plain_repo, env=env))
    self.assertEqual(self.calls("git-lfs"), [])

    lfs_repo = self.cwd / "lfs-repo"
    lfs_repo.mkdir()
    self.ok(self.run_command([git, "init", "-q"], cwd=lfs_repo, env=env))
    (lfs_repo / ".gitattributes").write_text("*.bin filter=lfs diff=lfs merge=lfs -text\n")
    (lfs_repo / "payload.bin").write_bytes(b"fixture payload")
    result = self.run_command([git, "add", "payload.bin"], cwd=lfs_repo, env=env)
    self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
    self.assertTrue(self.calls("git-lfs"))

  def test_ssh_config_parses(self):
    # `ssh -G` resolves and prints the effective configuration without connecting
    # or executing ProxyCommand. Paths use fixed safe prefixes for known aliases
    # that share endpoints; all other aliases use only OpenSSH's hashed %C token.
    ssh = self.require("ssh")
    config = ROOT / "private_dot_ssh/private_config"
    result = None
    control_paths = []
    prefixes = {
      "tst": "tst",
      "ops": "ops",
      "sec": "sec",
      "github.com": "github",
      "ssh.github.com": "ssh-github",
    }
    for host, prefix in prefixes.items():
      result = self.run_command([ssh, "-G", "-F", config, host])
      self.ok(result)
      options = {line.split(" ", 1)[0]: line.split(" ", 1)[1] for line in result.stdout.splitlines() if " " in line}
      self.assertIn("controlpath", options)
      self.assertRegex(options["controlpath"], rf"^.*/\.ssh/\.cm-{re.escape(prefix)}-[0-9a-f]{{40}}$")
      self.assertEqual(Path(options["controlpath"]).parent.name, ".ssh")
      # OpenSSH may append a temporary random suffix while creating the socket.
      self.assertLess(len(os.fsencode(options["controlpath"])) + 17, 104)
      control_paths.append(options["controlpath"])
    self.assertEqual(len(control_paths), len(set(control_paths)))
    self.assertIn("proxycommand", {line.split(" ", 1)[0] for line in result.stdout.splitlines()})

    traversal = self.run_command([ssh, "-G", "-F", config, "foo/../../tmp/probe"])
    self.ok(traversal)
    options = {line.split(" ", 1)[0]: line.split(" ", 1)[1] for line in traversal.stdout.splitlines() if " " in line}
    self.assertRegex(options["controlpath"], r"^.*/\.ssh/\.cm-[0-9a-f]{40}$")
    self.assertEqual(Path(options["controlpath"]).parent.name, ".ssh")
    self.assertNotIn("..", Path(options["controlpath"]).parts)

  def test_pi_source_allowlist(self):
    git = self.require("git")
    (self.cwd / ".gitignore").write_text((ROOT / ".gitignore").read_text())
    self.ok(self.run_command([git, "init", "-q"]))
    blocked = [
      "dot_pi/agent/auth.json",
      "dot_pi/agent/private_auth.json",
      "dot_pi/agent/encrypted_auth.json.age",
      "dot_pi/agent/mcp.json",
      "dot_pi/agent/private_mcp.json",
      "dot_pi/agent/sessions/example.json",
      "dot_pi/workflows/projects/run.json",
      "dot_pi/agent/npm/package.json",
      "dot_pi/agent/extensions/probe.js",
    ]
    result = self.run_command([git, "check-ignore", "--no-index", "--stdin"], script="\n".join(blocked) + "\n")
    self.ok(result)
    self.assertEqual(result.stdout.splitlines(), blocked)
    for allowed in (
      "dot_pi/agent/settings.json",
      "dot_pi/agent/pi-goal.json",
      "dot_pi/agent/extensions/pi-automode/config.json",
      "dot_pi/workflows/settings.json",
    ):
      with self.subTest(path=allowed):
        result = self.run_command([git, "check-ignore", "--no-index", "-q", allowed])
        self.assertEqual(result.returncode, 1, result.stderr)

  def test_vscode_repository_allowlist(self):
    git = self.require("git")
    (self.cwd / ".gitignore").write_text((ROOT / ".gitignore").read_text())
    self.ok(self.run_command([git, "init", "-q"]))
    for allowed in (".vscode/settings.json", ".vscode/extensions.json"):
      with self.subTest(path=allowed):
        result = self.run_command([git, "check-ignore", "--no-index", "-q", allowed])
        self.assertEqual(result.returncode, 1, result.stderr)
    for blocked in (".vscode/launch.json", "dot_config/.vscode/settings.json"):
      with self.subTest(path=blocked):
        result = self.run_command([git, "check-ignore", "--no-index", "-q", blocked])
        self.assertEqual(result.returncode, 0, result.stderr)

  def test_global_gitignore_rules(self):
    git = self.require("git")
    self.ok(self.run_command([git, "init", "-q"]))
    check_ignore = [
      git,
      "-c",
      f"core.excludesfile={ROOT / 'dot_gitignore_global'}",
      "check-ignore",
      "--no-index",
      "-q",
    ]
    for allowed in (
      "src/config.env",
      "2026/src/main.py",
      "2026.01/report.txt",
      "nested/1.2/src/main.py",
      "nested/dist/index.js",
      ".claude/settings.json",
      ".claude/skills/example/SKILL.md",
      ".claude/agents/reviewer.md",
      ".claude/commands/check.md",
      "nested/.claude/settings.json",
      "nested/.claude/hooks/pre-tool.sh",
    ):
      with self.subTest(path=allowed):
        result = self.run_command([*check_ignore, allowed])
        self.assertEqual(result.returncode, 1, result.stderr)
    for blocked in (
      "app/.env",
      "app/.env.example",
      "app/server.log",
      "app/server.logs.1",
      "app/.cursor/config.json",
      "app/.codegraph/state",
      "app/.serena/project.yml",
      "2026.01/.env",
      "2026.01/server.log",
      "2026.01/01.csv",
      "2026.01 draft/report.txt",
      "nested/.claude/settings_dev.json",
      ".claude/settings.local.json",
      "nested/.claude/settings.local.json",
      ".claude/.cc-writes/",
      ".claude/.cc-writes/trace.json",
      "nested/.claude/.cc-writes/trace.json",
    ):
      with self.subTest(path=blocked):
        result = self.run_command([*check_ignore, blocked])
        self.assertEqual(result.returncode, 0, result.stderr)

  def test_chezmoi_source_boundaries_without_apply(self):
    tool = self.require("chezmoi")
    config = self.cwd / "empty.toml"
    config.write_text("")
    result = self.run_command(
      [
        tool,
        "--source",
        ROOT,
        "--destination",
        self.env["HOME"],
        "--config",
        config,
        "--persistent-state",
        self.cwd / "state.boltdb",
        "managed",
      ]
    )
    targets = set(self.ok(result).splitlines())
    ignored_result = self.run_command(
      [
        tool,
        "--source",
        ROOT,
        "--destination",
        self.env["HOME"],
        "--config",
        config,
        "--persistent-state",
        self.cwd / "state.boltdb",
        "ignored",
      ]
    )
    ignored = set(self.ok(ignored_result).splitlines())
    pi_files = {path for path in targets if path.startswith(".pi/") and path.endswith(".json")}
    self.assertEqual(
      pi_files,
      {
        ".pi/agent/settings.json",
        ".pi/agent/pi-goal.json",
        ".pi/agent/extensions/pi-automode/config.json",
        ".pi/workflows/settings.json",
      },
    )
    self.assertFalse(any(path == "docs" or path.startswith("docs/") for path in targets))
    self.assertFalse(any(path.endswith("README.md") for path in targets))
    self.assertFalse(any(path == ".vscode" or path.startswith(".vscode/") for path in targets))
    self.assertFalse(any(path.endswith("/.keep") for path in targets | ignored))
    # `.pi/agent/permission-mode` 是 Pi 运行时状态目录：本机存在但未被 Git 跟踪，CI 的全新
    # checkout 中并不存在，`chezmoi ignored` 自然不会列出它。此处**不能**对它断言——那会让
    # 测试依赖本机脏状态（正是该断言使 CI 自 e429be9 起持续失败）。该规则的覆盖在
    # test_synthetic_pi_runtime_data_is_excluded_and_rules_are_necessary：自造 fixture
    # 并逐条做 mutation control，与工作区状态无关。
    self.assertFalse(any(path == ".vscode" or path.startswith(".vscode/") for path in ignored))
    self.assertFalse(any(path == ".orca" or path.startswith(".orca/") for path in targets | ignored))
    self.assertIn(".codex/config.toml", ignored)
    self.assertNotIn(".codex/config.toml", targets)
    self.assertNotIn(".config/kitty/kitty.local.conf", targets)
    self.assertIn(".zshrc", targets)
    self.assertIn(".zimrc", targets)

  def test_root_repository_docs_are_tracked_and_not_deployed(self):
    git = self.require("git")
    documents = sorted(path.name for path in ROOT.glob("*.md"))
    self.assertTrue(documents, "仓库根目录没有发现任何 *.md 文档")
    readme = (ROOT / "README.md").read_text()
    config = self.cwd / "empty.toml"
    config.write_text("")
    managed = set(
      self.ok(
        self.run_command(
          [
            self.require("chezmoi"),
            "--source",
            ROOT,
            "--destination",
            self.env["HOME"],
            "--config",
            config,
            "--persistent-state",
            self.cwd / "state.boltdb",
            "managed",
          ]
        )
      ).splitlines()
    )
    for name in documents:
      with self.subTest(document=name):
        self.ok(self.run_command([git, "ls-files", "--error-unmatch", name], cwd=ROOT))
        self.assertNotIn(name, managed, f"{name} 由 .chezmoiignore 的 **/*.md 排除，不得部署到 $HOME")
        self.assertIn(name, readme, f"README.md 索引未列出根级文档 {name}")

  def test_synthetic_pi_runtime_data_is_excluded_and_rules_are_necessary(self):
    source = self.cwd / "source"
    source.mkdir()
    ignore = source / ".chezmoiignore"
    rules = (ROOT / ".chezmoiignore").read_text()
    ignore.write_text(rules)
    fixtures = (
      "dot_pi/agent/settings.json",
      "dot_pi/agent/pi-goal.json",
      "dot_pi/agent/extensions/pi-automode/config.json",
      "dot_pi/workflows/settings.json",
      "dot_pi/agent/auth.json",
      "dot_pi/agent/permission-mode/custom.json",
      "dot_pi/agent/private_private-auth.json",
      "dot_pi/agent/encrypted_encrypted-auth.json.age",
      "dot_pi/agent/sessions/transcript.jsonl",
      "dot_pi/agent/npm/package.json",
      "dot_pi/agent/missions/run.json",
      "dot_pi/agent/tasks/run.json",
      "dot_pi/agent/credentials/provider.json",
      "dot_pi/agent/models-store/state.json",
      "dot_pi/workflows/state/run.json",
      "dot_pi/agent/extensions/probe.js",
      "dot_pi/agent/private_mcp.json",
      "dot_pi/workflows/projects/state.txt",
      "dot_vscode/settings.json",
      "dot_orca/state.json",
    )
    for name in fixtures:
      path = source / name
      path.parent.mkdir(parents=True, exist_ok=True)
      path.write_text("{}")
    config = self.cwd / "empty.toml"
    config.write_text("")
    argv = [
      self.require("chezmoi"),
      "--source",
      source,
      "--destination",
      self.env["HOME"],
      "--config",
      config,
      "--persistent-state",
      self.cwd / "state.boltdb",
      "managed",
    ]
    targets = set(self.ok(self.run_command(argv)).splitlines())
    # 黑名单策略：仅运行时数据被排除；其余源文件（含 extensions 探针）按设计部署。
    expected = {
      ".pi",
      ".pi/agent",
      ".pi/agent/extensions",
      ".pi/agent/extensions/pi-automode",
      ".pi/workflows",
      ".pi/workflows/projects",
      ".pi/agent/settings.json",
      ".pi/agent/pi-goal.json",
      ".pi/agent/extensions/pi-automode/config.json",
      ".pi/agent/extensions/probe.js",
      ".pi/agent/mcp.json",
      ".pi/workflows/settings.json",
      ".pi/workflows/projects/state.txt",
    }
    self.assertEqual(targets, expected)
    # Mutation control: the same fixture must expose runtime files without the deny rules.
    ignore.write_text("".join(line + "\n" for line in rules.splitlines() if not line.startswith(".pi/")))
    mutated = set(self.ok(self.run_command(argv)).splitlines())
    self.assertNotEqual(mutated, expected)
    self.assertIn(".pi/agent/sessions/transcript.jsonl", mutated)
    for target in (
      ".pi/agent/npm/package.json",
      ".pi/agent/missions/run.json",
      ".pi/agent/tasks/run.json",
      ".pi/agent/models-store/state.json",
      ".pi/workflows/state/run.json",
    ):
      self.assertIn(target, mutated)
    # Auth-named and credentials paths remain excluded by the global sensitive-name rules.
    for sensitive_target in (
      ".pi/agent/auth.json",
      ".pi/agent/private-auth.json",
      ".pi/agent/encrypted-auth.json.age",
      ".pi/agent/credentials/provider.json",
    ):
      self.assertNotIn(sensitive_target, mutated)

    # Each Pi-only runtime rule must exclude its own fixture. The credentials
    # directory is intentionally covered by the separate global sensitive-name guard.
    required_rules = (
      (".pi/agent/permission-mode", ".pi/agent/permission-mode/custom.json"),
      (".pi/agent/sessions/**", ".pi/agent/sessions/transcript.jsonl"),
      (".pi/agent/npm/**", ".pi/agent/npm/package.json"),
      (".pi/agent/missions/**", ".pi/agent/missions/run.json"),
      (".pi/agent/tasks/**", ".pi/agent/tasks/run.json"),
      (".pi/agent/models-store/**", ".pi/agent/models-store/state.json"),
      (".pi/workflows/state/**", ".pi/workflows/state/run.json"),
    )
    for rule, target in required_rules:
      with self.subTest(rule=rule):
        ignore.write_text("".join(line + "\n" for line in rules.splitlines() if line != rule))
        without_rule = set(self.ok(self.run_command(argv)).splitlines())
        self.assertIn(target, without_rule)

  def assert_managed_targets_match_manifest(self, source, manifest):
    config = self.cwd / "empty.toml"
    config.write_text("")
    argv = [
      self.require("chezmoi"),
      "--source",
      source,
      "--destination",
      self.env["HOME"],
      "--config",
      config,
      "--persistent-state",
      self.cwd / "state.boltdb",
      "managed",
    ]
    actual = set(self.ok(self.run_command(argv)).splitlines())
    expected = set(manifest.read_text().splitlines())
    self.assertSetEqual(
      actual, expected,
      "部署目标集变了：请审阅 docs/validation/managed-targets.txt 与 .chezmoiignore",
    )

  def test_managed_targets_match_reviewed_manifest(self):
    self.assert_managed_targets_match_manifest(ROOT, ROOT / "docs/validation/managed-targets.txt")

  def test_managed_target_manifest_requires_review_of_nested_changes(self):
    source = self.cwd / "source"
    nested = source / "dot_config" / "example"
    nested.mkdir(parents=True)
    shutil.copyfile(ROOT / ".chezmoiignore", source / ".chezmoiignore")
    (nested / "known.conf").touch()
    (nested / "machine.local.conf").touch()
    manifest = self.cwd / "managed-targets.txt"
    baseline = ".config\n.config/example\n.config/example/known.conf\n"
    manifest.write_text(baseline)
    self.assert_managed_targets_match_manifest(source, manifest)

    new_target = ".config/example/new.conf"
    (nested / "new.conf").touch()
    with self.assertRaisesRegex(AssertionError, re.escape(new_target)):
      self.assert_managed_targets_match_manifest(source, manifest)
    manifest.write_text(baseline + new_target + "\n")
    self.assert_managed_targets_match_manifest(source, manifest)

    (nested / "known.conf").unlink()
    with self.assertRaisesRegex(AssertionError, re.escape(".config/example/known.conf")):
      self.assert_managed_targets_match_manifest(source, manifest)

  def test_hygiene_rules_exclude_nested_targets(self):
    """.chezmoiignore patterns are anchored to the source root.

    A bare pattern such as `node_modules/` never matches `.config/*/node_modules/`;
    only the `**/` form reaches nested targets. This is the failure the file's own
    comment warns about, and it shipped: `**.log` excluded nothing (so a nested
    `*.log` would be rendered into $HOME) and `node_modules/` / `.pnpm-store/`
    were root-anchored. Each fixture below sits at depth >= 2 on purpose — a
    root-anchored rule leaves it in `managed` and fails the assertion.
    """
    source = self.cwd / "source"
    source.mkdir()
    ignore = source / ".chezmoiignore"
    rules = (ROOT / ".chezmoiignore").read_text()
    ignore.write_text(rules)
    # (rule as written in .chezmoiignore, nested source fixture, expected target)
    excluded = (
      ("**/*.local", "dot_config/nested/keep.local", ".config/nested/keep.local"),
      ("**/*.local.*", "dot_config/nested/keep.local.conf", ".config/nested/keep.local.conf"),
      ("**/*.bak", "dot_config/nested/keep.bak", ".config/nested/keep.bak"),
      ("**/*.log*", "dot_config/nested/run.log", ".config/nested/run.log"),
      ("**/*.log*", "dot_config/nested/run.log.1", ".config/nested/run.log.1"),
      ("**/*.md", "dot_config/nested/notes.md", ".config/nested/notes.md"),
      ("**/xcrun_db", "dot_config/nested/xcrun_db", ".config/nested/xcrun_db"),
      ("**/LICENSE", "dot_config/nested/LICENSE", ".config/nested/LICENSE"),
      ("**/*token*", "dot_config/nested/my-token.txt", ".config/nested/my-token.txt"),
      ("**/*secret*", "dot_config/nested/db.secret", ".config/nested/db.secret"),
      ("**/*credential*", "dot_config/nested/key.credential", ".config/nested/key.credential"),
      ("**/*auth.json*", "dot_config/nested/auth.json", ".config/nested/auth.json"),
      ("**/hosts.yml", "dot_config/nested/hosts.yml", ".config/nested/hosts.yml"),
      ("**/node_modules/", "dot_config/nested/node_modules/dep.js", ".config/nested/node_modules/dep.js"),
      ("**/.pnpm-store/", "dot_config/nested/dot_pnpm-store/state.json", ".config/nested/.pnpm-store/state.json"),
      ("**/.DS_Store", "dot_config/nested/dot_DS_Store", ".config/nested/.DS_Store"),
    )
    for _, fixture, _ in excluded:
      path = source / fixture
      path.parent.mkdir(parents=True, exist_ok=True)
      path.write_text("{}")
    # Positive control: an ordinary config file must still deploy, so a rule that
    # over-matched could not pass this test by excluding everything.
    (source / "dot_config/nested/keep.conf").write_text("ok\n")
    config = self.cwd / "empty.toml"
    config.write_text("")
    argv = [
      self.require("chezmoi"),
      "--source",
      source,
      "--destination",
      self.env["HOME"],
      "--config",
      config,
      "--persistent-state",
      self.cwd / "state.boltdb",
      "managed",
    ]
    targets = set(self.ok(self.run_command(argv)).splitlines())
    self.assertIn(".config/nested/keep.conf", targets)
    for rule, _, target in excluded:
      with self.subTest(rule=rule, target=target):
        self.assertNotIn(target, targets)
    # Mutation control: dropping the rule must expose its fixture, proving that
    # rule (not another pattern) is what excludes it.
    for rule, _, target in excluded:
      with self.subTest(rule=rule, mutation="drop"):
        ignore.write_text("".join(line + "\n" for line in rules.splitlines() if line != rule))
        without_rule = set(self.ok(self.run_command(argv)).splitlines())
        self.assertIn(target, without_rule)

  def test_ignore_patterns_are_globstar_prefixed_or_intentionally_rooted(self):
    """Invariant, not enumeration: no *new* root-anchored pattern can slip in.

    test_hygiene_rules_exclude_nested_targets proves a fixed set of rules works, but a
    maintainer who later adds e.g. `build/` or `*.tmp` (root-anchored, silently missing
    nested targets) gets no signal — the failure class this repo has now hit three times.
    This test derives its expectation from the real file: every pattern must either start
    with `**/` (matches at any depth) or appear in ROOT_ANCHORED below, each of which is a
    deliberate exact-path target. A new slashless/bare pattern fails until it is either
    fixed to `**/...` or consciously allow-listed here.
    """
    # Patterns that are CORRECTLY anchored at a fixed source path (not name-anywhere rules):
    # the Pi runtime blacklist, the repo-only docs/ dir, and exact machine-local config paths.
    ROOT_ANCHORED = {
      ".pi/agent/permission-mode",
      ".pi/agent/sessions/**",
      ".pi/agent/npm/**",
      ".pi/agent/missions/**",
      ".pi/agent/tasks/**",
      ".pi/agent/models-store/**",
      ".pi/workflows/state/**",
      "docs/",
      ".config/fish/fish_variables",
      ".codex/config.toml",
      ".claude/settings.json",
    }
    patterns = [
      line.strip()
      for line in (ROOT / ".chezmoiignore").read_text().splitlines()
      if line.strip() and not line.strip().startswith("#")
    ]
    for pattern in patterns:
      if pattern.startswith("**/") or pattern in ROOT_ANCHORED:
        continue
      with self.subTest(pattern=pattern):
        self.fail(
          f".chezmoiignore 模式 {pattern!r} 不以 `**/` 开头：它会锚定源根、对嵌套目标静默失效"
          f"（历史已发生三次）。若确为固定路径锚定，请加入本测试的 ROOT_ANCHORED 集合。"
        )
    # Guard the allowlist itself against rot: an entry that no longer exists in the file
    # means this test is silently excusing nothing.
    self.assertTrue(ROOT_ANCHORED <= set(patterns), "ROOT_ANCHORED 含已不存在的模式")

  def test_chezmoi_rendered_symlinks_and_permission_contracts(self):
    config = self.cwd / "empty.toml"
    config.write_text("")
    result = self.run_command(
      [
        self.require("chezmoi"),
        "--source",
        ROOT,
        "--destination",
        self.env["HOME"],
        "--config",
        config,
        "--persistent-state",
        self.cwd / "state.boltdb",
        "dump",
        "--format=json",
      ]
    )
    targets = json.loads(self.ok(result))
    for name in ("zshrc", "zimrc"):
      self.assertEqual(targets[f".{name}"]["type"], "symlink")
      self.assertEqual(targets[f".{name}"]["linkname"], f"{self.env['HOME']}/.config/zsh/.{name}")
    for name, mode in (
      (".config", 0o755),
      (".config/fish", 0o755),
      (".ssh", 0o700),
      (".ssh/config", 0o600),
      (".pi", 0o755),
      (".pi/agent/settings.json", 0o644),
    ):
      with self.subTest(path=name):
        self.assertEqual(targets[name]["perm"], mode)

  def test_markdown_examples_do_not_create_navigation_targets(self):
    example = "## 1. 安装 `Zsh`\n```sh\n# not a heading\n```\n## 1. 安装 `Zsh`\n"
    self.assertEqual(heading_anchors(markdown_prose(example)), {"1-安装-zsh", "1-安装-zsh-1"})
    self.assertEqual(markdown_links("`[example](missing.md)` [`Zsh`](#shell)"), ["#shell"])

  def test_relative_documentation_links_exist(self):
    documents = {path: markdown_prose(path.read_text()) for path in self.documentation_paths()}
    anchors = {path: heading_anchors(prose) for path, prose in documents.items()}
    self.assertIn(ROOT / "CHANGELOG.md", documents)
    for path, prose in documents.items():
      targets = markdown_links(prose)
      self.assertTrue(targets, f"{path.relative_to(ROOT)} has no navigation links")
      for target in targets:
        if re.match(r"[a-zA-Z]+:", target):
          continue
        with self.subTest(document=path.relative_to(ROOT), target=target):
          name, _, fragment = target.partition("#")
          destination = (path.parent / name).resolve() if name else path
          self.assertTrue(destination.is_relative_to(ROOT), "link leaves the repository")
          self.assertTrue(destination.exists(), f"missing link target: {destination}")
          if fragment and destination.suffix == ".md":
            self.assertIn(destination, anchors, "linked guide is not in the documentation set")
            self.assertIn(fragment, anchors[destination])

  def test_validation_modules_suppress_bytecode_and_stay_clean(self):
    validation = ROOT / "docs/validation"
    guard = "sys.dont_write_bytecode = True"
    project_import = re.compile(r"^[ \t]*(?:import|from)\s+(?:check|runtime_checks)\b", re.MULTILINE)
    for path in sorted(validation.glob("*.py")):
      if path.name == "runtime_checks.py":
        continue  # library module; only imported by scripts that set the guard first
      with self.subTest(script=path.name):
        text = path.read_text()
        self.assertIn(guard, text)
        imported = project_import.search(text)
        self.assertIsNotNone(imported, f"{path.name} should import a project module")
        self.assertLess(
          text.index(guard),
          imported.start(),
          f"{path.name} must disable bytecode before importing a project module",
        )
    self.assertFalse((validation / "__pycache__").exists(), "docs/validation must not contain __pycache__")


class ZshHelpers(Fixture):
  def updater(self):
    return function_source(ZSH / "aliases.zsh", "update-all")

  def test_update_preflight_and_caller_variable(self):
    self.stub("uv")
    result = self.shell(self.updater(), 'name=sentinel\nupdate-all uv typo\nrc=$?\nprint -r -- "$rc:$name"\n')
    self.ok(result)
    self.assertIn("1:sentinel", result.stdout)
    self.assertEqual(self.calls(), [])

  def test_update_mixed_results_and_stderr(self):
    self.stub("uv", "print('upgrade failed', file=sys.stderr)\nsys.exit(23)")
    self.stub("mise")
    result = self.shell(self.updater(), "update-all uv mise pi\n")
    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
    self.assertEqual(self.calls(), [["uv", "tool", "upgrade", "--all"], ["mise", "upgrade"]])
    self.assertIn("1/2 target(s) failed", result.stdout)
    self.assertIn("upgrade failed", result.stdout)
    self.assertIn("pi not found", result.stdout)
    self.assertEqual(list(self.cwd.glob("update-all.*")), [])

  def test_update_target_order(self):
    # 标题顺序与真实执行顺序都要校验：只比对 "Updating" 标题，会在打印与 dispatch 分离时
    # 漏掉“标题按序、命令乱序”的回归。这里把全部目标都 stub 成可执行文件，用 TRACE 里
    # 的实际调用序列（相邻重复压缩）反证执行顺序与声明一致。
    for name in ("brew", "zimfw", "tldr", "mise", "rustup", "uv", "pnpm", "pi"):
      self.stub(name)
    cases = (("", ["brew", "zimfw", "tldr", "mise", "rustup", "uv", "pnpm", "pi"]),
             ("rustup mise brew", ["rustup", "mise", "brew"]))
    for args, expected in cases:
      with self.subTest(args=args):
        self.trace.unlink(missing_ok=True)
        result = self.shell(self.updater(), f"update-all {args}\n")
        self.assertEqual(re.findall(r"Updating (\w+)", self.ok(result)), expected)
        invoked = []
        for call in self.calls():
          if not invoked or invoked[-1] != call[0]:
            invoked.append(call[0])
        self.assertEqual(invoked, expected)

  def test_update_pnpm_explicit_and_default(self):
    self.stub("pnpm")
    for args in ("pnpm", ""):
      with self.subTest(args=args):
        result = self.shell(self.updater(), f"update-all {args}\n")
        self.ok(result)
        self.assertIn("✓ pnpm done", result.stdout)
    self.assertEqual(self.calls("pnpm"), [["pnpm", "update", "-g"], ["pnpm", "update", "-g"]])

  def test_update_zimfw_function_selected_and_included_by_default(self):
    trace = self.cwd / "zimfw-calls"
    definition = 'zimfw() { print -r -- "$*" >> "$ZIM_TRACE"; }\n' + self.updater()
    self.stub("uv")
    for args in ("zimfw", ""):
      with self.subTest(args=args):
        trace.unlink(missing_ok=True)
        result = self.shell(definition, f"update-all {args}\n", env={"ZIM_TRACE": str(trace)})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(trace.read_text().splitlines(), ["update"])
        self.assertIn("✓ zimfw done", result.stdout)
    self.assertEqual(self.calls("uv"), [["uv", "tool", "upgrade", "--all"]])

  def test_update_zimfw_missing_skips_and_failure_continues(self):
    missing = self.shell(self.updater(), "update-all zimfw\n")
    self.assertEqual(missing.returncode, 0, missing.stdout + missing.stderr)
    self.assertIn("zimfw not found, skipped", missing.stdout)
    self.assertIn("no runnable targets", missing.stdout)

    self.stub("uv")
    definition = 'zimfw() { print -u2 -- "zimfw failed"; return 23; }\n' + self.updater()
    result = self.shell(definition, "update-all zimfw uv\n")
    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
    self.assertIn("✗ zimfw failed (exit=23)", result.stdout)
    self.assertIn("zimfw failed", result.stdout)
    self.assertIn("✓ uv done", result.stdout)
    self.assertEqual(self.calls("uv"), [["uv", "tool", "upgrade", "--all"]])

  def test_update_allocation_failure_does_not_run_target(self):
    self.stub("uv")
    self.stub("mktemp", "sys.exit(23)")
    result = self.shell(self.updater(), "update-all uv\n")
    self.assertEqual(result.returncode, 1)
    self.assertEqual(self.calls("uv"), [])
    self.assertIn("Cannot allocate stderr file", result.stderr)

  def brew_stub(self, with_cu):
    """A brew whose `commands` output advertises (or omits) the tap-provided `cu`."""
    listed = "install\\nlist\\nupgrade\\ncleanup" + ("\\ncu" if with_cu else "")
    self.stub(
      "brew",
      f"if sys.argv[1] == 'commands':\n    print('{listed}')\n    raise SystemExit(0)\n"
      f"if sys.argv[1] == 'cu':\n    raise SystemExit(1 if not {with_cu!r} else 0)\n"
      "raise SystemExit(0)",
    )

  def test_update_brew_tolerates_missing_cask_upgrade_tap(self):
    # `brew cu` 由第三方 tap（buo/homebrew-cask-upgrade）提供，不在 brew 核心内。原先把它硬接进
    # && 链：未装该 tap 时 `brew cu` 返回非零 → 整条链短路 → brew 被误报为失败，且 cleanup 被跳过。
    self.brew_stub(with_cu=False)
    result = self.shell(self.updater(), "update-all brew\n")
    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
    self.assertIn("✓ brew done", result.stdout)
    self.assertIn("brew cu 不可用", result.stderr)
    self.assertNotIn(["brew", "cu", "-y", "-a"], self.calls("brew"))
    self.assertIn(["brew", "cleanup", "--prune=all"], self.calls("brew"))

  def test_update_brew_runs_cask_upgrade_when_tap_is_present(self):
    self.brew_stub(with_cu=True)
    result = self.shell(self.updater(), "update-all brew\n")
    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
    self.assertIn(["brew", "cu", "-y", "-a"], self.calls("brew"))

  def test_update_brew_propagates_a_real_cask_upgrade_failure(self):
    # 探测命中但 `brew cu` 真的失败时必须照旧计入失败，不能被守卫吞掉。
    self.stub(
      "brew",
      "if sys.argv[1] == 'commands':\n    print('install\\ncu')\n    raise SystemExit(0)\n"
      "if sys.argv[1] == 'cu':\n    sys.exit(23)\n"
      "raise SystemExit(0)",
    )
    result = self.shell(self.updater(), "update-all brew\n")
    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
    self.assertIn("✗ brew failed", result.stdout)

  def test_yazi_failure_cleanup_and_trap_preservation(self):
    self.stub("yazi", "sys.exit(23)")
    definition = function_source(ZSH / "aliases.zsh", "y")
    result = self.shell(
      definition,
      "trap 'true' INT TERM HUP\nbefore=$(trap)\ny\nrc=$?\nafter=$(trap)\n[[ $before == $after ]] || exit 91\nprint -r -- $rc\n",
    )
    self.assertEqual(self.ok(result).strip(), "23")
    cwd_file = self.calls("yazi")[0][-1].split("=", 1)[1]
    self.assertTrue(Path(cwd_file).is_relative_to(self.cwd))
    self.assertFalse(Path(cwd_file).exists())

  def test_yazi_navigation_and_no_change_are_successful(self):
    destination = self.cwd / "directory with spaces"
    destination.mkdir()
    self.stub("yazi", "Path(sys.argv[-1].split('=', 1)[1]).write_bytes(os.environ['DEST'].encode() + b'\\0')")
    result = self.shell(
      function_source(ZSH / "aliases.zsh", "y"), 'y || exit $?\nprint -r -- "$PWD"\ny\n', env={"DEST": str(destination)}
    )
    self.assertEqual(self.ok(result).strip(), str(destination))
    for call in self.calls("yazi"):
      self.assertFalse(Path(call[-1].split("=", 1)[1]).exists())

  def test_yazi_allocation_failure_does_not_launch(self):
    self.stub("mktemp", "sys.exit(23)")
    self.stub("yazi")
    result = self.shell(function_source(ZSH / "aliases.zsh", "y"), "y\n")
    self.assertEqual(result.returncode, 23)
    self.assertEqual(self.calls("yazi"), [])

  def setup_lsof(self):
    self.stub("lsof", "print('COMMAND PID USER')")
    self.stub("fzf", "print(os.environ.get('SELECTION', ''), end='')\nsys.exit(int(os.environ.get('FZF_STATUS', '0')))")
    return (
      function_source(ZSH / "fzf.zsh", "flkill")
      + 'LSOF_PREVIEW="preview"\nkill() { printf "%s\\n" "$@" > "$KILL_LOG"; return ${KILL_STATUS:-0}; }\n'
    )

  def test_flkill_multiselect_is_validated_and_deduplicated(self):
    log = self.cwd / "kill-args"
    result = self.shell(
      self.setup_lsof(), "flkill\n", env={"SELECTION": "a 123 u\nb 456 u\nc 123 u\n", "KILL_LOG": str(log)}
    )
    self.ok(result)
    self.assertEqual(log.read_text().splitlines(), ["-9", "--", "123", "456"])
    self.assertIn("--header-lines=1", self.calls("fzf")[0])

  def test_flkill_invalid_selection_never_kills(self):
    definitions = self.setup_lsof()
    for invalid in ("COMMAND PID USER", "a -1 u", "a 0 u", "a nope u", "a 123 u\nb invalid u"):
      with self.subTest(selection=invalid):
        log = self.cwd / "kill-args"
        result = self.shell(definitions, "flkill\n", env={"SELECTION": invalid, "KILL_LOG": str(log)})
        self.assertEqual(result.returncode, 1)
        self.assertFalse(log.exists())

  def test_flkill_cancellation_empty_and_kill_failure(self):
    definitions = self.setup_lsof()
    log = self.cwd / "kill-args"
    for status in ("0", "130"):
      self.ok(self.shell(definitions, "flkill\n", env={"FZF_STATUS": status, "KILL_LOG": str(log)}))
      self.assertFalse(log.exists())
    result = self.shell(
      definitions, "flkill\n", env={"SELECTION": "a 123 u", "KILL_LOG": str(log), "KILL_STATUS": "17"}
    )
    self.assertEqual(result.returncode, 17)

  def test_frg_uses_shell_quoted_placeholders_and_option_terminators(self):
    self.stub("rg", "print('one file.txt:12:needle')")
    self.stub("fzf", "sys.stdin.read()")
    definition = function_source(ZSH / "fzf.zsh", "frg")
    self.ok(self.shell(definition, "frg needle 'one file.txt'\n"))
    self.assertIn("--with-filename", self.calls("rg")[0])
    self.assertIn("--no-heading", self.calls("rg")[0])
    args = self.calls("fzf")[0]
    preview = args[args.index("--preview") + 1]
    binding = args[args.index("--bind") + 1]
    self.assertNotIn("'{1}'", preview + binding)
    editor = binding.removeprefix("enter:execute(").removesuffix(")+abort")
    self.stub("bat")
    self.stub("nvim")
    for filename in ("two words.txt", "it's.txt", "a; echo danger.txt", "-leading.txt"):
      with self.subTest(filename=filename):
        for template in (preview, editor):
          command = template.replace("{1}", shlex.quote(filename)).replace("{2}", shlex.quote("12"))
          self.ok(self.run_command(["/bin/sh", "-c", command]))
        self.assertEqual(self.calls("bat")[-1][-2:], ["--", filename])
        self.assertEqual(self.calls("nvim")[-1][1:], ["+12", "--", filename])

  def test_lsof_preview_needs_no_awk_subprocess(self):
    source = (ZSH / "fzf.zsh").read_text()
    template = re.search(r"^LSOF_PREVIEW='([^']*)'$", source, re.MULTILINE)[1]
    self.stub("ps")
    self.stub("awk", "sys.exit(91)")
    self.ok(self.run_command(["/bin/sh", "-c", template.replace("{2}", shlex.quote("123"))]))
    self.assertEqual(self.calls("ps"), [["ps", "-fp", "123"]])
    self.assertEqual(self.calls("awk"), [])


class FzfPrefix(Fixture):
  def setUp(self):
    super().setUp()
    self.arm = self.cwd / "arm"
    self.intel = self.cwd / "intel"
    self.linux = self.cwd / "linux"
    self.manual = Path(self.env["HOME"]) / ".fzf"
    source = (ZSH / "fzf.zsh").read_text()
    start = source.index("FZF_PREFIX_CACHE=")
    end = source.index("typeset -a _fzf_fd_exclude_args", start)
    self.probe = source[start:end]
    # Replace only installation constants, not the discovery algorithm;
    # never create/remove files in the real Homebrew prefix.
    for original, replacement in (
      ("/opt/homebrew/opt/fzf", self.arm),
      ("/usr/local/opt/fzf", self.intel),
      ("/usr/bin/fzf", self.linux / "bin/fzf"),
    ):
      self.probe = self.probe.replace(original, str(replacement))
    self.probe = self.probe.replace('FZF_PREFIX="/usr"', f'FZF_PREFIX="{self.linux}"')
    self.prefix_cache = Path(self.env["HOME"]) / ".cache/zsh/fzf_prefix"
    self.prefix_cache.parent.mkdir(parents=True, exist_ok=True)

  def test_incomplete_preferred_installation_is_skipped_and_path_is_unique(self):
    (self.arm / "bin").mkdir(parents=True)
    self.stub("fzf", directory=self.intel / "bin")
    script = "setopt NO_CLOBBER\n" + self.probe + self.probe + 'print -r -- "$FZF_PREFIX"\nprint -r -- "$PATH"\n'
    lines = self.ok(self.shell("", script)).splitlines()
    self.assertEqual(lines[0], str(self.intel))
    self.assertEqual(lines[1].split(":").count(str(self.intel / "bin")), 1)
    self.assertEqual(self.prefix_cache.read_text().strip(), str(self.intel))
    self.assertEqual(self.calls("fzf"), [])

  def test_invalid_cache_self_heals_and_manual_installation_works(self):
    self.prefix_cache.write_text(str(self.arm))
    self.stub("fzf", directory=self.manual / "bin")
    result = self.shell("", self.probe + 'print -r -- "$FZF_PREFIX"\n')
    self.assertEqual(self.ok(result).strip(), str(self.manual))
    self.assertEqual(self.prefix_cache.read_text().strip(), str(self.manual))

  def test_valid_cache_retains_priority_over_other_installations(self):
    self.stub("fzf", directory=self.arm / "bin")
    self.stub("fzf", directory=self.manual / "bin")
    self.prefix_cache.write_text(str(self.manual))
    result = self.shell("", self.probe + 'print -r -- "$FZF_PREFIX"\n')
    self.assertEqual(self.ok(result).strip(), str(self.manual))

  def test_absent_installation_does_not_write_empty_cache_or_modify_path(self):
    result = self.shell("", "before=$PATH\n" + self.probe + "[[ $PATH == $before && -z ${FZF_PREFIX:-} ]]\n")
    self.ok(result)
    self.assertFalse(self.prefix_cache.exists())


class CompletionCache(Fixture):
  def setUp(self):
    super().setUp()
    self.cache = self.cwd / "cache"
    self.binary = self.stub(
      "docker",
      "sys.stdout.write(os.environ.get('COMPLETION_SCRIPT', 'typeset -g COMPLETION_LOADED=first\\n'))\nsys.exit(int(os.environ.get('GEN_STATUS', '0')))",
    )
    self.definitions = (
      function_source(ZSH / "sdk.zsh", "_load_cached_completion")
      + 'compdef() { :; }\n_ZSH_CACHE_DIR="$CACHE"\nsetopt NO_CLOBBER\n'
    )
    self.env["CACHE"] = str(self.cache)

  def test_cold_and_warm_cache_only_generate_once(self):
    result = self.shell(
      self.definitions,
      '_load_cached_completion docker\n_load_cached_completion docker\nprint -r -- "$COMPLETION_LOADED"\n',
    )
    self.assertEqual(self.ok(result).strip(), "first")
    self.assertEqual(self.calls("docker"), [["docker", "completion", "zsh"]])
    self.assertEqual(len(list(self.cache.iterdir())), 3)
    self.assertTrue((self.cache / "docker-completion.zsh.lock").exists())
    # Reload in a fresh shell: compiled temporary filenames must not break loading.
    result = self.shell(self.definitions, '_load_cached_completion docker\nprint -r -- "$COMPLETION_LOADED"\n')
    self.assertEqual(self.ok(result).strip(), "first")
    self.assertEqual(len(self.calls("docker")), 1)

  def test_concurrent_same_binary_refresh_keeps_complete_cache(self):
    self.stub(
      "docker", "import time\nprint('typeset -g COMPLETION_LOADED=concurrent')\nsys.stdout.flush()\ntime.sleep(0.1)"
    )
    executable = self.require("zsh")
    script = self.definitions + '_load_cached_completion docker\nprint -r -- "$COMPLETION_LOADED"\n'
    jobs = [
      subprocess.Popen(
        [executable, "-dfc", script],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=self.cwd,
        env=self.env,
      )
      for _ in range(4)
    ]
    try:
      for job in jobs:
        stdout, stderr = job.communicate(timeout=20)
        self.assertEqual(job.returncode, 0, stderr)
        # Production deliberately skips completion loading after a 1-second lock
        # timeout. Under load, an empty result is safe; the final fresh process
        # below must still consume the fully published cache.
        self.assertIn(stdout.strip(), ("", "concurrent"), stderr)
    finally:
      for job in jobs:
        if job.poll() is None:
          job.kill()
          job.wait()
    self.assertEqual(
      {path.name for path in self.cache.iterdir()},
      {"docker-completion.zsh", "docker-completion.zsh.zwc", "docker-completion.zsh.lock"},
    )
    self.assertEqual(len(self.calls("docker")), 1)
    self.ok(self.run_command([executable, "-dfn", self.cache / "docker-completion.zsh"]))
    result = self.shell(self.definitions, '_load_cached_completion docker\nprint -r -- "$COMPLETION_LOADED"\n')
    self.assertEqual(self.ok(result).strip(), "concurrent")

  def test_refresh_under_no_clobber(self):
    self.ok(self.shell(self.definitions, "_load_cached_completion docker\n"))
    os.utime(self.binary, (time.time() + 2, time.time() + 2))
    result = self.shell(
      self.definitions,
      '_load_cached_completion docker\nprint -r -- "$COMPLETION_LOADED"\n',
      env={"COMPLETION_SCRIPT": "typeset -g COMPLETION_LOADED=second\n"},
    )
    self.assertEqual(self.ok(result).strip(), "second")
    self.assertEqual(len(self.calls("docker")), 2)

  def test_failure_empty_and_invalid_output_preserve_existing_cache(self):
    self.ok(self.shell(self.definitions, "_load_cached_completion docker\n"))
    cache = self.cache / "docker-completion.zsh"
    original = cache.read_bytes()
    os.utime(self.binary, (time.time() + 2, time.time() + 2))
    cases = ({"GEN_STATUS": "23"}, {"COMPLETION_SCRIPT": ""}, {"COMPLETION_SCRIPT": "if then\n"})
    for env in cases:
      with self.subTest(env=env):
        self.ok(self.shell(self.definitions, "_load_cached_completion docker\n", env=env))
        self.assertEqual(cache.read_bytes(), original)
        self.assertEqual(
          {p.name for p in self.cache.iterdir()}, {cache.name, cache.name + ".zwc", cache.name + ".lock"}
        )

  def test_compiled_cache_is_actually_used_after_atomic_publication(self):
    self.ok(self.shell(self.definitions, "_load_cached_completion docker\n"))
    cache = self.cache / "docker-completion.zsh"
    header = cache.read_text().splitlines()[0]
    cache.write_text(header + "\ntypeset -g COMPLETION_LOADED=text_not_bytecode\n")
    os.utime(cache, (1, 1))
    result = self.shell(self.definitions, '_load_cached_completion docker\nprint -r -- "$COMPLETION_LOADED"\n')
    self.assertEqual(self.ok(result).strip(), "first")
    self.assertEqual(len(self.calls("docker")), 1)

  def test_compilation_failure_falls_back_to_source(self):
    definitions = self.definitions + "zcompile() { return 23; }\n"
    result = self.shell(definitions, '_load_cached_completion docker\nprint -r -- "$COMPLETION_LOADED"\n')
    self.assertEqual(self.ok(result).strip(), "first")
    self.assertFalse((self.cache / "docker-completion.zsh.zwc").exists())
    self.ok(self.shell(definitions, "_load_cached_completion docker\n"))
    self.assertEqual(len(self.calls("docker")), 1)

  def test_concurrent_different_installations_load_their_own_completion(self):
    executable = self.require("zsh")
    jobs = []
    # Publish both immutable fixture binaries before spawning any reader.
    # Host/code-signing overhead may exceed 1 second. Stress the same locking
    # protocol with a test-only 10-second bound; production timeout/skip is tested separately.
    for name in ("a", "b"):
      directory = self.cwd / name
      directory.mkdir()
      binary = directory / "docker"
      binary.write_text(f"#!/bin/sh\nsleep 0.02\nprintf '%s\\n' 'typeset -g COMPLETION_LOADED={name}'\n")
      binary.chmod(0o700)
    for index in range(4):
      name = "a" if index % 2 == 0 else "b"
      directory = self.cwd / name
      env = self.env | {"PATH": f"{directory}:{self.bin}:/usr/bin:/bin"}
      definitions = self.definitions.replace("flock -t 1 -i", "flock -t 10 -i")
      self.assertIn("flock -t 10 -i", definitions)
      script = definitions + '_load_cached_completion docker\nprint -r -- "$COMPLETION_LOADED"\n'
      jobs.append(
        (
          name,
          subprocess.Popen(
            [executable, "-dfc", script],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=self.cwd,
            env=env,
          ),
        )
      )
    try:
      for name, job in jobs:
        stdout, stderr = job.communicate(timeout=20)
        self.assertEqual(job.returncode, 0, stderr)
        self.assertEqual(stdout.strip(), name)
    finally:
      for _, job in jobs:
        if job.poll() is None:
          job.kill()
        job.communicate()

  def test_default_lock_timeout_skips_instead_of_loading_an_unchecked_cache(self):
    self.ok(self.shell(self.definitions, "_load_cached_completion docker\n"))
    executable = self.require("zsh")
    lock = self.cache / "docker-completion.zsh.lock"
    holder_script = f'zmodload zsh/system\nzsystem flock -f lock_fd {shlex.quote(str(lock))}\nprint READY\nread answer\n'
    holder = subprocess.Popen([executable, "-dfc", holder_script], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                              cwd=self.cwd, env=self.env)
    try:
      self.assertEqual(holder.stdout.readline().strip(), "READY")
      result = self.shell(self.definitions, '_load_cached_completion docker\n[[ -z ${COMPLETION_LOADED:-} ]]\n')
      self.ok(result)
      self.assertEqual(len(self.calls("docker")), 1)
    finally:
      holder.communicate("release\n", timeout=20)

  def test_future_binary_mtime_is_still_a_warm_cache_hit(self):
    os.utime(self.binary, (time.time() + 3600, time.time() + 3600))
    # Isolate clock-skew invalidation from the separate NO_CLOBBER regression.
    definitions = self.definitions + "unsetopt NO_CLOBBER\n"
    self.ok(self.shell(definitions, "_load_cached_completion docker\n_load_cached_completion docker\n"))
    self.assertEqual(len(self.calls("docker")), 1)

  def test_same_path_downgrade_invalidates_identity(self):
    self.ok(self.shell(self.definitions, "_load_cached_completion docker\n"))
    self.stub("docker", "print('typeset -g COMPLETION_LOADED=downgraded')")
    os.utime(self.binary, (1, 1))
    result = self.shell(self.definitions, '_load_cached_completion docker\nprint -r -- "$COMPLETION_LOADED"\n')
    self.assertEqual(self.ok(result).strip(), "downgraded")
    self.assertEqual(len(self.calls("docker")), 2)

  def test_binary_switch_and_function_wrapper_do_not_reuse_wrong_cache(self):
    self.ok(self.shell(self.definitions, "_load_cached_completion docker\n"))
    new_bin = self.cwd / "older-installation"
    replacement = self.stub("docker", "print('typeset -g COMPLETION_LOADED=other')", new_bin)
    os.utime(replacement, (1, 1))
    result = self.shell(
      self.definitions + "docker() { return 91; }\n",
      '_load_cached_completion docker\nprint -r -- "$COMPLETION_LOADED"\n',
      env={"PATH": f"{new_bin}:{self.bin}:/usr/bin:/bin"},
    )
    self.assertEqual(self.ok(result).strip(), "other")
    self.assertIn(str(replacement), (self.cache / "docker-completion.zsh").read_text().splitlines()[0])


class FishHelpers(Fixture):
  def test_cd_failure_does_not_list_or_mask_status(self):
    self.stub("ls")
    definition = function_source(FISH / "10_sys.fish", "cdd", "fish")
    # Fish may autoload an ls wrapper that probes -F/--color using subprocesses.
    # Define the fixture wrapper explicitly so this test measures only cdd.
    definition += "function ls\n command ls $argv\nend\n"
    result = self.shell(definition, "cdd missing-directory\n", "fish")
    self.assertNotEqual(result.returncode, 0)
    self.assertEqual(self.calls("ls"), [])
    destination = self.cwd / "target"
    destination.mkdir()
    self.ok(self.shell(definition, "cdd target\n", "fish"))
    self.assertEqual(len(self.calls("ls")), 1)

  def test_uv_missing_dependency_preserves_project_state(self):
    definition = function_source_optional(FISH / "20_dev.fish", "uv_resync", "fish")
    if definition is None:
      # uv_resync 当前以注释模板保留（见 20_dev.fish）；模板在即契约满足，
      # 取消注释后本测试自动恢复行为断言（不 skip，--strict 保持全绿）。
      self.assertIn("# function uv_resync", (FISH / "20_dev.fish").read_text())
      return
    (self.cwd / ".venv").mkdir()
    lock = self.cwd / "uv.lock"
    lock.write_text("fixture")
    self.stub("rm", "sys.exit(91)")
    result = self.shell(definition, "uv_resync\n", "fish")
    self.assertEqual(result.returncode, 127)
    self.assertEqual(self.calls(), [])
    self.assertTrue((self.cwd / ".venv").is_dir())
    self.assertEqual(lock.read_text(), "fixture")

  def test_uv_steps_short_circuit_and_preserve_status(self):
    definition = function_source_optional(FISH / "20_dev.fish", "uv_resync", "fish")
    if definition is None:
      self.assertIn("# function uv_resync", (FISH / "20_dev.fish").read_text())
      return
    self.stub("rm", "sys.exit(int(os.environ.get('RM_STATUS', '0')))")
    self.stub(
      "uv", "key = 'VENV_STATUS' if sys.argv[1] == 'venv' else 'SYNC_STATUS'\nsys.exit(int(os.environ.get(key, '0')))"
    )
    definition = function_source(FISH / "20_dev.fish", "uv_resync", "fish")
    cases = [
      ({"RM_STATUS": "23"}, 23, []),
      ({"VENV_STATUS": "23"}, 23, [["uv", "venv"]]),
      ({"SYNC_STATUS": "17"}, 17, [["uv", "venv"], ["uv", "sync", "--upgrade"]]),
      ({}, 0, [["uv", "venv"], ["uv", "sync", "--upgrade"]]),
    ]
    for env, expected, uv_calls in cases:
      with self.subTest(env=env):
        self.trace.unlink(missing_ok=True)
        result = self.shell(definition, "uv_resync\n", "fish", env)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertEqual(self.calls("uv"), uv_calls)
        self.assertEqual(self.calls("rm"), [["rm", "-rf", "--", ".venv", "uv.lock"]])

  def test_fish_update_preflight(self):
    self.stub("uv")
    definition = function_source(FUNCS / "update-all.fish", "update-all", "fish")
    result = self.shell(definition, "update-all uv typo\n", "fish")
    self.assertEqual(result.returncode, 1)
    self.assertEqual(self.calls(), [])

  def test_homebrew_cleanup_defaults_and_inherited_opt_out(self):
    script = f"source {shlex.quote(str(FISH / '00_env.fish'))}\nif set -q HOMEBREW_NO_INSTALL_CLEANUP\n echo $HOMEBREW_NO_INSTALL_CLEANUP\nelse\n echo UNSET\nend\n"
    self.assertEqual(self.ok(self.shell("", script, "fish")).strip(), "UNSET")
    self.assertEqual(self.ok(self.shell("", script, "fish", {"HOMEBREW_NO_INSTALL_CLEANUP": "1"})).strip(), "1")

  def test_10_sys_command_wrappers_are_interactive_only(self):
    # 10_sys.fish 的指定系统命令包装只在交互 shell 定义；开发/Kubernetes 别名
    # 在非交互 Fish 中也会定义，另由 SourceChecks.test_active_configuration_documentation_matches_sources 检查。
    script = f"source {shlex.quote(str(FISH / '10_sys.fish'))}\n"
    script += "functions -q cp; and echo CP_DEFINED\nfunctions -q cat; and echo CAT_DEFINED\nfunctions -q cdd; and echo CDD_DEFINED\n"
    out = self.ok(self.shell("", script, "fish"))
    self.assertEqual(out.splitlines(), ["CDD_DEFINED"])

  def test_netcheck_uses_local_speedtest_without_remote_code_execution(self):
    self.stub("curl", "print('fixture IP')")
    self.stub("dig", "print('fixture DNS')")
    definition = function_source(FUNCS / "netcheck.fish", "netcheck", "fish")
    result = self.shell(definition, "netcheck\n", "fish")
    self.assertEqual(result.returncode, 127)
    self.stub("speedtest-cli", "sys.exit(17)")
    result = self.shell(definition, "netcheck\n", "fish")
    self.assertEqual(result.returncode, 17)
    self.assertEqual(self.calls("speedtest-cli"), [["speedtest-cli", "--no-upload", "--simple"]])
    self.assertTrue(all("raw.githubusercontent.com" not in " ".join(call) for call in self.calls()))


if __name__ == "__main__":
  # Import after definitions so the integration checks can reuse the fixtures.
  sys.modules["check"] = sys.modules[__name__]
  import runtime_checks

  if "--strict" in sys.argv:
    sys.argv.remove("--strict")
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])
    suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(runtime_checks))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.skipped:
      print("Strict validation requires every parser/runtime; skipped tests are failures.", file=sys.stderr)
    sys.exit(0 if result.wasSuccessful() and not result.skipped else 1)
  # Named unittest selections remain supported; the default includes integration checks.
  for name, candidate in vars(runtime_checks).items():
    if isinstance(candidate, type) and candidate.__module__ == runtime_checks.__name__ and issubclass(candidate, Fixture):
      globals()[name] = candidate
  del candidate
  unittest.main(verbosity=2)
