<!-- Tiêu đề PR: <loại>(<mô-đun>): <mô tả>, ví dụ feat(dsp): CFAR 2D trên bản đồ Range-Doppler. Base: dev. -->

## Mô tả

Closes #

<!-- PR này làm gì, vì sao cần. Một hai câu là đủ. -->

## Mức rủi ro ([docs/TESTING.md](https://github.com/F5-Harness/Si-Cong-Nong-Thuong-Binh/blob/dev/docs/TESTING.md) mục 4)

- [ ] **D** – chỉ tài liệu
- [ ] **T** – chỉ test
- [ ] **M** – bên trong một mô-đun, không đổi giao diện công khai
- [ ] **X** – liên mô-đun, `io/`, `config/`, thư viện, CI, hoặc đổi số liệu đầu ra
- [ ] **U** – đổi điều người xem app thấy (thêm ảnh trước/sau bên dưới)

## Thay đổi chính

-

## Lập luận và dẫn chứng

<!-- Vì sao chọn cách này, đã bỏ cách nào và vì sao. Link issue, ADR, tài liệu, số liệu. -->

## Đối chiếu docs

<!-- Mỗi yêu cầu trong docs hoặc issue một dòng. PR chỉ sửa tài liệu: ghi "Không áp dụng". -->

| Yêu cầu (file, mục hoặc issue) | Bằng chứng (test, file:dòng) |
|---|---|
|  |  |

## Phiếu UX

<!-- Chỉ điền khi PR có cờ U. Không có thì xóa mục này. -->

- Màn hình; trước → sau:
- [ ] Không tràn khung ở 1440×900
- [ ] Không lỗi console
- [ ] Có trạng thái đang tải, rỗng, lỗi
- Người duyệt comment `UX: Duyệt` hoặc `UX: Yêu cầu sửa` kèm lý do, sau khi mở bản chạy thật

## Tự kiểm tra

<!-- Commit đã kiểm, lệnh, kết quả bằng số. Ví dụ:
Commit a1b2c3d (đã merge origin/dev @ e4f5a6b)
make lint  → pass
make test  → 48 passed, 0 failed
make check → S1–S4 thoát mã 0
Mức T hoặc test sửa lỗi: kết quả mutation check. Đổi số liệu: bảng trước/sau. -->

## Cách kiểm tra

<!-- Lệnh, kịch bản, seed để người duyệt chạy lại. Ví dụ: make run SCENARIO=S1 SEED=7 -->

## Checklist

- [ ] Base là `dev` (PR phát hành và hotfix mới vào `main`); nhánh dạng `<loại>/<số-issue>-<tên>`
- [ ] Đã merge `origin/dev` mới nhất vào nhánh trước lần kiểm tra cuối
- [ ] PR có ít nhất một nhãn lĩnh vực (`UX`, `docs:*`, `frontend`, `backend`, `database`, `science:*`)
- [ ] Có test cho phần đổi (`tests/test_<mô-đun>_*.py`); không xóa test, không nới tolerance khi chưa có issue
- [ ] Thêm thư viện thì đã dùng `uv add` và commit cả `uv.lock`
- [ ] Đổi giao diện giữa mô-đun hay khóa config: đã báo chủ mô-đun liên quan, cập nhật tài liệu
- [ ] Không commit dữ liệu nặng, `results/`, khóa API; không có dòng ghi công AI

## Ảnh chụp / kết quả (nếu có)
