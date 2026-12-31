# 只修改当前进程的 PATH，保留已存在目录的优先级。
if set -q __fish_env_loaded
    return
end
set -g __fish_env_loaded
set -l unique
for dir in $PATH
    contains -- "$dir" $unique; or set -a unique "$dir"
end
set -gx PATH $unique
for dir in ~/.local/bin /usr/local/bin /opt/homebrew/sbin /opt/homebrew/bin ~/bin
    fish_add_path --path "$dir"
end

# Empty values are not usable settings; preserve nonempty inherited values.
if not set -q LANG; or test -z "$LANG"
    set -gx LANG zh_CN.UTF-8
end

if not set -q EDITOR; or test -z "$EDITOR"
    set -gx EDITOR nvim
end
if not set -q VISUAL; or test -z "$VISUAL"
    set -gx VISUAL nvim
end

set -gx HOMEBREW_NO_AUTO_UPDATE 1      # 禁用自动更新提示（由 update-all 显式触发）
# HOMEBREW_NO_INSTALL_CLEANUP 是 presence-style 开关，连 0 也会禁用清理。
# 不设置它：保持 brew 默认，同时尊重调用者显式继承的 opt-out。
set -gx HOMEBREW_NO_ENV_HINTS 1         # 静默 hints
