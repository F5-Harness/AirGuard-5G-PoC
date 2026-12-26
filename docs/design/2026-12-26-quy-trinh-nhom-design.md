# Thiết kế: quy trình làm việc nhóm (bản 26/12)

Trạng thái: Thạch đã duyệt ngày 26/12, kèm thay đổi ở mục 6 (nhãn).

## 1. Mục đích

Docs trong repo là nguồn chuẩn để agent của mọi người code đúng cùng một cách. Con người giữ quyết định và trải nghiệm người dùng (UX); agent làm tính năng và sửa lỗi. Mỗi PR có một người khác duyệt và có đủ bằng chứng để sau này tra lại.

**Không làm:**

- Không thêm bộ docs mới song song (`WORKFLOW.md`…). Sửa các file đang là nguồn.
- Không bắt buộc Playwright trong CI.
- Không đổi quy trình phát hành `dev` → `main` và hotfix.
- Không mang sang từ B3W: script .NET, SQL Server, quy trình repo B, mẫu tiêu đề `[DD/MM][Tên]`.

**Coi là hỏng nếu:** quy trình làm chậm việc nộp ngày 31/12, hoặc PR sẵn sàng mà không ai merge được.

## 2. Các cách đã cân nhắc

| Cách | Được | Mất |
|---|---|---|
| A. Chỉ sửa docs và nhãn | Nhanh nhất | Luật merge dễ bị bỏ qua |
| **B. Docs, nhãn, ruleset; Playwright chạy tay (đã chọn)** | GitHub chặn người không có quyền merge; người làm FE có đủ công cụ | Thạch và Khuyên cùng bận thì PR phải chờ |
| C. Như B, Playwright bắt buộc trong CI | Bắt lỗi giao diện tự động | Test chập chờn có thể chặn cả nhóm sát hạn |

## 3. Vai trò

| Người | Tài khoản | Việc |
|---|---|---|
| Thạch | `@ThachTheStone` | DevOps, `io`, `eval`; review và merge frontend; làm tiếp #62; hồ sơ dự thi |
| Khuyên | `@PasserineVKK` | Thuật toán; review và merge phần thuật toán |
| Dương | `@NgoHoangThaiDuong` | Frontend |
| Lan Anh | `@ntla2k6-cloud` | Frontend, Scrum |
| Phúc | `@pd-phuc` | Mô hình kênh |

## 4. Quy trình một việc

1. **Đồng bộ:** pull `dev`, tạo nhánh từ `dev`.
2. **Làm:** agent đọc issue và docs của mô-đun trước khi sửa.
3. **Kiểm theo loại việc:**

   | Loại việc | Phải làm |
   |---|---|
   | Quyết định (nhãn `docs:*`) | Báo cả nhóm, cập nhật docs hoặc ADR. PR docs vào `dev` **trước** PR code làm theo nó |
   | Tính năng, sửa lỗi | Trước khi code: `test-case-writer` chuyển tiêu chí trong issue thành test. Sau khi code: một phiên agent **khác** phiên viết code đối chiếu kết quả với docs. Đổi số liệu thì thêm `regression-test-plan` |
   | Frontend | Như trên, cộng Playwright (`pw-generate`, `pw-review`, `pw-fix`), dán kết quả vào PR |
   | UX (nhãn `UX`) | Điền phiếu UX. **Người** duyệt trên bản chạy thật; Playwright không thay bước này |

4. **Mở PR vào `dev`**, một người khác duyệt, rồi merge theo mục 5.
5. **Sau mỗi lần merge:** người merge báo nhóm; mọi người chạy `git fetch origin && git merge origin/dev` trên nhánh của mình và tự xử lý conflict.

## 5. Duyệt và merge

- Mọi PR cần ít nhất một approve từ người **không viết commit nào trong PR đó**. GitHub chỉ chặn người mở PR tự approve, nên phần này dựa vào quy ước.

| Người viết | Phần | Người duyệt | Người merge |
|---|---|---|---|
| Dương, Lan Anh | Frontend, UX, hồ sơ | Thạch | Thạch |
| Phúc | Thuật toán, kênh | Khuyên | Khuyên |
| Khuyên | Bất kỳ | Người khác | Khuyên |
| Thạch | Bất kỳ | Khuyên, hoặc Dương/Lan Anh với frontend | Thạch |

- Bảng trên là bản lúc thiết kế. Bản đang dùng, gồm cả trường hợp vắng người: [CONTRIBUTING.md](../../CONTRIBUTING.md#4-review-và-merge).
- **#62:** Dương mở PR, Thạch viết tiếp. Cả hai đều có commit, nên Khuyên hoặc Lan Anh duyệt, Thạch merge.
- **Push thêm code sau khi được duyệt** (không tính merge `dev`) thì nhờ duyệt lại. Không bật luật tự động, vì `dev` đòi nhánh mới nhất và mỗi lần cập nhật nhánh sẽ phải duyệt lại.
- Agent vẫn không được approve hay merge PR.

**Ruleset:** giữ nguyên "Bảo vệ dev" (1 approve, CI xanh, bình luận đã xử lý, squash). Thêm ruleset riêng "Người merge dev":

- chỉ có luật `update` (restrict updates) trên `refs/heads/dev`;
- người được miễn: Thạch và Khuyên, `actor_type: User`, chế độ `exempt`.

Vì là ruleset riêng, Thạch và Khuyên chỉ được miễn luật này, vẫn phải đủ approve và CI. Chế độ `exempt` tránh việc phải tick ô "bypass rules" mỗi lần merge. Chưa kiểm chứng trên repo này: thử trên nhánh tạm trước, gồm một tài khoản được phép và một tài khoản không được phép. Nếu `User` không dùng được thì tạo team `mergers`.

Dương là admin nên vẫn sửa được ruleset. Chấp nhận, không đổi quyền của ai.

## 6. Nhãn

Mười bảy nhãn sau khi dọn. Mỗi issue và PR có ít nhất một nhãn lĩnh vực (`UX`, `docs:*`, `frontend`, `backend`, `database`, `science:*`).

| Nhãn | Dùng cho | Ai quyết |
|---|---|---|
| `UX` | Issue, PR làm đổi trải nghiệm trên app: bố cục, câu chữ, luồng thao tác | Người |
| `docs:srs` | Đặc tả yêu cầu phần mềm. **Không** phải tín hiệu SRS (Sounding Reference Signal) của 5G | Người |
| `docs:research` | Nghiên cứu, kiểm chứng, spike (thử nhanh có giới hạn thời gian để trả lời một câu hỏi) | Người |
| `docs:ho-so-du-thi` | Hồ sơ nộp BTC | Người |
| `docs:system` | Thiết kế hệ thống: ADR, hợp đồng dữ liệu, kiến trúc, quy trình nhóm | Người |
| `docs:ui-ux` | Tài liệu giao diện: sitemap, wireframe, design token | Người |
| `frontend` | `frontend/`, `app/` | Agent làm |
| `backend` | Pipeline, `eval`, `config/`, CI, hạ tầng | Agent làm |
| `database` | `io`, schema, dữ liệu. Dự án chưa có database | Agent làm |
| `science:channel`, `science:dsp`, `science:tracker`, `science:geofence` | Thuật toán, theo mô-đun | Agent làm |
| `bug` | Lỗi, dùng kèm một nhãn lĩnh vực | |
| `priority:high`, `P1`, `P2` | Độ ưu tiên; `priority:high` thay `P0` | |

"Agent làm" nghĩa là agent được code theo docs; người vẫn duyệt PR. Có `UX` hoặc `docs:*` đi kèm thì agent chỉ soạn nháp, chờ người chốt.

**Chuyển nhãn cũ:**

| Cũ | Mới |
|---|---|
| `ui-ux`, `accessibility`, `type:design` | Xem từng issue: đổi app thì `UX`; tài liệu giao diện thì `docs:ui-ux`; thiết kế hệ thống thì `docs:system` |
| `ho-so-du-thi` | `docs:ho-so-du-thi` |
| `type:research`, `type:spike` | `docs:research` |
| `documentation`, `type:docs` | Xem từng issue, chọn một nhãn `docs:*` |
| `module:app` | `frontend` |
| `module:infra`, `module:eval` | `backend` |
| `module:io` | `database` |
| `module:channel`, `module:dsp`, `module:tracker`, `module:geofence` | `science:` cùng tên mô-đun |
| `P0` | `priority:high` |
| Các nhãn khác | Xóa |

**Thứ tự bắt buộc:** lưu danh sách nhãn của mọi issue và PR vào comment của issue theo dõi → tạo và gắn nhãn mới → kiểm issue nào có `owner:*` mà chưa gán người thì gán → merge PR 1 (mẫu issue và Dependabot dùng nhãn mới) → xóa nhãn cũ. Trước bước xóa, hỏi Thạch lần cuối.

## 7. PR 1: docs, nhãn, CODEOWNERS

| File | Thay đổi |
|---|---|
| `CONTRIBUTING.md` | Mục 3–4 theo mục 4–5 ở trên; bỏ câu "Người mở PR bấm Squash and merge"; thêm bảng vai trò |
| `AGENTS.md` | Bước kiểm theo loại việc; bảng "nhãn → docs phải đọc"; luật merge ở mục 5 |
| `SOUL.md` | Mục 3: `bug` kèm một nhãn lĩnh vực, thay `module:*` |
| `docs/TESTING.md` | Cờ U: phiếu UX, người duyệt; tác giả không tự QA |
| `.github/pull_request_template.md` | Thêm "Lập luận và dẫn chứng", "Đối chiếu docs", "Phiếu UX" |
| `.github/ISSUE_TEMPLATE/*.yml`, `dependabot.yml` | Nhãn mới |
| `.github/CODEOWNERS` | `/frontend/`, `/app/`, `/docs/ux/`, `/docs/ho-so/` → Thạch. `geofence`, `data/geo/` → Khuyên. `channel` → Phúc và Khuyên |
| `.claude/skills/skill-router/SKILL.md` | Nhãn và luồng mới |
| `docs/README.md` | Thêm dòng cho file này |

Phần thêm vào PR template, giữ ngắn:

```markdown
## Lập luận và dẫn chứng
<!-- Vì sao chọn cách này, đã bỏ cách nào. Link issue, ADR, tài liệu, số liệu. -->

## Đối chiếu docs
| Yêu cầu (file, mục) | Bằng chứng (test, file:dòng) |
|---|---|

## Phiếu UX (chỉ khi có nhãn UX)
- Màn hình; trước → sau:
- [ ] Không tràn khung ở 1440×900
- [ ] Không lỗi console
- [ ] Có trạng thái đang tải, rỗng, lỗi
- Người duyệt ghi: `UX: Duyệt` hoặc `UX: Yêu cầu sửa` kèm lý do
```

## 8. PR 2: Playwright và CI frontend

```
frontend/
  playwright.config.ts     # baseURL, webServer, một cấu hình Chromium 1440×900
  e2e/
    README.md              # cách chạy, quy ước đặt tên, dữ liệu mock
    fixtures/              # phần dùng chung
    app.spec.ts            # test mẫu: mở trang, không lỗi console
  src/**/*.test.ts(x)      # Vitest như hiện tại
```

- **Tách hai bộ test:** `*.test.ts(x)` trong `src/` là Vitest, `*.spec.ts` trong `e2e/` là Playwright. Vitest chỉ quét `src/`.
- **Lệnh:** `npm run test:e2e`; `make web`, `make web-test`, `make web-e2e`. Report và trace không commit.
- **Dữ liệu:** mock sinh bằng `airguard.io.mock`. Test không phụ thuộc bản đồ nền tải từ mạng.
- **Skill:** commit 7 thư mục `pw`, `pw-init`, `pw-generate`, `pw-fix`, `pw-review`, `pw-coverage`, `pw-report`. Nguồn [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills), giấy phép MIT. Ghi nguồn, commit, các chỗ đã đổi tên và giấy phép vào `.claude/README.md` và `.claude/licenses/`. Không mang phần TestRail và BrowserStack.
- **CI (#57):** job `frontend` luôn chạy và luôn báo kết quả, nhưng bỏ qua các bước khi PR không chạm `frontend/`. Gồm `npm ci`, lint, Vitest, build. Chạy ổn trên một PR rồi mới thêm vào check bắt buộc. Playwright không nằm trong CI.

## 9. Thứ tự và mốc

1. **#61 rồi #62 đi trước.** ADR 0002: hết ngày 27/12 mà màn Giám sát chưa chạy được trên dữ liệu mock thì bản nộp quay về Streamlit.
2. PR 1 làm song song, vì không đụng file của #62 ngoài `docs/README.md`.
3. PR 1 vào `dev` → thử và bật ruleset → xóa nhãn cũ.
4. PR 2 sau #62, vì cả hai cùng sửa `package.json` và lockfile. Nếu nhóm quay về Streamlit thì PR 2 chỉ còn phần skill.

Mỗi PR cần một issue. PR của Thạch do Khuyên duyệt.

## 10. Xong khi

- [ ] Tài khoản ngoài Thạch và Khuyên không merge được PR đã đủ điều kiện vào `dev`; Thạch và Khuyên merge được, và vẫn bị chặn khi thiếu approve hoặc CI đỏ.
- [ ] Repo còn đúng 17 nhãn ở mục 6. Mọi issue đang mở có ít nhất một nhãn lĩnh vực.
- [ ] Không còn `module:`, `type:`, `P0` dùng làm nhãn trong docs, mẫu issue, Dependabot, `skill-router`.
- [ ] Máy vừa clone, làm theo `frontend/e2e/README.md` thì chạy được test Playwright mẫu.
- [ ] Link tương đối trong các file đã sửa không hỏng.

## 11. Để người thực hiện tự quyết

Câu chữ trong docs, cách phát hiện PR chạm `frontend/` trong CI, cổng chạy Playwright, nội dung test mẫu.

Không tự chuyển người nhận các issue hồ sơ đang gán cho Lan Anh; gửi danh sách để Thạch quyết.
