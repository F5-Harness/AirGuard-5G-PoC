# Quy trình làm việc

Mục tiêu: `dev` lúc nào cũng chạy được, `main` là bản ổn định để demo và nộp sau mỗi sprint, và không ai phải sửa lỗi kiểu "máy em chạy được".

Checklist ngắn cho mỗi phiên làm việc (cho cả người và AI agent): [AGENTS.md](AGENTS.md). Cách kiểm thử: [docs/TESTING.md](docs/TESTING.md).

## Ai làm gì

| Người | Tài khoản | Việc |
|---|---|---|
| Thạch | `@ThachTheStone` | DevOps, `io`, `eval`; review và merge frontend; hồ sơ dự thi |
| Khuyên | `@PasserineVKK` | Thuật toán (`dsp`, `tracker`, `geofence`); review và merge phần thuật toán, kênh |
| Dương | `@NgoHoangThaiDuong` | Frontend |
| Lan Anh | `@ntla2k6-cloud` | Frontend, Scrum |
| Phúc | `@pd-phuc` | Mô hình kênh (`channel`) |

Con người giữ quyết định và trải nghiệm người dùng (UX). Agent làm tính năng và sửa lỗi theo docs. Docs trong repo là nguồn chuẩn: quyết định nào chưa ghi vào docs thì agent của người khác không biết.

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
git clone https://github.com/F5-Harness/Si-Cong-Nong-Thuong-Binh.git
cd Si-Cong-Nong-Thuong-Binh
git switch dev    # main là nhánh mặc định, nhưng việc hằng ngày làm từ dev
make setup    # cài Python 3.11, thư viện theo uv.lock và hook pre-commit
make test
```

Đã clone từ trước: `git fetch origin && git switch dev`. Bản clone có trước khi repo đổi tên (26/12) vẫn chạy, nhưng nên trỏ `origin` sang tên mới: `git remote set-url origin https://github.com/F5-Harness/Si-Cong-Nong-Thuong-Binh.git`.

## 3. Mỗi việc

1. **Issue trước.** Mỗi việc có một issue: ít nhất một nhãn lĩnh vực ([bảng nhãn](#nhãn) bên dưới), milestone của sprint, gán cho người làm. PR cũng gắn nhãn như issue.
2. **Tạo nhánh từ `dev` mới nhất:**
   ```bash
   git switch dev && git pull --ff-only origin dev
   git switch -c feat/12-cfar-2d
   ```
3. **Làm theo loại việc** ([bảng](#kiểm-theo-loại-việc) bên dưới). **Viết test cùng lúc với code**, tốt nhất viết test trước ([docs/TESTING.md](docs/TESTING.md)). Commit thường xuyên; hook pre-commit tự chạy ruff và chặn tệp lớn hơn 1 MB. Nếu hook sửa tệp, `git add` lại rồi commit tiếp.
4. **Giữ nhánh mới:** đầu mỗi buổi và trước khi push, `git fetch origin && git merge origin/dev`. Dùng merge, không rebase nhánh đã push, để không phải force-push.
5. **Trước khi mở PR**, chạy kiểm tra theo bảng ở [AGENTS.md](AGENTS.md) mục 3 (tối thiểu `make lint` và `make test`; sửa pipeline hay config thì `make check`; sửa `frontend/` thì ba lệnh `npm` trong bảng).
6. **Mở PR vào `dev`:**
   ```bash
   git push -u origin feat/12-cfar-2d
   gh pr create --base dev
   ```
   - Tiêu đề theo Conventional Commits: `<loại>(<mô-đun>): <mô tả>`, ví dụ `feat(dsp): CFAR 2D trên bản đồ Range-Doppler`. Squash merge dùng tiêu đề này làm commit trên `dev`; CI kiểm tra định dạng.
   - Điền đủ template: `Closes #12`, mức rủi ro, lập luận và dẫn chứng, đối chiếu docs, kết quả tự kiểm tra. Người sau tìm lại lý do của một thay đổi ở đây.
   - Chưa xong mà muốn hỏi ý kiến: mở **Draft PR**.
   - GitHub tự gửi yêu cầu review theo [CODEOWNERS](.github/CODEOWNERS), **trừ** khi bạn chính là người ghi ở đó. Khi ấy tự nhờ người duyệt theo bảng ở [mục 4](#4-review-và-merge): `gh pr edit <số> --add-reviewer <tài khoản>`.

### Kiểm theo loại việc

| Loại việc | Phải làm |
|---|---|
| Quyết định (nhãn `docs:*`) | Báo cả nhóm, cập nhật docs hoặc ADR. PR docs vào `dev` **trước** PR code làm theo nó. Ngoại lệ: đổi hợp đồng dữ liệu thì chốt trong issue trước, rồi sửa `types.py`, `docs/data-contract.md` và `schema_version` trong **cùng một PR** |
| Tính năng, sửa lỗi | Trước khi code: skill `test-case-writer` chuyển tiêu chí trong issue thành test. Sau khi code: một phiên agent **khác** phiên viết code đối chiếu kết quả với docs. Đổi số liệu thì thêm skill `regression-test-plan` |
| Frontend | Như dòng trên, cộng kiểm thử Playwright khi `frontend/e2e/` đã có trong repo (#57); trước đó mở app kiểm tay. Dán kết quả vào PR |
| UX (nhãn `UX`) | Điền phiếu UX trong PR. **Người** duyệt trên bản chạy thật; Playwright không thay bước này |

### Nhãn

| Nhãn | Dùng cho | Ai quyết |
|---|---|---|
| `UX` | Đổi trải nghiệm trên app: bố cục, câu chữ, luồng thao tác | Người |
| `docs:srs` | Đặc tả yêu cầu phần mềm. **Không** phải tín hiệu SRS (Sounding Reference Signal) của 5G | Người |
| `docs:research` | Nghiên cứu, kiểm chứng, spike (thử nhanh có giới hạn thời gian để trả lời một câu hỏi) | Người |
| `docs:ho-so-du-thi` | Hồ sơ nộp BTC | Người |
| `docs:system` | Thiết kế hệ thống: ADR, hợp đồng dữ liệu, kiến trúc, quy trình nhóm | Người |
| `docs:ui-ux` | Tài liệu giao diện: sitemap, wireframe, design token | Người |
| `frontend` | `frontend/`, `app/` | Agent làm |
| `backend` | Pipeline, `eval`, `config/`, CI, hạ tầng | Agent làm |
| `database` | `io`, schema, dữ liệu (dự án chưa có database) | Agent làm |
| `science:channel`, `science:dsp`, `science:tracker`, `science:geofence` | Thuật toán, theo mô-đun | Agent làm |
| `bug` | Lỗi; luôn kèm một nhãn lĩnh vực | |
| `priority:high`, `P1`, `P2` | Độ ưu tiên: đang chặn người khác, quan trọng trong sprint, làm nếu còn thời gian | |

"Agent làm" nghĩa là agent được code theo docs; người vẫn duyệt PR. Có `UX` hoặc `docs:*` đi kèm thì agent chỉ soạn nháp, chờ người chốt.

## 4. Review và merge

| Người viết PR | Phần | Người duyệt | Người merge |
|---|---|---|---|
| Dương, Lan Anh, Phúc | Thuật toán, kênh, geofence | Khuyên | Khuyên |
| Dương, Lan Anh, Phúc, Dependabot | Mọi phần còn lại: frontend, UX, hồ sơ, docs, `io`, `eval`, `config/`, CI | Thạch | Thạch |
| Khuyên, hoặc PR có commit của Khuyên | Bất kỳ | Thạch; kênh thì Phúc cũng được | Khuyên |
| Thạch, hoặc PR có commit của Thạch | Bất kỳ | Khuyên; frontend, UX thì Dương hoặc Lan Anh cũng được | Thạch |

- **Không ai duyệt PR của mình.** Người có commit trong PR (không tính commit merge `dev`, kể cả nút **Update branch**) cũng không duyệt PR đó, dù người khác mở PR. GitHub chỉ chặn người mở PR, phần còn lại nhóm tự giữ.
- **Vắng người:** Thạch hoặc Khuyên vắng thì bạn còn lại duyệt và merge thay. Không có người duyệt theo bảng thì nhờ một thành viên khác không có commit trong PR.
- Push thêm code sau khi được duyệt (không tính merge `dev`) thì nhờ duyệt lại.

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

Bấm **Squash and merge**. Thạch và Khuyên tự merge PR của mình sau khi người khác duyệt. PR của người khác do Thạch (frontend, hồ sơ, hạ tầng) hoặc Khuyên (thuật toán, kênh) merge. PR thuộc cả hai phần thì một trong hai bạn merge sau khi hỏi bạn còn lại. Nhánh tự xóa sau khi merge. Issue ghi trong `Closes #` được workflow `close-issues` đóng khi commit vào `dev` (GitHub chỉ tự đóng issue khi PR vào nhánh mặc định `main`).

**Sau mỗi lần merge:** người merge báo nhóm. Ai đang có nhánh mở thì chạy `git fetch origin && git merge origin/dev` trên nhánh của mình, xử lý conflict ngay và chạy lại test.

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
