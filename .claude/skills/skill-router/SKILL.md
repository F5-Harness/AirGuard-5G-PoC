---
name: skill-router
description: "Chọn đúng skill và luồng làm việc theo TÌNH HUỐNG của dự án AirGuard 5G PoC (Python: channel, dsp, tracker, geofence, io, eval, app Streamlit): thiết kế thuật toán, kế hoạch, TDD, debug, review PR, test hồi quy số liệu, bug, ADR, sơ đồ kiến trúc, phát hành cuối sprint. Use at the start of any non-trivial task in this repo, when the user asks which skill or flow to use, or when the next step after a skill is unclear. Từ khóa: nên dùng skill nào, bắt đầu từ đâu, bước tiếp theo, quy trình, workflow."
---

# Skill router: AirGuard 5G PoC

Đọc tình huống, chọn **một luồng** trong bảng, nói cho người dùng biết đã chọn luồng nào và vì sao (một câu), rồi làm bước đầu tiên. Không liệt kê cả bảng. Trước khi khẳng định một skill làm gì, đọc `SKILL.md` của skill đó: mô tả ở đây chỉ để định hướng.

## Luật chung

SOUL.md, AGENTS.md và CONTRIBUTING.md thắng mọi skill. Khi skill bảo làm khác:

- Không tự commit hay push khi người dùng chưa yêu cầu. Không bao giờ approve hay merge PR. Không thêm dòng ghi công AI (`Co-Authored-By`…).
- PR chỉ vào `dev`. `finishing-a-development-branch`: chỉ dùng lựa chọn "push và mở PR vào `dev`"; không merge cục bộ vào `dev` hay `main`.
- Lỗi bắt được: mở GitHub Issue (kiểm tra trùng trước, nhãn `bug` + một nhãn lĩnh vực trong CONTRIBUTING.md mục 3; SOUL.md mục 3).
- Nơi lưu sản phẩm của skill: bảng ở mục 3, không dùng đường dẫn mặc định của skill (`docs/superpowers/...`).
- Không tạo file báo cáo, ghi chú hay kết quả chạy theo ngày, theo PR trong repo. Kết quả ghi vào PR hoặc issue.
- Skill nhắc `superpowers:<tên>` nghĩa là skill `<tên>` trong `.claude/skills/` (bộ superpowers được chép vào repo, không cài plugin). `superpowers:writing-skills` không có trong bộ này.

## 1. Xác định tình huống

Người dùng đang muốn **quyết định** (thuật toán, giao diện giữa mô-đun), **lập kế hoạch**, **viết code**, **kiểm chứng** (test, số liệu), **sửa lỗi**, **review**, hay **phát hành**? Không khớp luồng nào thì làm bình thường, không ép skill.

## 2. Bảng luồng

| # | Tình huống (dấu hiệu) | Luồng skill | Dừng ở đâu |
|---|---|---|---|
| P1 | Còn câu hỏi mở về thuật toán, giao diện giữa các mô-đun, phạm vi ("nên dùng CA-CFAR hay OS-CFAR", "tracker nhận gì từ dsp") | `brainstorming` → design doc | Người dùng duyệt design doc |
| P2 | Design đã duyệt, cần chia việc | `writing-plans` → mở mỗi task thành GitHub Issue nếu người dùng đồng ý | Người dùng duyệt plan |
| P3 | Thực hiện plan | `subagent-driven-development` (giao `sonnet-coder`, `sonnet-tester`) hoặc `executing-plans` (tự làm) | Mỗi task: test xanh, rồi mới sang task sau |
| C1 | Viết hàm, thuật toán, sửa lỗi có thể kiểm bằng test | `test-case-writer` (tiêu chí trong issue → danh sách test) → `test-driven-development`: test đỏ trước (ca giải tích, seed cố định, `np.testing.assert_allclose`), rồi code | Test xanh + `make lint` |
| C2 | Làm song song nhiều nhánh, review PR người khác mà không muốn đụng nhánh đang làm | `using-git-worktrees` (thư mục `.worktrees/`) | |
| D1 | Lỗi khó, test đỏ chưa rõ nguyên nhân, kết quả số bất thường | `systematic-debugging` → mở Issue → C1 để thêm test tái hiện | Không sửa khi chưa tìm ra nguyên nhân gốc |
| R1 | Trước khi mở PR, hoặc được nhờ review | `requesting-code-review`; trên PR: `/code-review` (thêm `--comment` để đăng lên PR). PR tính năng, sửa lỗi: phiên khác với phiên viết code đối chiếu docs và issue, ghi vào comment PR | Lỗi nghiêm trọng đã sửa hoặc có Issue |
| R2 | Nhận góp ý review | `receiving-code-review`: kiểm chứng từng ý, không đồng ý cho có | |
| V1 | Sắp nói "xong", "đã sửa", "test pass" | `verification-before-completion`: chạy lệnh, đọc output rồi mới khẳng định | Luôn áp dụng |
| Q1 | Viết bộ test cho một mô-đun từ tiêu chí trong issue | `test-case-writer` → chuyển thành test pytest `tests/test_<mô-đun>_<chủ-đề>.py` | |
| F1 | Sửa giao diện trong `frontend/` | C1 với Vitest → `pw-generate` → `pw-review` → chạy test (đỏ thì `pw-fix`). Máy chưa có skill `pw-*` hoặc repo chưa có `frontend/e2e/`: mở app kiểm tay, ghi vào PR | Có nhãn `UX`: người duyệt trên bản chạy thật |
| Q2 | Có lỗi người dùng mô tả, cần tái hiện | `bug-report` (báo cáo thô thì `bug-triage-pack`) → GitHub Issue | Không tự sửa khi chưa được giao |
| Q3 | Test khám phá app Streamlit trước demo | `exploratory-test-charter` → chạy `make app` theo charter → Q2 cho mỗi lỗi | |
| Q4 | Thuật toán đổi, cần biết phải chạy lại gì; dựng kiểm thử hồi quy | `regression-test-plan` (baseline JSON trong `tests/`, ngưỡng sai lệch) | |
| Q5 | Cuối sprint: release `dev` → `main` | `regression-test-plan` → `qa-release-signoff` | Quyết định phát hành là của DevOps và nhóm |
| Q6 | Bàn giao một việc cho người kiểm | `qa-handoff-package` | |
| A1 | Ghi lại **vì sao** chọn một thuật toán, thư viện, hệ tọa độ | `adr-scribe` (retro-document nếu đã quyết) | Người dùng duyệt từng ADR |
| A2 | Sơ đồ kiến trúc tĩnh cho báo cáo (C4, Mermaid) | `c4-architecture` | |
| A3 | Sơ đồ tương tác pipeline để demo, bảo vệ | `architecture-diagram` | |

## 3. Nơi lưu sản phẩm

| Sản phẩm | Lưu ở |
|---|---|
| Design doc (`brainstorming`) | `docs/design/YYYY-MM-DD-<chủ-đề>-design.md`, vào repo qua PR |
| Plan (`writing-plans`) | `docs/plans/YYYY-MM-DD-<chủ-đề>-plan.md`, **không commit** (đã có trong `.gitignore`). Việc chia cho nhóm: GitHub Issue |
| ADR | `docs/adr/NNNN-<tên>.md` |
| Sơ đồ C4 | `docs/architecture/` |
| Sơ đồ tương tác | `docs/architecture/interactive/` |
| Test case | Code pytest trong `tests/`; danh sách kiểm tra tay để trong issue |
| Bug, charter test khám phá | GitHub Issue (charter trong thân issue, mỗi phiên một comment) |
| Regression plan, release sign-off | Mô tả PR release `dev` → `main` |
| Review, QA handoff, kết quả test | Comment trong PR hoặc issue |

Thêm file tài liệu mới vào repo thì thêm một dòng vào `docs/README.md` trong cùng PR.

## 4. Không có trong bộ này

Skill Playwright (`pw-*`) hiện chỉ có trên máy DevOps, sẽ vào repo cùng #57. `api-test-plan`, `problem-based-srs`, `graphify` chỉ có trên máy DevOps (không commit). Thư viện đầy đủ (BA 45ck, kiến trúc 45ck, mattpocock…) chưa nạp. Nếu tình huống cần một skill trong đó, nói tên skill và lý do để người dùng quyết.
