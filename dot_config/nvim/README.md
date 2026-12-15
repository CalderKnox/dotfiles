# 💤 LazyVim

[Dotfiles](../../README.md) · [Neovim](../../docs/neovim.md) · [Validation](../../docs/validation/README.md)

This static Neovim configuration is deployed by chezmoi from
`dot_config/nvim/` to `~/.config/nvim/`. This README stays in the repository;
`.chezmoiignore` excludes documentation from deployment.

[TOC]

## Installation

Preview the source-to-HOME changes before applying:

```sh
chezmoi diff
chezmoi apply
nvim
```

The first Neovim launch bootstraps lazy.nvim and downloads plugins if missing.
Current local verification uses Neovim 0.12.6 / LuaJIT; the inspected LazyVim
16.0.1 requires Neovim ≥ 0.11.2. Check upstream requirements when upgrading.

## Customization and updates

Put plugin specs in `lua/plugins/`. Configure options and mappings in
`lua/config/`; use `:LazyExtras` for extras and merge target-file changes back
into the chezmoi source.

- `:Lazy` and `:checkhealth`: runtime/plugin health.
- `:Lazy update`, `:Lazy restore`, `:Lazy sync`: plugin management.
- `lazy-lock.json` is local runtime state, not tracked by this repository;
  installations are not pinned across machines.
- Shell `update-all` does not update Neovim plugins.

## Offline verification

From the repository root:

```sh
python3 docs/validation/check.py --strict
```

The tests use disposable HOME/XDG paths and plugin-free Neovim instances. They
check local Lua syntax, actual mode changes and local overrides—not external
plugin installation, LSP connectivity or a complete LazyVim bootstrap.
See [validation/README.md](../../docs/validation/README.md).

## License

Apache-2.0 declaration retained from the starter; the repository does not contain
its full license text. See the [LazyVim starter](https://github.com/LazyVim/starter).
