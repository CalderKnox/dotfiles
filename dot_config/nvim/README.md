# 💤 LazyVim

[Dotfiles](../../README.md) · [Neovim guide](../../docs/neovim.md) · [Validation](../../docs/validation/README.md)

**Apply this directory to install the configuration; launch Neovim to install the plugins.** The first launch needs Git and access to GitHub if lazy.nvim is missing. To check a change without downloading anything, use [offline verification](#offline-verification) instead.

[Install](#installation) · [Customize or update](#customization-and-updates) · [Verify offline](#offline-verification)

## Installation

With this repository configured as your chezmoi source, preview only the files under `~/.config/nvim/`. The [deployment rules](../../.chezmoiignore) exclude this README.

```sh
chezmoi diff --recursive ~/.config/nvim
```

Keep any local changes you need before applying the reviewed configuration:

```sh
chezmoi apply ~/.config/nvim
nvim
```

Open `:Lazy` to inspect plugin installation, then run `:checkhealth`. If you see `Failed to clone lazy.nvim`, check [GitHub HTTPS access](../../docs/dev-tools.md) first. [init.lua](init.lua) calls [config.lazy](lua/config/lazy.lua), which clones the stable branch over HTTPS before loading any plugins.

The last documented local check used Neovim 0.12.6 with LuaJIT. The inspected LazyVim 16.0.1 required Neovim 0.11.2 or newer. These are not version pins; check [upstream requirements](https://www.lazyvim.org/) before upgrading.

## Customization and updates

- Edit [lua/config/](lua/config/) for options, mappings and autocommands. Add plugin overrides in [lua/plugins/](lua/plugins/).
- After using `:LazyExtras`, review the target changes and merge the extras you want to keep into [lazyvim.json](lazyvim.json) before the next apply.
- Back up the local `lazy-lock.json` before updating plugins. This repository does not track it. See the [Neovim guide](../../docs/neovim.md#插件与更新边界) for update and restore procedures.

## Offline verification

From the repository root, run the full offline suite:

```sh
python3 docs/validation/check.py --strict
```

The Neovim checks use temporary HOME/XDG directories and load selected Lua files without plugins. They verify local behavior, not the bootstrap, Mason downloads or live language servers.

## License

The Apache-2.0 declaration comes from the [LazyVim starter](https://github.com/LazyVim/starter). This repository does not include the full license text.
