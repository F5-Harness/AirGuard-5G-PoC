# Design token của giao diện

Giá trị màu, font, bo góc nằm ở một chỗ: [frontend/src/index.css](../../frontend/src/index.css) (`@theme` của Tailwind). File này giải thích cách dùng, không chép lại mã màu. Trong component dùng tên token (`bg-surface`, `text-muted`), không viết mã màu.

## Màu

| Token | Dùng cho |
|---|---|
| `canvas` | Nền toàn màn hình |
| `surface` | Nền bảng, thẻ |
| `line` | Viền, đường kẻ |
| `ink` | Chữ chính |
| `muted` | Chữ phụ |
| `accent`, `on-accent` | Nút chính, viền focus, mục đang chọn; chữ trên nền `accent` |
| `<mức>` | Điểm, đường trên bản đồ |
| `<mức>-soft`, `<mức>-ink` | Nền và chữ của nhãn mức |
| `on-level` | Chữ trên nền đặc `<mức>` |

`<mức>` là `watch`, `warning`, `danger`.

## Mức cảnh báo

Mỗi mức khác nhau ở cả chữ, hình và màu. Hiển thị bằng component `AlertBadge`, không tự dựng lại.

| Mức | Nhãn | Hình |
|---|---|---|
| `watch` | Theo dõi | tròn, xanh dương |
| `warning` | Cảnh báo | thoi, vàng |
| `danger` | Nguy hiểm | tam giác, đỏ |

Tương phản chữ phải từ 4.5:1. `frontend/src/tokens.test.ts` kiểm tra mọi cặp màu chữ/nền; thêm cặp mới thì thêm vào test.

## Chữ

* Be Vietnam Pro cho toàn giao diện; JetBrains Mono cho số đo (`font-mono`). Font đóng gói cùng app, không tải từ mạng.
* Cỡ chữ theo thang Tailwind:

| Class | px | Dùng cho |
|---|---|---|
| `text-xs` | 12 | Bảng, nhãn mức |
| `text-sm` | 14 | Nội dung |
| `text-base` | 16 | Tiêu đề thẻ |
| `text-2xl` | 24 | Tên app |
| `text-3xl` | 30 | Banner cảnh báo |
| `text-5xl` | 48 | Số đo chính |

## Khoảng cách và hình khối

* Khoảng cách theo thang 4 px của Tailwind: trong thẻ `p-5`, giữa các phần tử `gap-2` đến `gap-4`, lề màn hình `p-8`.
* Thẻ: `rounded-card`, `border-line`, `shadow-card`. Nhãn và nút: `rounded-full`.
* Banner Nguy hiểm dùng `shadow-glow`. Thẻ trượt vào bằng `animate-rise`.
* Mọi chuyển động phải tắt được khi hệ điều hành bật giảm chuyển động (`motion-reduce:`).

## Chạy

Cần Node 20.19+ hoặc 22.12+.

```bash
npm --prefix frontend ci
npm --prefix frontend run dev     # http://localhost:5173
npm --prefix frontend run test
npm --prefix frontend run lint
npm --prefix frontend run build
```

App đọc mock run trong `frontend/public/data/mock/` (không commit). Sinh bằng lệnh dưới đây, cần code của PR #56 và #61:

```bash
uv run python -m airguard.io.mock --out frontend/public/data/mock
```

Dữ liệu theo [docs/data-contract.md](https://github.com/F5-Harness/AirGuard-5G-PoC/blob/feat/60-schema-v2/docs/data-contract.md) `schema_version` 2; bản khác bị từ chối. Thêm vào địa chỉ: `?run=data/<thư mục>` để đọc lần chạy khác; `?fixture=1` hoặc `?fixture=30` để dùng dữ liệu giả nhiều mục tiêu. Bản đồ nền lấy từ [OpenFreeMap](https://openfreemap.org); mất mạng thì app hiện nền trống và báo rõ.
