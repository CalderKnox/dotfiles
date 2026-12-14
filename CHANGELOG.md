# Changelog

All notable changes to this repository are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
This repository does not publish tagged releases yet, so changes accumulate under
[Unreleased].

## [Unreleased]

### Added

- Zsh: persistent shared history with `HISTSIZE=100000`, `SAVEHIST=50000`,
  `EXTENDED_HISTORY`, and `SHARE_HISTORY` (`ab13239`).
- Zsh: case-insensitive completion matching with the selection menu disabled (`c84c5b6`).
- Zsh: history-first autosuggestions, bracket highlighting, and unique history substring
  search (`7f42a3c`).
- Zsh: interactive `rm -i`, `cp -i`, and `mv -i` aliases (`5bb903b`).
- Zsh: `clp`, `clp_cfg`, `clpconfig`, `claconfig`, and `cla_cfg` AI assistant config
  aliases, matching fish (`e1c7b11`).
- Zim: numbered module sections plus `archive`, `magic-enter`, `smite`,
  `zim-alias-finder`, and `run-help` modules (`af3756e`).
- Zim: Git-based module installation and declared `git`, command-guarded `fzf`, and
  `zim-zoxide` modules (`422d601`, `ffcb985`, `87cfe62`, `35935a9`).
- mise: Bazelisk in the latest-tracked toolchain (`c223fba`).
- `update-all`: `pnpm update -g` target (`d45bd9e`).

### Changed

- Zim prompt: selectable Asciiship, Starship, Powerlevel10k, and Pure schemes, with
  `joke/zim-starship` enabled when Starship is installed (`8b141c7`, `ae30a87`).
- Pi: quiet startup, changelog collapsing, and `clearOnShrink` (`63bb51c`).
- Pi: raise pi-goal `automaticTurns` from 100 to 1000 (`2d9c2e5`).
- Pi: refresh extension versions and changelog baselines (`7f7327f`, `2f45580`, `ac0769c`).
- Pi: bump pi-goal to 0.55.13, pi-btw to 0.67.0, and pi-plan-mode to 0.66.0; record
  `lastChangelogVersion` 1.10.0 (`3533a79`, `595dcf0`).
- Ghostty: switch the theme from Catppuccin Frappe to Gruvbox Dark (`ff32c03`).
- Neovim: switch the default colorscheme from Catppuccin to Gruvbox and lazy-load
  custom plugins by default (`0d26094`).
- Neovim: trim Mason `ensure_installed` to `luacheck`, `debugpy`,
  `typescript-language-server`, `yamlfmt`, `yamllint`, and `rust-analyzer`
  (`3e60607`, `0d26094`).
- Git: ignore only local Claude state (`settings.local.json`, `.cc-writes/`) instead of
  every `.claude/` path (`7d1f82f`, `3ba068d`).
- Git: change the global `user.name` to `calderknox` (`cd9d1ad`).

### Removed

- Zsh and fish: obsolete `format` alias (`826d53c`, `ff2204b`).
- Zsh and fish: `pip_tsinghua_mirror` alias (`d54c87f`, `ff2204b`).
- Pi: `defaultModel` and `defaultThinkingLevel` overrides (`cc5c484`).
- Neovim: replace the Biome TypeScript extra with oxfmt/oxlint (`d7bfa71`); drop
  their Mason packages (`3e60607`).

### Fixed

- `update-all`: restore the declared target order; zsh associative-array key iteration
  had produced hash order (`931be6f`).
- `update-all`: state the eight-target count in the function comment (`cb7de7d`).

### Docs

- Document the five-stage CI acceptance pipeline (`6afd382`).
- Remove the stale `ci.yaml` line reference from the optimization notes (`e5a761a`).
- Remove the deleted `pip_tsinghua_mirror` reference from the maintenance guide
  (`c2f86aa`).
- Add this changelog and index it in `README.md`.
- Correct fzf initialization, update-all inventory, `k` alias, and Neovim colorscheme
  statements across the configuration docs.
