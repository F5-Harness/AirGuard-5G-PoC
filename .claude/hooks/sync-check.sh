#!/usr/bin/env bash
# Hook SessionStart của Claude Code (cấu hình trong .claude/settings.json).
# Nhắc đồng bộ với origin/dev đầu phiên (AGENTS.md mục 1). Chỉ fetch và đọc:
# không đổi nhánh, không merge, không sửa tệp. Lỗi mạng hay thiếu git thì im lặng.

cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || exit 0
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0

GIT_TERMINAL_PROMPT=0 git fetch --quiet origin >/dev/null 2>&1
git rev-parse --verify --quiet origin/dev >/dev/null || exit 0

branch=$(git branch --show-current)
[ -n "$branch" ] || exit 0
behind=$(git rev-list --count HEAD..origin/dev 2>/dev/null || echo 0)

msg=""
case "$branch" in
  main)
    msg="Đang ở nhánh main. Việc mới: git switch dev && git pull --ff-only origin dev && git switch -c feat/<số-issue>-<tên>."
    ;;
  dev)
    [ "$behind" -gt 0 ] && msg="dev ở máy đang thiếu $behind commit của origin/dev. Chạy: git pull --ff-only origin dev."
    ;;
  *)
    [ "$behind" -gt 0 ] && msg="Nhánh $branch đang thiếu $behind commit của origin/dev. Chạy git merge origin/dev trước khi sửa tiếp."
    ;;
esac

[ -n "$msg" ] || exit 0
msg=$(printf '%s' "$msg" | sed 's/\\/\\\\/g; s/"/\\"/g')
printf '{"systemMessage": "%s", "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "%s"}}\n' "$msg" "$msg"
