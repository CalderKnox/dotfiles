# Changelog

[Repository overview](README.md) · [Upgrade and maintenance guide](docs/maintenance.md)

Changes follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
The repository has no tagged releases yet.

[TOC]

## Unreleased

**Before updating**, run `chezmoi diff`. Install pnpm separately if needed.
Zsh leaves legacy `.zhistory` files untouched. Back up both history files before
merging any older entries into `.zsh_history`.

### Added

- Validation now checks tracked private keys and common credential filenames,
  the README index, Lua layout, LazyVim extras and all required Mason tools.

- Zsh: persistent shared history with `HISTSIZE=100000`, `SAVEHIST=50000`,
  `EXTENDED_HISTORY`, and `SHARE_HISTORY` ([`ab13239`][ab13239]).
- Zsh: case-insensitive completion matching with the selection menu disabled ([`c84c5b6`][c84c5b6]).
- Zsh: history-first autosuggestions, bracket highlighting, and unique history substring
  search ([`7f42a3c`][7f42a3c]).
- Zsh: interactive `rm -i`, `cp -i`, and `mv -i` aliases ([`5bb903b`][5bb903b]).
- Zim: numbered module sections plus `archive`, `smite`, `zim-alias-finder`, and `run-help`
  modules ([`af3756e`][af3756e]).
- Zim: Git-based module installation ([`422d601`][422d601]) and additional `git`,
  command-guarded `fzf`, and `zim-zoxide` declarations alongside the existing `zimfw/git`,
  `zimfw/fzf`, and `antoineco/zim-zoxide` modules ([`ffcb985`][ffcb985], [`87cfe62`][87cfe62],
  [`35935a9`][35935a9]).
- mise: Bazelisk in the latest-tracked toolchain ([`c223fba`][c223fba]).
- `update-all`: `pnpm update -g` target ([`d45bd9e`][d45bd9e]).

### Changed

- Runtime test classes are discovered automatically. Python versions below 3.11
  now fail with an explicit version diagnostic.
- Git and chezmoi both ignore the macOS `xcrun_db` cache.

- The [quick start](README.md) and [installation guide](docs/getting-started.md)
  now show how to preview changes with `chezmoi diff` before the first apply
  ([`dcecebe`][dcecebe]).
- Zsh sets history limits and completion styles before Zim, so modules can
  override them. Automatic history migration ends ([`e284552`][e284552]).
- Zsh selects Git for Zim modules at startup ([`70c1e2f`][70c1e2f]) and relies on
  the inherited `PATH` to find `brew` before loading Zim ([`2da80a0`][2da80a0]).
- Zim prompt: selectable Asciiship, Starship, Powerlevel10k, and Pure schemes, with
  `joke/zim-starship` enabled when Starship is installed ([`8b141c7`][8b141c7], [`ae30a87`][ae30a87]).
- Pi: quiet startup, changelog collapsing, and `clearOnShrink` ([`63bb51c`][63bb51c]).
- Pi: raise pi-goal `automaticTurns` from 100 to 1000 ([`2d9c2e5`][2d9c2e5]).
- Pi: refresh extension versions and changelog baselines ([`7f7327f`][7f7327f], [`2f45580`][2f45580], [`ac0769c`][ac0769c]).
- Pi: bump pi-goal to 0.55.13, pi-btw to 0.67.0, and pi-plan-mode to 0.66.0; record
  `lastChangelogVersion` 1.10.0 ([`3533a79`][3533a79], [`595dcf0`][595dcf0]).
- Ghostty: switch the theme from Catppuccin Frappe to Gruvbox Dark ([`ff32c03`][ff32c03]).
- Neovim: switch the default colorscheme from Catppuccin to Gruvbox and lazy-load
  custom plugins by default ([`0d26094`][0d26094]).
- Neovim: trim Mason `ensure_installed` to `luacheck`, `debugpy`,
  `typescript-language-server`, `yamlfmt`, `yamllint`, and `rust-analyzer`
  ([`3e60607`][3e60607], [`0d26094`][0d26094]).
- Git: ignore only local Claude state (`settings.local.json`, `.cc-writes/`) instead of
  every `.claude/` path ([`7d1f82f`][7d1f82f], [`3ba068d`][3ba068d]).
- Git: change the global `user.name` to `calderknox` ([`cd9d1ad`][cd9d1ad]).

### Removed

- Removed the root agent instructions after a [nine-run comparison](docs/validation/context-audit.json)
  tied on a Fish and Zsh backup task. Replaced duplicate configuration inventories
  with source checks and links to the deployment manifest.

- mise no longer manages pnpm. The optional `update-all pnpm` target remains ([`80487d7`][80487d7]).
- Fish and Zsh no longer define the Biome `format` alias.
- Zsh: `pip_tsinghua_mirror` alias; Fish keeps it ([`d54c87f`][d54c87f], [`a48592c`][a48592c]).
- Pi: `defaultModel` and `defaultThinkingLevel` overrides ([`cc5c484`][cc5c484]).
- Neovim: drop the Biome TypeScript extra ([`d7bfa71`][d7bfa71]) and trim the Mason
  package list, including the short-lived oxfmt/oxlint packages
  ([`3e60607`][3e60607], [`0d26094`][0d26094]).

### Fixed

- `update-all`: restore the declared target order; zsh associative-array key iteration
  had produced hash order ([`931be6f`][931be6f]).
- Validation: assert that both shells define `k=kubectl` unconditionally instead of
  the stale `k=kubecolor` claim the check forced into the setup guide ([`6b65246`][6b65246]).

### Documentation

- Add `[TOC]` markers to the Markdown guides for readers that generate a table
  of contents. The [README](README.md) links directly to [Unreleased](#unreleased)
  ([`c0c2377`][c0c2377], [`ef6afcf`][ef6afcf], [`9170da4`][9170da4], [`51ccb24`][51ccb24]).
- Link the repository guidelines to the [file mapping](docs/layout.md)
  and [validation guide](docs/validation/README.md), and use the canonical
  [agents.md](https://agents.md) destination ([`0872029`][0872029]).
- Document the five-stage CI acceptance pipeline ([`6afd382`][6afd382]).
- Remove the stale `ci.yaml` line reference from the optimization notes ([`e5a761a`][e5a761a]).
- Remove the deleted `pip_tsinghua_mirror` reference from the maintenance guide
  ([`c2f86aa`][c2f86aa]).
- Link the [setup guide](docs/getting-started.md), [validation checks](docs/validation/README.md),
  and changelog from the README. Add navigation between related guides
  ([`2b3bec6`][2b3bec6], [`c667021`][c667021]).
- Correct fzf initialization, update-all inventory, `k` alias, and Neovim colorscheme
  statements across the configuration docs ([`2413ff1`][2413ff1], [`082e64a`][082e64a],
  [`b32e445`][b32e445], [`5942fdc`][5942fdc], [`d51d495`][d51d495], [`2810042`][2810042]).
- Correct the `k` alias description (defined unconditionally as `kubectl` on both
  shells), the Ghostty initial directory, and the `dot_zimrc` section layout
  ([`a9a0c3c`][a9a0c3c], [`7efc552`][7efc552], [`87be55e`][87be55e]).
- Describe Pi `settings.json` by its actual keys, drop fzf and brew from the
  `dot_zshrc` eval list, quote the full SSH proxy probe, and match the Python
  ignore rules to `dot_gitignore_global` ([`5c1d9fa`][5c1d9fa], [`4b99c17`][4b99c17],
  [`2a92e0f`][2a92e0f], [`7b40955`][7b40955]).
- Mark resolved items and date stale counts in the optimization notes
  ([`8ad7c42`][8ad7c42]); attribute the fish `k` alias change to its commit
  ([`3837b40`][3837b40]).

[ab13239]: https://github.com/CalderKnox/dotfiles/commit/ab13239f29c3d3cf908ba4ae58896d0207052216
[c84c5b6]: https://github.com/CalderKnox/dotfiles/commit/c84c5b65bde8b049f3d641ba87977a4e60958bf3
[7f42a3c]: https://github.com/CalderKnox/dotfiles/commit/7f42a3c7a4aceb48ec9808029f47e3e3dd81dce5
[5bb903b]: https://github.com/CalderKnox/dotfiles/commit/5bb903b10b215767f814ae1fc65bb18932001d33
[af3756e]: https://github.com/CalderKnox/dotfiles/commit/af3756ec3de818c2d69fa804d7e7b23f3658dad5
[422d601]: https://github.com/CalderKnox/dotfiles/commit/422d601a0cccd528d030e2326351ebbbcf34e70d
[ffcb985]: https://github.com/CalderKnox/dotfiles/commit/ffcb985fd248c197d59f7c7f3b425037ab695a48
[87cfe62]: https://github.com/CalderKnox/dotfiles/commit/87cfe62666c61439503aa931944ce9c8e3ef2d0f
[35935a9]: https://github.com/CalderKnox/dotfiles/commit/35935a909c232f7d9a60abdb4e2da79a8d106f04
[c223fba]: https://github.com/CalderKnox/dotfiles/commit/c223fba088b45aa4bc3a42254a21e60cd533792b
[d45bd9e]: https://github.com/CalderKnox/dotfiles/commit/d45bd9e07378f60a38e6e12e6d61121e4561db1f
[8b141c7]: https://github.com/CalderKnox/dotfiles/commit/8b141c758c1adbedbf787c28b1242683c69b6636
[ae30a87]: https://github.com/CalderKnox/dotfiles/commit/ae30a87ddb6c690564779df9f756c3879565bd14
[63bb51c]: https://github.com/CalderKnox/dotfiles/commit/63bb51c763d665c9564ecd7d8375e3abe082e090
[2d9c2e5]: https://github.com/CalderKnox/dotfiles/commit/2d9c2e5d2448817e5e3e574cbc78c8eafcb1bf03
[7f7327f]: https://github.com/CalderKnox/dotfiles/commit/7f7327f1ddcfe604f91ea8b27e79b1e7580c5fa5
[2f45580]: https://github.com/CalderKnox/dotfiles/commit/2f4558043a0c3b0881e92b6524dcb67f09ec827b
[ac0769c]: https://github.com/CalderKnox/dotfiles/commit/ac0769cfea6452a76045e6a4c1772109305493b0
[3533a79]: https://github.com/CalderKnox/dotfiles/commit/3533a7981265826d390960b7be67aa2c7c3d0f5c
[595dcf0]: https://github.com/CalderKnox/dotfiles/commit/595dcf01aa138a64cc48faf6930ad293557dcf31
[ff32c03]: https://github.com/CalderKnox/dotfiles/commit/ff32c0329b7ec2a91b6a11d021365bc753971bba
[0d26094]: https://github.com/CalderKnox/dotfiles/commit/0d26094ff885024123a73b267182fd5d76b6e4cb
[3e60607]: https://github.com/CalderKnox/dotfiles/commit/3e60607497270c61f1c6090406150631bae4b7d0
[7d1f82f]: https://github.com/CalderKnox/dotfiles/commit/7d1f82fb8e0e89d4d673aa99e9d5b1d43a49c0f5
[3ba068d]: https://github.com/CalderKnox/dotfiles/commit/3ba068d72c55ed78ac460e0887a47571cc0344cd
[cd9d1ad]: https://github.com/CalderKnox/dotfiles/commit/cd9d1addb4274cb2ea5b5b309fb739fa3c8d6f3b
[d54c87f]: https://github.com/CalderKnox/dotfiles/commit/d54c87f6f648d6eaf68f83e7f7813d2fad9f0ac3
[cc5c484]: https://github.com/CalderKnox/dotfiles/commit/cc5c484ecd9b59723d9e85313ef2ee3b2f88d8f2
[d7bfa71]: https://github.com/CalderKnox/dotfiles/commit/d7bfa7192eb72890af713e4e6e432ea5890ebdc4
[931be6f]: https://github.com/CalderKnox/dotfiles/commit/931be6f3982ae5760f676330cf8e119fdcf4a55b
[6afd382]: https://github.com/CalderKnox/dotfiles/commit/6afd382f9a8881cab149ded7c65cccd1a8211540
[e5a761a]: https://github.com/CalderKnox/dotfiles/commit/e5a761afcd6f1106f0db24dab9679795b42052a1
[c2f86aa]: https://github.com/CalderKnox/dotfiles/commit/c2f86aac93278473a2edf51cb64b190f307e3c9a
[e284552]: https://github.com/CalderKnox/dotfiles/commit/e28455261058f86793040d28627dd8670d57309d
[2da80a0]: https://github.com/CalderKnox/dotfiles/commit/2da80a0fca8a069e4e39c4dedb27269d55e8faa9
[70c1e2f]: https://github.com/CalderKnox/dotfiles/commit/70c1e2f8a6b46851fc06bfc252a540c4d111d600
[a48592c]: https://github.com/CalderKnox/dotfiles/commit/a48592c06347a937df6ad392ea87a69ba3da4f75
[80487d7]: https://github.com/CalderKnox/dotfiles/commit/80487d77e65949061be918cae1d86ba8a7a38095
[dcecebe]: https://github.com/CalderKnox/dotfiles/commit/dcecebeced3d5f027fefd64ba2254c079ba262df
[c0c2377]: https://github.com/CalderKnox/dotfiles/commit/c0c2377e8bedeacffb053264fa54abb530d0f7f2
[ef6afcf]: https://github.com/CalderKnox/dotfiles/commit/ef6afcf98f6de45e0e8ab9005cfab34025b64278
[9170da4]: https://github.com/CalderKnox/dotfiles/commit/9170da40783a800effdd4599d42dcd29eb254ef5
[51ccb24]: https://github.com/CalderKnox/dotfiles/commit/51ccb24db07ec460d9ac52a90d3e23bccefaab22
[0872029]: https://github.com/CalderKnox/dotfiles/commit/0872029832abb7330b33057c6fec7d8ccc85be76
[2b3bec6]: https://github.com/CalderKnox/dotfiles/commit/2b3bec6059a0c46a1e49e558b756287146715a85
[c667021]: https://github.com/CalderKnox/dotfiles/commit/c667021ebe1c14560cad38b38c128555b4d08538
[2413ff1]: https://github.com/CalderKnox/dotfiles/commit/2413ff1fa7dac8b3cde29f9b07941e9b8308029a
[082e64a]: https://github.com/CalderKnox/dotfiles/commit/082e64a4b27d5c154f67536f9acca4c742b84728
[b32e445]: https://github.com/CalderKnox/dotfiles/commit/b32e445a3931e61b0d533922ab4b5379a8912072
[5942fdc]: https://github.com/CalderKnox/dotfiles/commit/5942fdc0c217da4a9dcc99e3cdc2ef1cfc8b94b8
[d51d495]: https://github.com/CalderKnox/dotfiles/commit/d51d4953cfea561b4913d49a722fb7020216a2bc
[a9a0c3c]: https://github.com/CalderKnox/dotfiles/commit/a9a0c3cc8a82a4585447b935ea60e68252b7ec04
[7efc552]: https://github.com/CalderKnox/dotfiles/commit/7efc552bb03623576808ad10428cfed49a0db517
[87be55e]: https://github.com/CalderKnox/dotfiles/commit/87be55ebb2182a5b31292ec7ee7d90e42c7f65b3
[5c1d9fa]: https://github.com/CalderKnox/dotfiles/commit/5c1d9faa7491806f1ff020f32642eba5cd3edd3b
[4b99c17]: https://github.com/CalderKnox/dotfiles/commit/4b99c17afdf8fa80f30e3e19bcf56cfbde713cf9
[2a92e0f]: https://github.com/CalderKnox/dotfiles/commit/2a92e0f89da86a4d8d5a3370a2c1113842a52d7e
[7b40955]: https://github.com/CalderKnox/dotfiles/commit/7b4095586c89b615fd183f04a622d95ebaab97a9
[8ad7c42]: https://github.com/CalderKnox/dotfiles/commit/8ad7c42f57183fa88e6e2d9e01d6a023d4bd0a3d
[2810042]: https://github.com/CalderKnox/dotfiles/commit/2810042598e28ac4785b8c3bd98fdcc6b0450f00
[3837b40]: https://github.com/CalderKnox/dotfiles/commit/3837b4092996d981da0c4e5f400a96bd50e664c1
[6b65246]: https://github.com/CalderKnox/dotfiles/commit/6b652462d4d2bf5cfa846609c42040c9d8a88667
