# Cấu hình Claude Code của nhóm

Thư mục này được commit để cả nhóm dùng chung một bộ skill, agent và luật khi làm việc với Claude Code. Luật làm việc nằm ở `CLAUDE.md`, `AGENTS.md`, `SOUL.md` (gốc repo); file này chỉ nói thư mục `.claude/` có gì.

## Có gì

| Đường dẫn | Dùng để |
|---|---|
| `settings.json` | Luật chung: tắt dòng ghi công AI trong commit/PR; cho chạy không cần hỏi các lệnh chỉ đọc hoặc kiểm tra (`make test`, `uv run pytest`, `git status`, `gh pr view`…); cấm đọc `.env`, `.streamlit/secrets.toml` cấm `git push --force`, cấm approve và merge PR bằng `gh` (SOUL.md mục 4); hook đầu phiên |
| `hooks/sync-check.sh` | Đầu mỗi phiên: `git fetch`, so nhánh đang đứng với `origin/dev`, nhắc nếu đang ở `main` hoặc thiếu commit. Chỉ đọc, không đổi gì |
| `agents/sonnet-coder.md` | Agent viết code theo brief (Python, uv, NumPy). Không commit, không push |
| `agents/sonnet-tester.md` | Agent viết và chạy test pytest. Không sửa code sản phẩm |
| `skills/` | 22 skill, bảng bên dưới. Bắt đầu bằng `skill-router` nếu chưa biết dùng skill nào |
| `licenses/` | Giấy phép MIT của các nguồn skill (bắt buộc giữ khi phân phối lại) |

Không commit (đã có trong `.gitignore`): `settings.local.json` (cấu hình riêng từng máy), `CLAUDE.local.md` (ghi chú riêng).

## Bắt đầu

1. Cài Claude Code, mở thư mục repo, chạy `claude`. Lần đầu Claude Code hỏi có tin thư mục này không: đồng ý thì hook và quyền trong `settings.json` mới có hiệu lực.
2. Cần `bash` (Git Bash trên Windows) để hook chạy. Thiếu thì hook im lặng bỏ qua.
3. Không biết bắt đầu từ đâu: gõ "dùng skill-router" hoặc tả việc cần làm; Claude tự chọn skill theo mô tả.

## Skill

| Skill | Nguồn | Giấy phép |
|---|---|---|
| `skill-router` | Nhóm tự viết | |
| `brainstorming`, `writing-plans`, `executing-plans`, `subagent-driven-development`, `test-driven-development`, `systematic-debugging`, `verification-before-completion`, `requesting-code-review`, `receiving-code-review`, `using-git-worktrees`, `finishing-a-development-branch` | [obra/superpowers](https://github.com/obra/superpowers) v7.0.2, commit `22f0b46` | MIT, `licenses/superpowers.LICENSE` |
| `test-case-writer`, `bug-report`, `bug-triage-pack`, `exploratory-test-charter`, `regression-test-plan`, `qa-release-signoff`, `qa-handoff-package` | [mohitagw15856/pm-claude-skills](https://github.com/mohitagw15856/pm-claude-skills) (bộ `pm-qa`), commit `961a2b0` | MIT, `licenses/pm-claude-skills.LICENSE` |
| `c4-architecture` | [davila7/claude-code-templates](https://github.com/davila7/claude-code-templates), commit `e7d2e4b` | MIT, `licenses/claude-code-templates.LICENSE` |
| `adr-scribe` | [muthub-ai/c4-skills](https://github.com/muthub-ai/c4-skills), commit `670fdcd` | MIT, `licenses/c4-skills.LICENSE` |
| `architecture-diagram` | [konraddzbik/architecture-diagram-skill](https://github.com/konraddzbik/architecture-diagram-skill) v1.7.0, commit `7ae6a5e` | MIT, `licenses/architecture-diagram-skill.LICENSE` |

Ghi chú:

- Bộ superpowers được **chép vào repo** chứ không cài plugin. Plugin superpowers có hook đầu phiên chèn nội dung đánh dấu `EXTREMELY_IMPORTANT` vào mọi phiên, có thể lấn luật của nhóm. Chép skill thì không có hook đó. Skill nhắc `superpowers:<tên>` nghĩa là skill `<tên>` ở đây.
- `settings.json` đặt `SUPERPOWERS_DISABLE_TELEMETRY=1`: trang brainstorming trực quan không tải logo từ máy chủ ngoài.
- Thư mục `skills/` được ruff và pre-commit bỏ qua; không sửa định dạng file của nguồn.
- Cập nhật skill: chép lại thư mục skill từ commit mới của nguồn, sửa số commit trong bảng, mở PR. Không sửa nội dung skill của nguồn trong repo; luật riêng của nhóm viết vào `skill-router` hoặc `AGENTS.md`.

## Plugin nên cài (tùy chọn, mỗi người tự cài)

Plugin cài theo máy, không theo repo. Các plugin dưới đây đều ở marketplace chính thức [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official). Nếu lệnh báo không tìm thấy marketplace: `claude plugin marketplace add anthropics/claude-plugins-official`.

| Plugin | Lệnh | Lợi ích | Cần thêm |
|---|---|---|---|
| `pyright-lsp` | `claude plugin install pyright-lsp@claude-plugins-official` | Claude thấy lỗi kiểu, đi tới định nghĩa, tìm chỗ gọi hàm như IDE thay vì grep | `uv tool install pyright` (có lệnh `pyright-langserver`) |
| `pr-review-toolkit` | `claude plugin install pr-review-toolkit@claude-plugins-official` | Các agent review chuyên biệt: lỗi bị nuốt im lặng, độ phủ test, comment sai | |

`/code-review` có sẵn trong Claude Code, không cần cài.
