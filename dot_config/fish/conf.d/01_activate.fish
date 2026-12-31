# =============================================================================
# 01_activate.fish — 工具链激活 (mise)
# =============================================================================
# Description : Fish 启动时的激活层（01_ 前缀保证紧随 00_env 的 PATH 收敛之后
#               加载，mise shim 因此覆盖 Homebrew/系统同名二进制）。
#               `mise activate fish` 注入 shim 与目录钩子，使 node/go/bun 等
#               由 ~/.config/mise/config.toml 管理的工具自动进入 PATH；
#               版本选择由该文件声明（部分工具 latest 浮动、Node 固定），此处仅负责激活。
#               starship/zoxide 等交互初始化仍留在 config.fish 的
#               status is-interactive 块（仅交互 shell 生效）。
# Usage       : 由 Fish 自动 source（conf.d 目录按字典序加载）；无需手动 source
# Guards      : type -q mise 守卫，未安装 mise 的机器为 no-op；
#               activate 输出幂等，重复 source 安全。
# Author      : Payne
# =============================================================================

# mise 激活（存在才启用）
if type -q mise
    if set -l mise_init (mise activate fish)
        # 避免 Homebrew 的 mise-activate.fish 随后再次覆盖 PATH。
        set -g MISE_FISH_AUTO_ACTIVATE 0
        printf '%s\n' $mise_init | source
    else
        echo "mise activation failed; output not sourced." >&2
    end
end

# 在 mise 修改 PATH 后按 Zsh 的优先级补入 SDK。
set -l prefix "$HOMEBREW_PREFIX"
test -n "$prefix"; or set prefix /opt/homebrew
fish_add_path --path ~/.cargo/bin
fish_add_path --path "$prefix/opt/rustup/bin"
if test -d "$prefix/share/android-ndk"
    set -gx ANDROID_NDK_HOME "$prefix/share/android-ndk"
end

for prefix_dir in "$FZF_PREFIX" /opt/homebrew/opt/fzf /usr/local/opt/fzf ~/.fzf /usr
    if test -n "$prefix_dir"; and test -x "$prefix_dir/bin/fzf"
        fish_add_path --path --append "$prefix_dir/bin"
        break
    end
end

set -gx GOPROXY https://goproxy.cn,direct
set -gx GOPATH $HOME/.local/share/go
set -gx GOBIN $GOPATH/bin
fish_add_path --path --append "$GOBIN"
set -l krew "$KREW_ROOT"
test -n "$krew"; or set krew ~/.krew
fish_add_path --path "$krew/bin"

# pnpm 首次安装前也要预留入口。
set -gx PNPM_HOME "$HOME/Library/pnpm"
set -l index (contains -i -- "$PNPM_HOME/bin" $PATH)
if test -n "$index"
    set -e PATH[$index]
end
set -gx PATH "$PNPM_HOME/bin" $PATH
