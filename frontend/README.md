# Giao diện AirGuard 5G

React + TypeScript + Vite ([ADR 0002](../docs/adr/0002-ui-stack.md)). Màu, font, mức cảnh báo: [docs/ux/design-tokens.md](../docs/ux/design-tokens.md). Dữ liệu đầu vào: [docs/data-contract.md](../docs/data-contract.md).

## Cần có

Node `^22.22.2`, `^24.15.0` hoặc `>=26` (bản nên dùng ghi ở `.nvmrc`). Sinh mock cần thêm `uv` ([README gốc](../README.md#bắt-đầu-nhanh)).

Các lệnh dưới đây chạy ở thư mục gốc repo.

## Cài và chạy

```bash
npm --prefix frontend ci
uv sync --all-groups
uv run python -m airguard.io.mock --out frontend/public/data/mock
npm --prefix frontend run dev
```

Mở địa chỉ Vite in ra. Tham số trên URL:

| Tham số | Dữ liệu |
|---|---|
| (không có) | `public/data/mock/` |
| `?run=<thư mục>` | lần chạy khác, đường dẫn tính từ `public/` |
| `?fixture=1` hoặc `?fixture=30` | dữ liệu giả sinh trong trình duyệt, không cần Python |

Giao diện đọc **schema 2**. Nếu lệnh mock của nhánh đang dùng còn sinh schema 1 (PR #61 chưa merge), trang sẽ báo lỗi `schema_version`; khi đó dùng `?fixture=30` hoặc sinh mock từ nhánh của #61. `public/data/` không commit.

Bản đồ nền tải từ OpenFreeMap; không có mạng thì hiện nền trống và vẫn ghi nguồn OpenStreetMap.

Nút "Góc nhìn 3D" (hoặc giữ chuột phải kéo) nghiêng bản đồ; khi nghiêng, mỗi UAV có đường gióng xuống mặt đất theo đúng độ cao. Vùng cấm vẫn là đa giác phẳng vì dữ liệu chưa có trần.

Màn **Tín hiệu** đọc `rd_raw`, `rd_svd` và `detections` ghi trong `meta.files`, chỉ tải khi mở màn này. `?fixture` không có bản đồ Range-Doppler nên cần mock hoặc `?run=`. Thang màu (`RD_SCALE_DB`) nằm ở `src/config.ts`. Dữ liệu chưa có phát hiện khi tắt SVD (#71), nên tắt SVD thì chỉ xem được bản đồ gốc.

## Kiểm tra trước khi push

```bash
npm --prefix frontend run lint
npm --prefix frontend run test
npm --prefix frontend run build
npm --prefix frontend run preview   # mở thử bản build
```
