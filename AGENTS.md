# Hướng dẫn cho AI agent

Điểm vào chung cho mọi agent (Claude Code, Codex, Copilot…) và là checklist cho người. Claude Code nạp file này và [SOUL.md](SOUL.md) qua `CLAUDE.md`; agent khác đọc thêm [SOUL.md](SOUL.md) (bắt buộc). Quy trình đầy đủ cho người: [CONTRIBUTING.md](CONTRIBUTING.md); kiểm thử: [docs/TESTING.md](docs/TESTING.md). Chỉ mở mục cần dùng.

## 1. Bắt đầu phiên (theo thứ tự)

1. **Lấy `dev` mới nhất.** Việc mới:
   ```bash
   git switch dev && git pull --ff-only origin dev
   git switch -c feat/<số-issue>-<tên-ngắn>     # hoặc fix/, test/, docs/, chore/
   ```
   Tiếp tục nhánh cũ: `git fetch origin && git merge origin/dev` trước khi sửa. Claude Code tự nhắc việc này đầu phiên (hook `.claude/hooks/sync-check.sh`).
2. `uv.lock` vừa đổi (sau khi pull) thì chạy `uv sync --all-groups`.
3. Đọc issue hoặc PR của việc đang làm: `gh issue view <số>`, `gh pr view <số>`. Chưa có issue thì mở issue trước. Rồi đọc docs theo nhãn, **trước khi sửa code**:

   | Nhãn | Đọc |
   |---|---|
   | `frontend`, `UX`, `docs:ui-ux` | [design-tokens](docs/ux/design-tokens.md), wireframe trong `docs/ux/`, [data-contract](docs/data-contract.md), [ADR 0002](docs/adr/0002-ui-stack.md) |
   | `database` | [data-contract](docs/data-contract.md) |
   | `science:*` | `docs/adr/`, `config/base.yaml`, [docs/TESTING.md](docs/TESTING.md) mục 2–3 |
   | `backend` | [docs/TESTING.md](docs/TESTING.md), `config/` |
   | `docs:system`, `docs:research` | `docs/adr/`, `docs/design/`, [data-contract](docs/data-contract.md) |
   | `docs:srs` | Chưa có tài liệu: hỏi người giao việc |
   | `docs:ho-so-du-thi` | [checklist](docs/ho-so/checklist.md), [dàn ý thuyết minh](docs/ho-so/thuyet-minh.md) |

   Ý nghĩa từng nhãn: [CONTRIBUTING.md](CONTRIBUTING.md#nhãn).
4. Máy có `graphify-out/` (không commit): tra `graphify query "<câu hỏi>"`, `graphify def <tên>`, `graphify callers <tên>` trước khi grep hay đọc cả file.

## 2. Trong khi làm

- Một nhánh, một việc, một PR vào `dev`. Nhánh sống không quá 1 ngày; việc lớn thì chia nhiều PR nhỏ.
- Có nhãn `UX` hoặc `docs:*`: đây là việc người quyết. Agent chỉ soạn nháp và nêu khuyến nghị, chờ người chốt.
- Docs thiếu, hoặc mâu thuẫn với issue hay code: dừng phần đó và hỏi, không tự đoán. Quyết định mới thì báo nhóm và cập nhật docs trước khi code theo.
- Tính năng, sửa lỗi: dùng skill `test-case-writer` chuyển tiêu chí trong issue thành test trước khi code.
- Chỉ sửa mô-đun được giao. Đổi giao diện giữa các mô-đun (hàm công khai, shape mảng, đơn vị, khóa config) thì nói trong issue hoặc PR và gắn chủ mô-đun bên kia ([CODEOWNERS](.github/CODEOWNERS)); quyết định lớn ghi ADR trong `docs/adr/`.
- Code tính toán:
  - Ngẫu nhiên chỉ qua `numpy.random.Generator` truyền vào hoặc tạo từ seed (`np.random.default_rng(seed)`); không dùng `np.random.seed` toàn cục.
  - Đơn vị SI (m, s, Hz, rad) trừ khi tên biến nói khác (`_db`, `_deg`). Docstring ghi đơn vị và shape mảng.
  - Tham số chỉnh được đặt trong `config/`, đọc bằng `load_scenario`; không viết số cứng trong code. Thêm khóa config thì thêm vào `config/base.yaml`, sửa kịch bản nếu cần, có test.
  - Không che lỗi bằng `try/except` trả giá trị mặc định, cắt giá trị (clip) hay fallback im lặng. Sai đầu vào thì báo lỗi rõ.
  - Vector hóa bằng NumPy; không lặp Python qua từng phần tử khi xử lý cả CPI.
- **Không tạo file báo cáo, ghi chú hay kết quả chạy theo ngày, theo PR trong repo.** Kết quả test, review, số liệu ghi vào PR hoặc issue. Kết quả chạy để trong `results/` (không commit). Thêm file tài liệu mới thì thêm một dòng vào [docs/README.md](docs/README.md) trong cùng PR.

## 3. Trước khi push

1. `git fetch origin && git merge origin/dev`. Có thay đổi mới thì chạy lại bước 2.
2. Chạy kiểm tra theo phần đã sửa. Báo kết quả bằng số pass/fail, không viết "chắc chạy được".

| Đã sửa | Lệnh | Đạt khi |
|---|---|---|
| Code Python (`src/`, `tests/`, `app/`) | `make lint`, `make test` | 0 lỗi lint, 0 test fail |
| Pipeline hoặc cấu hình (`src/airguard/`, `config/`) | `make check` (lint, test, chạy S1–S4 với seed 7) | thoát mã 0 |
| Thuật toán làm đổi số liệu (Pd, Pfa, RMSE, thời gian mỗi CPI) | `uv run pytest -m "slow or perf"`, so số liệu trước và sau | bảng trước/sau trong PR ([docs/TESTING.md](docs/TESTING.md) mục 5) |
| `frontend/` | trong `frontend/`: `npm run lint`, `npm test`, `npm run build`; mở thử phần đã sửa | cả ba thoát mã 0, không lỗi console |
| `app/` | `make app`, mở thử phần đã sửa | không lỗi trên trang, không traceback trong terminal |
| `pyproject.toml`, `uv.lock` | `uv sync --locked` | không báo lệch |
| `.github/` | xem tab Checks của PR | các job chạy đúng như ý định |
| Chỉ tài liệu | link tương đối trong file đã sửa | không link hỏng |

Máy không có `make`: cột lệnh tương đương ở [README.md](README.md#bắt-đầu-nhanh).

3. Tiêu đề PR theo Conventional Commits, vì squash merge dùng tiêu đề PR làm commit trên `dev`: `<loại>(<mô-đun>): <mô tả>`, ví dụ `feat(dsp): CFAR 2D trên bản đồ Range-Doppler`. Loại: `feat`, `fix`, `test`, `docs`, `refactor`, `perf`, `chore`, `ci`, `build`. CI kiểm tra định dạng này.
4. Điền đủ [PR template](.github/pull_request_template.md): `Closes #<số>`, mức rủi ro, lập luận và dẫn chứng, đối chiếu docs, kết quả tự kiểm tra kèm số pass/fail. Gắn nhãn lĩnh vực cho PR.
5. **Sau khi mở PR** tính năng hoặc sửa lỗi: một phiên agent hoặc một người **khác** với phiên viết code đối chiếu PR với docs và issue, ghi kết quả vào comment PR ([docs/TESTING.md](docs/TESTING.md) mục 4). Subagent có ngữ cảnh mới được tính là phiên khác; phiên viết code không tự QA.

## 4. Kết thúc phiên

1. Mọi lỗi gặp trong phiên đã có GitHub Issue, hoặc đã comment bằng chứng vào issue có sẵn ([SOUL.md](SOUL.md) mục 3).
2. Dừng các tiến trình mình đã mở (Streamlit, Monte Carlo chạy nền). Xóa worktree tạm (`git worktree remove .worktrees/<tên>`).
3. Báo lại: đã làm gì, kiểm tra bằng lệnh nào và kết quả, còn gì chưa làm hoặc cần người quyết.

## 5. Luật cứng

- Chỉ commit hoặc push khi người dùng yêu cầu; báo lại nhánh và commit hash.
- PR chỉ vào `dev`. Merge cần CI xanh và một người **khác** duyệt; ai duyệt, ai merge: [CONTRIBUTING.md](CONTRIBUTING.md#4-review-và-merge). Agent không approve, không merge PR. Không ai dùng quyền admin vượt CI hay review. Chỉ DevOps mở PR phát hành `dev` → `main`.
- Không `git push --force` lên nhánh chung (`dev`, `main`). Nhánh của mình đã có người review thì cũng không force-push; thêm commit mới.
- Không thêm `Co-Authored-By` hay dòng ghi công AI nào vào commit hoặc PR.
- Không đọc, in, commit `.env*`, `.streamlit/secrets.toml`, khóa hay token. Không commit dữ liệu nặng (`.npy`, `.mat`, `.h5`…) hay `results/`. Repo public.
- Không xóa test, không nới tolerance, không đổi seed của test, không đánh dấu `xfail`/`skip` khi chưa có issue ghi lý do.

## 6. Tài liệu

Mục lục: [docs/README.md](docs/README.md). Mỗi chủ đề một file nguồn; sửa ở đó, không tạo bản sao.
