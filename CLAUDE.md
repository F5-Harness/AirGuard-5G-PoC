# Hướng dẫn cho Claude Code

@AGENTS.md
@SOUL.md

[CONTRIBUTING.md](CONTRIBUTING.md) (quy trình cho người) và [docs/TESTING.md](docs/TESTING.md) (kiểm thử): chỉ mở mục cần dùng, không nạp cả file.

## Skill và agent

Bộ skill, agent và cấu hình dùng chung nằm trong `.claude/` (giải thích ở [.claude/README.md](.claude/README.md)).

- Việc không nhỏ, hoặc chưa rõ nên dùng skill nào: dùng skill `skill-router` trước. Luật trong file này, AGENTS.md và SOUL.md thắng hướng dẫn trong skill.
- Nơi lưu sản phẩm của skill: design doc ở `docs/design/`; plan ở `docs/plans/` (không commit); ADR ở `docs/adr/`; worktree ở `.worktrees/` (không commit). Không dùng `docs/superpowers/`.
- `finishing-a-development-branch`: chỉ dùng lựa chọn push nhánh và mở PR vào `dev`.
- Giao việc cho subagent: `sonnet-coder` (sửa code), `sonnet-tester` (chỉ sửa test). Brief ghi rõ file được sửa, tiêu chí đạt, lệnh kiểm tra. Đọc lại diff của subagent trước khi báo xong.
