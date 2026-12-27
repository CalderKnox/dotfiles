# Changelog

[Repository overview](README.md) · [Installation](docs/getting-started.md) · [Maintenance](docs/maintenance.md)

## Unreleased

**Review global Git changes before applying this update.** They affect every repository that uses these settings, not just this checkout. Version directories may expose previously hidden files in `git status`.

1. **Before applying:** run `chezmoi diff`. If local edits would be overwritten, [resolve the differences](docs/maintenance.md) first. Use the checklist below for machine-specific changes.
2. **After applying:** run `git status --short --untracked-files=all` in affected projects. Review new paths before staging.

| If you use… | What to check before upgrading |
| --- | --- |
| Git or GitHub | Review `user.name`, `user.email` and the GitHub HTTPS proxy in [dot_gitconfig](dot_gitconfig). The proxy expects a listener on `127.0.0.1:7890`. |
| Shared environment templates or versioned directories | Review newly visible files under `2026.01/` before staging. For hidden templates or numbered files, [check the matching rule](docs/dev-tools.md#新文件未出现在-git-status-中). |
| Legacy Zsh history | Back up `.zhistory` and `.zsh_history` before merging entries. Zsh writes to `${ZDOTDIR:-$HOME}/.zsh_history` and leaves the old file untouched. |
| An older Fish setup | Check for obsolete `conf.d` files before opening a new session. Follow the [migration checklist](docs/maintenance.md#验收清单) to avoid loading both sets of aliases. |
| pnpm | Install it separately. `update-all pnpm` updates global packages in Zsh; it does not install pnpm. |

[Added](#added) · [Changed](#changed) · [Removed](#removed) · [Fixed](#fixed) · [Documentation](#documentation)

### Added

- **Zsh:** shared, timestamped history across sessions, history-first suggestions, unique substring matches and bracket highlighting. [Startup defaults](dot_config/zsh/dot_zshrc) set `HISTSIZE=100000` and `SAVEHIST=50000` before Zim loads.
- **Shell shortcuts:** `rm`, `cp` and `mv` prompt before destructive operations in interactive Zsh. Zsh and Fish both provide `mkcd`, `mkcode` and `mktd` for creating and opening directories.
- **Zim:** Git-based module installation, archive helpers, history cleanup, alias discovery and `run-help`. The [module list](dot_config/zsh/dot_zimrc) includes alternative prompt configurations; only the Starship scheme is enabled, when installed.
- **Toolchain:** [mise](dot_config/mise/config.toml) now tracks Bazelisk. Zsh can update global pnpm packages as a separate target.

### Changed

- **Shell startup:** Zsh sets case-insensitive completion and disables the selection menu before Zim, so modules can override both. Make `brew` available on the inherited `PATH` if you rely on the Homebrew module.
- **Editor and terminal:** Ghostty now uses Gruvbox Dark and Neovim uses Gruvbox. Custom Neovim plugins load lazily by default. The LazyVim news marker advanced to `12201`; this records reading progress, not a plugin upgrade. The [Mason list](dot_config/nvim/lua/plugins/mason.lua) now contains six tools.
- **Git:** the global author name changed to `calderknox`. The [global ignore rules](dot_gitignore_global) now cover `.env`, `.env.*`, `.cursor/` and `.codegraph/`. Version directories such as `2026.01/` are visible again; `01.csv` and `.env` inside them remain ignored. Under `.claude/`, Git ignores `settings.local.json`, `settings_*.json` and `.cc-writes/` while keeping `settings.json` visible. Git and chezmoi both exclude `xcrun_db`.
- **Pi:** quiet startup, collapsed changelogs and `clearOnShrink` are enabled. The [Goal limit](dot_pi/agent/pi-goal.json) increased from 100 to 1,000 automatic turns. [Extension changelog baselines](dot_pi/agent/settings.json) were refreshed; they are not package pins.
- **Validation:** Python 3.11+ is required. The suite discovers runtime test classes, checks tracked key material and credential filenames, and validates Fish sources, Neovim layout, LazyVim extras and required Mason tools directly.

### Removed

- mise no longer manages pnpm. Both shells dropped the Biome `format` alias; Neovim dropped the Biome TypeScript extra and the temporary oxfmt/oxlint entries. `pip_tsinghua_mirror` is now Fish-only.
- Pi no longer overrides `defaultModel` or `defaultThinkingLevel`.
- The root agent instructions were retired after a [nine-run comparison](docs/validation/context-audit.json) found no difference on the tested backup task.

### Fixed

- **Zim:** Git, forgit, zoxide and fzf each have one declaration. The zoxide and fzf modules follow completion initialization. The Zim fzf module requires `fzf` plus `bfs`, `fd`, `rg` or `ugrep`; the [local fzf setup](dot_config/zsh/fzf.zsh) remains separate.
- **Updates:** Zsh `update-all` follows the declared target order instead of associative-array iteration order.
- **Validation:** both shells are checked for the unconditional `k=kubectl` alias. Missing runtimes and skipped tests can no longer be mistaken for a passing strict run.

### Documentation

- The [task index](README.md#-文档索引) separates installation, upgrades and configuration changes. The guides distinguish deployed files from local state, including the [Neovim lockfile](docs/neovim.md#插件与更新边界) and [Pi credentials](docs/dev-tools.md#安全边界).
- The [validation guide](docs/validation/README.md) explains the five CI stages and local checks. The [cache experiment](docs/optimization.md) reports generator calls rather than claiming a whole-shell speedup.

This repository has no tagged releases yet. Entries summarize user-visible changes in the style of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); use Git history for individual commits.
