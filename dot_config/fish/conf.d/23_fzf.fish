# 与 zsh/fzf.zsh 使用相同的搜索范围和预览命令。
if command -q fd
    set -l excludes
    for pattern in .git node_modules .idea .venv .cache dist build '*.pyc' .DS_Store \
            .gitignore .gitmodules .gitkeep .gitlab .gitlab-ci.yaml '*.zip' '*.apk' '*.so' .keep
        set -a excludes "--exclude='$pattern'"
    end
    set -gx FZF_DEFAULT_COMMAND "fd --max-depth=5 --type f --hidden --follow "(string join ' ' -- $excludes)
    set -gx FZF_ALT_C_COMMAND "fd --max-depth=5 --type d --follow "(string join ' ' -- $excludes)
else
    set -gx FZF_DEFAULT_COMMAND "rg --files --hidden --follow --glob '!.git' --glob '!node_modules' --glob '!.venv'"
    set -gx FZF_ALT_C_COMMAND "rg --files --null | xargs -0 dirname | sort -u"
end
set -gx FZF_CTRL_T_COMMAND "$FZF_DEFAULT_COMMAND"
set -gx FZF_DEFAULT_OPTS "
  --height=80%
  --layout=reverse
  --border=rounded
  --cycle
  --info=inline-right
  --multi
  --ansi
  --preview-window=right:50%:wrap
  --with-shell='sh -c'
  --bind='ctrl-/:change-preview-window(down|hidden|)'
  --bind='ctrl-g:execute($EDITOR -- {} >/dev/tty 2>&1)'
  --bind='ctrl-y:execute-silent(printf \"%s\\n\" {} | pbcopy)+abort'
  --bind='ctrl-p:toggle-preview'
  --bind='ctrl-a:select-all'
  --bind='ctrl-d:deselect-all'
  --bind='ctrl-r:toggle-sort'
  --color='fg:#bbccdd,fg+:#ddeeff,bg:#334455,preview-bg:#223344,border:#778899'
"
set -gx FZF_CTRL_R_OPTS "
  --sort
  --scheme=history
  --prompt='history>'
"
set -gx FZF_CTRL_T_OPTS "
  --preview='if [ -d {} ]; then lsd --tree --depth 5 --color=always --icon=always -- {} | head -50; else bat --color=always --style=header,grid --line-range :100 -- {}; fi'
  --prompt='files>'
  --multi
"
set -gx FZF_ALT_C_OPTS "
  --preview 'lsd --tree --depth 5 --color=always --icon=always -- {} | head -50'
  --prompt='dir>'
"

function frg
    rg --with-filename --no-heading --line-number --color=always --smart-case $argv | fzf --ansi \
        --delimiter : \
        --preview 'line={2}; [ "$line" -gt 0 ] 2>/dev/null && bat --style=full --color=always --highlight-line="$line" -- {1}' \
        --bind 'enter:execute(line={2}; [ "$line" -gt 0 ] 2>/dev/null && nvim +"$line" -- {1})+abort' \
        --exit-0
end

function find_large_files
    set -l size "$argv[1]"
    test -n "$size"; or set size 100M
    if command -q fd
        fd -t f -S "+$size" -X du -h '{}' | sort -k1hr
    else
        find . -path ./.git -prune -o -type f -size "+$size" -exec du -h '{}' + 2>/dev/null | sort -k1hr
    end
end

function ftm
    set -l change attach-session
    test -n "$TMUX"; and set change switch-client
    if test -n "$argv[1]"
        tmux "$change" -t "$argv[1]" 2>/dev/null; and return 0
        tmux new-session -d -s "$argv[1]"; and tmux "$change" -t "$argv[1]"
        return
    end
    set -l sessions (tmux list-sessions -F '#{session_name}' 2>/dev/null)
    or begin
        echo 'No sessions found.'
        return 1
    end
    set -l session (printf '%s\n' $sessions | fzf +m --height 60% --exit-0)
    set -l rc $status
    contains -- $rc 1 130; and return 0
    test $rc -eq 0; or return $rc
    test -n "$session"; or return 0
    tmux "$change" -t "$session"
end

set -g __lsof_preview 'ps -fp {2} 2>/dev/null || echo "No PID"'
function flf
    lsof 2>/dev/null | fzf --preview "$__lsof_preview" --preview-window=right:50% --header 'Enter: select, Ctrl-C: exit'
end

function flnet
    lsof -i 2>/dev/null | fzf --preview "$__lsof_preview" --preview-window=right:50% --header 'Network connections (lsof -i)'
end

function fluser
    set -l user "$argv[1]"
    test -n "$user"; or set user "$USER"
    lsof -u "$user" 2>/dev/null | fzf --preview "$__lsof_preview" --preview-window=right:50% --header "Open files for user: $user"
end

# 校验全部行后再发送一次信号，拒绝 PID 0、负数和表头。
function __kill_selection --argument-names mode sig
    set -l pids
    for line in $argv[3..]
        test -n "$line"; or continue
        set -l fields (string split -n ' ' -- (string replace -ar '[[:space:]]+' ' ' -- "$line"))
        if not string match -qr '^[0-9]*[1-9][0-9]*$' -- "$fields[2]"
            echo 'Invalid PID selection; no processes killed.' >&2
            return 1
        end
        contains -- "$fields[2]" $pids; or set -a pids "$fields[2]"
    end
    if not set -q pids[1]
        test "$mode" = flkill; and echo 'No process selected.'
        return 0
    end
    test "$mode" = flkill; and echo "Killing processes "(string join ', ' $pids)" ..."
    kill -"$sig" -- $pids
    set -l rc $status
    if test "$mode" = flkill
        if test $rc -eq 0
            echo Killed.
        else
            echo "Failed to kill processes (exit=$rc)." >&2
        end
    end
    return $rc
end

function fkill
    set -l selection (ps -ef | fzf -m --header-lines=1)
    or return 0
    set -l sig "$argv[1]"
    test -n "$sig"; or set sig 9
    __kill_selection fkill (string replace -r '^-' '' -- "$sig") $selection
end

function flkill
    set -l selection (lsof 2>/dev/null | fzf --header-lines=1 --preview "$__lsof_preview" \
        --preview-window=right:50% --header 'Select processes to kill')
    or set selection
    __kill_selection flkill 9 $selection
end
