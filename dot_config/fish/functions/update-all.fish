function update-all --description '按 Zsh 顺序更新，兼容旧目标 rust'
    set -l tasks brew zimfw tldr mise rustup uv pnpm pi
    set -l targets $argv
    if not set -q argv[1]
        set targets $tasks
    end
    for name in $targets
        if not contains -- "$name" $tasks rust
            echo "Unknown target: $name" >&2
            echo "Available: "(string join ", " $tasks) >&2
            return 1
        end
    end

    set -l failed 0
    set -l attempted_names
    set -l skipped_names
    set -l failed_names
    set -l start_time (date +%s)
    set -l zim_dir "$ZDOTDIR"
    test -n "$zim_dir"; or set zim_dir "$HOME"
    set -l zim_home "$zim_dir/.zim"
    set -l tmp "$TMPDIR"
    test -n "$tmp"; or set tmp /tmp

    for name in $targets
        test "$name" = rust; and set name rustup
        echo "$(set_color blue)═══ Updating $name ═══$(set_color normal)"
        if test "$name" = zimfw
            command -sq zsh; and test -s "$zim_home/zimfw.zsh"
        else
            type -q "$name"
        end
        if test $status -ne 0
            set -a skipped_names $name
            echo "⚠️  $name not found, skipped"
            continue
        end

        set -a attempted_names $name
        set -l errfile (command mktemp "$tmp/update-all.$name.XXXXXX")
        if test $status -ne 0; or test -z "$errfile"
            set -a failed_names $name
            echo "Cannot allocate stderr file for $name; update skipped." >&2
            continue
        end
        switch $name
            case brew
                brew update -f; and brew upgrade -f --greedy-latest -y
                and begin
                    if brew commands 2>/dev/null | grep -qx cu
                        brew cu -y -a
                    else
                        echo "⚠️  brew cu 不可用（缺 buo/homebrew-cask-upgrade tap），跳过 cask 升级" >&2
                    end
                end
                and brew cleanup --prune=all
            case zimfw
                command zsh -f -c 'ZIM_HOME=$1; ZDOTDIR=$2; source "$ZIM_HOME/zimfw.zsh" update' -- "$zim_home" "$zim_dir"
            case tldr
                tldr --update
            case mise
                mise upgrade
            case rustup
                rustup update
            case uv
                uv tool upgrade --all
            case pnpm
                pnpm update -g
            case pi
                pi update --all
        end 2>"$errfile"
        set -l rc $status
        if test $rc -eq 0
            test -s "$errfile"; and command cat "$errfile" >&2
            echo "$(set_color green)✓ $name done$(set_color normal)"
        else
            set -a failed_names $name
            echo "$(set_color red)✗ $name failed (exit=$rc)$(set_color normal)"
            if test -s "$errfile"
                echo "── $name 错误摘要（stderr 末 5 行）──"
                command tail -n 5 "$errfile" | command sed 's/^/  /'
            end
        end
        command rm -f -- "$errfile"
    end
    set failed (count $failed_names)
    set -l duration (math (date +%s) - $start_time)
    set -l mins (math -s0 "$duration / 60")
    set -l secs (math -s0 "$duration % 60")

    # 记账摘要（与 zsh 侧对齐）：attempted/skipped/failed + 名称列表
    echo "$(set_color --bold)   attempted: "(count $attempted_names)" · skipped: "(count $skipped_names)" · failed: $failed$(set_color normal)"
    if set -q skipped_names[1]
        echo "$(set_color yellow)   skipped: "(string join ", " $skipped_names)"$(set_color normal)"
    end

    # 与 zsh 侧对齐：全部请求目标都不存在时不得报“更新完成”，应显式提示无可运行目标。
    if test (count $attempted_names) -eq 0
        echo "$(set_color --bold yellow)⚠️  no runnable targets in "$mins"m"$secs"s$(set_color normal)"
        return 0
    end

    if test $failed -eq 0
        # 耗时拼接需引号分断：fish 双引号内 {$mins} 的花括号按字面输出，${mins} 为语法错误
        echo "$(set_color --bold green)✨ All updates completed in "$mins"m"$secs"s$(set_color normal)"
    else
        echo "$(set_color --bold red)   failed: "(string join ", " $failed_names)"$(set_color normal)"
        echo "$(set_color --bold red)⚠️  $failed update(s) failed, completed in "$mins"m"$secs"s$(set_color normal)"
        return 1
    end
end
