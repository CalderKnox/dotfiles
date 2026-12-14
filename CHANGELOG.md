# Changelog

[Repository overview](README.md) · [Upgrade and maintenance guide](docs/maintenance.md)

Changes follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
The repository has no tagged releases yet.

## Unreleased

**Before updating**, check shell scripts and local shortcuts for the removed
`format` and `pip_tsinghua_mirror` aliases. Run `chezmoi diff` to review changes
to your home directory.

### Added

- Zsh: persistent shared history with `HISTSIZE=100000`, `SAVEHIST=50000`,
  `EXTENDED_HISTORY`, and `SHARE_HISTORY` ([`ab13239`][ab13239]).
- Zsh: case-insensitive completion matching with the selection menu disabled ([`c84c5b6`][c84c5b6]).
- Zsh: history-first autosuggestions, bracket highlighting, and unique history substring
  search ([`7f42a3c`][7f42a3c]).
- Zsh: interactive `rm -i`, `cp -i`, and `mv -i` aliases ([`5bb903b`][5bb903b]).
- Zsh: `clp`, `clp_cfg`, `clpconfig`, `claconfig`, and `cla_cfg` AI assistant config
  aliases, matching fish ([`e1c7b11`][e1c7b11]).
- Zim: numbered module sections plus `archive`, `magic-enter`, `smite`,
  `zim-alias-finder`, and `run-help` modules ([`af3756e`][af3756e]).
- Zim: Git-based module installation and declared `git`, command-guarded `fzf`, and
  `zim-zoxide` modules ([`422d601`][422d601], [`ffcb985`][ffcb985], [`87cfe62`][87cfe62], [`35935a9`][35935a9]).
- mise: Bazelisk in the latest-tracked toolchain ([`c223fba`][c223fba]).
- `update-all`: `pnpm update -g` target ([`d45bd9e`][d45bd9e]).

### Changed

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

- Zsh and fish: obsolete `format` alias ([`826d53c`][826d53c], [`ff2204b`][ff2204b]).
- Zsh and fish: `pip_tsinghua_mirror` alias ([`d54c87f`][d54c87f], [`ff2204b`][ff2204b]).
- Pi: `defaultModel` and `defaultThinkingLevel` overrides ([`cc5c484`][cc5c484]).
- Neovim: replace the Biome TypeScript extra with oxfmt/oxlint ([`d7bfa71`][d7bfa71]); drop
  their Mason packages ([`3e60607`][3e60607]).

### Fixed

- `update-all`: restore the declared target order; zsh associative-array key iteration
  had produced hash order ([`931be6f`][931be6f]).
- `update-all`: state the eight-target count in the function comment ([`cb7de7d`][cb7de7d]).

### Documentation

- Document the five-stage CI acceptance pipeline ([`6afd382`][6afd382]).
- Remove the stale `ci.yaml` line reference from the optimization notes ([`e5a761a`][e5a761a]).
- Remove the deleted `pip_tsinghua_mirror` reference from the maintenance guide
  ([`c2f86aa`][c2f86aa]).
- Link the [setup guide](docs/getting-started.md), [validation checks](docs/validation/README.md),
  and changelog from the README. Add navigation between related guides.
- Correct fzf initialization, update-all inventory, `k` alias, and Neovim colorscheme
  statements across the configuration docs.

[ab13239]: https://github.com/CalderKnox/dotfiles/commit/ab13239f29c3d3cf908ba4ae58896d0207052216
[c84c5b6]: https://github.com/CalderKnox/dotfiles/commit/c84c5b65bde8b049f3d641ba87977a4e60958bf3
[7f42a3c]: https://github.com/CalderKnox/dotfiles/commit/7f42a3c7a4aceb48ec9808029f47e3e3dd81dce5
[5bb903b]: https://github.com/CalderKnox/dotfiles/commit/5bb903b10b215767f814ae1fc65bb18932001d33
[e1c7b11]: https://github.com/CalderKnox/dotfiles/commit/e1c7b11b4c3edee268462e1c1242f0acf8d3aad0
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
[826d53c]: https://github.com/CalderKnox/dotfiles/commit/826d53c837f304e5ea45ebc84de4053293f109ff
[ff2204b]: https://github.com/CalderKnox/dotfiles/commit/ff2204bd5adf224d8a79d9f1037b0d8d3261050c
[d54c87f]: https://github.com/CalderKnox/dotfiles/commit/d54c87f6f648d6eaf68f83e7f7813d2fad9f0ac3
[cc5c484]: https://github.com/CalderKnox/dotfiles/commit/cc5c484ecd9b59723d9e85313ef2ee3b2f88d8f2
[d7bfa71]: https://github.com/CalderKnox/dotfiles/commit/d7bfa7192eb72890af713e4e6e432ea5890ebdc4
[931be6f]: https://github.com/CalderKnox/dotfiles/commit/931be6f3982ae5760f676330cf8e119fdcf4a55b
[cb7de7d]: https://github.com/CalderKnox/dotfiles/commit/cb7de7d5c56f50860c459f246f7e5ebd4a3d282b
[6afd382]: https://github.com/CalderKnox/dotfiles/commit/6afd382f9a8881cab149ded7c65cccd1a8211540
[e5a761a]: https://github.com/CalderKnox/dotfiles/commit/e5a761afcd6f1106f0db24dab9679795b42052a1
[c2f86aa]: https://github.com/CalderKnox/dotfiles/commit/c2f86aac93278473a2edf51cb64b190f307e3c9a
