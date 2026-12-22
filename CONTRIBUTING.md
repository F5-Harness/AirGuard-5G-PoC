# Quy trình làm việc

Mục tiêu: `dev` lúc nào cũng chạy được, `main` là bản ổn định để demo và nộp sau mỗi sprint, và không ai phải sửa lỗi kiểu "máy em chạy được".

Checklist ngắn cho mỗi phiên làm việc (cho cả người và AI agent): [AGENTS.md](AGENTS.md). Cách kiểm thử: [docs/TESTING.md](docs/TESTING.md).

## 1. Nhánh

```
feat/12-cfar-2d ─┐
fix/15-ekf-nan  ─┼─ PR, squash ─▶ dev ── PR phát hành cuối sprint, merge commit ─▶ main  (tag v0.N)
test/18-...     ─┘
hotfix/20-... ── PR ─▶ main, rồi cherry-pick sang dev
```

| Nhánh | Vai trò | Vào bằng cách nào |
|---|---|---|
| `dev` | Nơi gộp việc hằng ngày; mọi PR thường vào đây | PR từ nhánh việc, squash merge, 1 người khác duyệt, CI xanh |
| `main` | Nhánh mặc định trên GitHub. Bản ổn định cuối mỗi sprint: demo, nộp, deploy Streamlit Cloud | Chỉ PR phát hành từ `dev` (DevOps mở) hoặc từ `hotfix/*` |
| `<loại>/<số-issue>-<tên-ngắn>` | Một việc, sống không quá 1 ngày | Người làm việc đó push |

`<loại>`: `feat` (tính năng), `fix` (sửa lỗi), `test` (chỉ thêm test), `docs`, `chore` (hạ tầng, CI, cấu hình). Không ai push thẳng lên `dev` hay `main`, kể cả admin.

## 2. Lần đầu

```bash
git clone https://github.com/F5-Harness/AirGuard-5G-PoC.git
cd AirGuard-5G-PoC
git switch dev    # main là nhánh mặc định, nhưng việc hằng ngày làm từ dev
make setup    # cài Python 3.11, thư viện theo uv.lock và hook pre-commit
make test
```

Đã clone từ trước: `git fetch origin && git switch dev`.

## 3. Mỗi việc

1. **Issue trước.** Mỗi việc có một issue: nhãn mô-đun (`module:dsp`, `module:tracker`…), milestone của sprint, gán cho người làm.
2. **Tạo nhánh từ `dev` mới nhất:**
   ```bash
   git switch dev && git pull --ff-only origin dev
   git switch -c feat/12-cfar-2d
   ```
3. **Viết test cùng lúc với code**, tốt nhất viết test trước ([docs/TESTING.md](docs/TESTING.md)). Commit thường xuyên; hook pre-commit tự chạy ruff và chặn tệp lớn hơn 1 MB. Nếu hook sửa tệp, `git add` lại rồi commit tiếp.
4. **Giữ nhánh mới:** đầu mỗi buổi và trước khi push, `git fetch origin && git merge origin/dev`. Dùng merge, không rebase nhánh đã push, để không phải force-push.
5. **Trước khi mở PR**, chạy kiểm tra theo bảng ở [AGENTS.md](AGENTS.md) mục 3 (tối thiểu `make lint` và `make test`; sửa pipeline hay config thì `make check`).
6. **Mở PR vào `dev`:**
   ```bash
   git push -u origin feat/12-cfar-2d
   gh pr create --base dev
   ```
   - Tiêu đề theo Conventional Commits: `<loại>(<mô-đun>): <mô tả>`, ví dụ `feat(dsp): CFAR 2D trên bản đồ Range-Doppler`. Squash merge dùng tiêu đề này làm commit trên `dev`; CI kiểm tra định dạng.
   - Điền đủ template: `Closes #12`, mức rủi ro, kết quả tự kiểm tra.
   - Chưa xong mà muốn hỏi ý kiến: mở **Draft PR**.
   - GitHub tự gửi yêu cầu review cho chủ mô-đun theo [CODEOWNERS](.github/CODEOWNERS).

## 4. Review và merge

**Người duyệt** (chủ mô-đun, hoặc người được nhờ) xem PR trong ngày được nhờ:

- Đọc diff và mô tả PR. Với mức rủi ro M hoặc X ([docs/TESTING.md](docs/TESTING.md) mục 4), chạy lại lệnh trong mục "Cách kiểm tra" trên máy mình.
- Kiểm tra test có thật sự kiểm điều PR nói không: có ca giải tích hoặc bất biến, tolerance có lý do, không có test bị xóa hay nới.
- Lỗi phải sửa trước khi merge: **Request changes**, ghi `file:dòng` và lý do. Góp ý không bắt buộc: ghi rõ "không chặn".
- Lỗi nằm ngoài phạm vi PR: mở issue riêng, không bắt PR này sửa.

**Merge** khi đủ cả bốn điều kiện (ruleset của `dev` bắt buộc):

1. Một người **khác** tác giả PR đã duyệt (Approve).
2. CI xanh: `lint`, `test`, `pr-title`.
3. Mọi bình luận đã được xử lý (resolved).
4. Nhánh đã cập nhật theo `dev` mới nhất (nút **Update branch** trên PR, hoặc `git merge origin/dev` rồi push).

Người mở PR bấm **Squash and merge**. Nhánh tự xóa sau khi merge. Issue ghi trong `Closes #` được workflow `close-issues` đóng khi commit vào `dev` (GitHub chỉ tự đóng issue khi PR vào nhánh mặc định `main`).

## 5. Phát hành cuối sprint (DevOps)

1. **Chiều ngày cuối sprint:** chỉ merge PR sửa lỗi vào `dev`.
2. **Kiểm tra trên `dev`:** CI xanh; chạy `make check` và bộ test `slow`, `perf`; ghi bảng số liệu S1–S4 (seed 7).
3. **PR phát hành:** DevOps mở PR `dev` → `main`, tiêu đề `release: Sprint N (v0.N)`. Mô tả gồm: danh sách PR đã merge trong sprint, kế hoạch kiểm thử hồi quy và kết luận go/no-go (skill `regression-test-plan`, `qa-release-signoff`), bảng số liệu.
4. Một người khác duyệt, CI xanh, merge bằng **Create a merge commit** (không squash, để `main` giữ đủ lịch sử của `dev`).
5. **Gắn tag và ghi chú phát hành:**
   ```bash
   gh release create v0.N --target main --title "v0.N – Sprint N" --generate-notes
   ```
   Bản nộp cuối cùng gắn tag `v1.0`.

## 6. Sửa gấp trên `main` (hotfix)

Chỉ khi bản trên `main` (demo, Streamlit Cloud) có lỗi nghiêm trọng không chờ được tới lần phát hành sau.

1. `git switch -c hotfix/<số-issue>-<tên> origin/main`, sửa, thêm test tái hiện lỗi.
2. PR vào `main` (1 người duyệt, CI xanh), **Squash and merge**. DevOps gắn tag `v0.N.1`.
3. Đưa bản sửa về `dev`: `git switch -c fix/<số-issue>-<tên>-dev origin/dev && git cherry-pick <commit trên main>`, rồi PR vào `dev`.

## 7. Thư viện

```bash
uv add <gói>                # thư viện cho code trong src/
uv add --group app <gói>    # chỉ dùng cho app Streamlit
uv add --dev <gói>          # công cụ phát triển, kiểm thử
```

Lệnh nào cũng cập nhật `pyproject.toml` và `uv.lock`, và **phải commit cả hai tệp**. CI chạy `uv sync --locked`, nên sẽ báo lỗi nếu hai tệp không khớp nhau. Thêm thư viện mới cho `src/` thì nói lý do trong PR.

## 8. Dữ liệu và bí mật

- `results/` không được commit. Dữ liệu sinh ra từ code thì sinh lại, không lưu vào repo.
- Không commit `.npy`, `.mat`, `.h5`, `.pkl`… (đã có trong `.gitignore`). Baseline nhỏ cho kiểm thử hồi quy thì lưu dạng JSON trong `tests/baselines/`.
- Không đưa khóa API hay mật khẩu vào code. Dùng biến môi trường hoặc `.streamlit/secrets.toml` (đã có trong `.gitignore`). GitHub sẽ chặn push nếu phát hiện bí mật.

## 9. Dùng AI agent

- Bộ skill, agent và cấu hình Claude Code dùng chung nằm trong [.claude/](.claude/README.md). Luật cho agent: [AGENTS.md](AGENTS.md), [SOUL.md](SOUL.md).
- Code do AI viết vẫn là code của người mở PR: đọc hiểu từng dòng trước khi mở PR, người duyệt review như code bình thường.
- Không thêm dòng ghi công AI (`Co-Authored-By`…) vào commit hay PR (`.claude/settings.json` đã tắt sẵn).
