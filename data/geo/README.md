# data/geo

GeoJSON ranh giới sân bay và đường băng quanh Cảng hàng không quốc tế Tân Sơn Nhất (phụ trách: @NgoHoangThaiDuong).

- Hệ tọa độ WGS84 (EPSG:4326), thứ tự `[kinh độ, vĩ độ]` theo chuẩn RFC 7946 GeoJSON.
- Giữ tệp nhỏ: pre-commit chặn tệp lớn hơn 1 MB.
- Dữ liệu OpenStreetMap phát hành theo giấy phép **ODbL 1.0**: mọi giao diện hiển thị bản đồ và tài liệu thuyết minh sử dụng dữ liệu này bắt buộc ghi nguồn **`© OpenStreetMap contributors`**.

## Tệp trong thư mục

- `tsn.geojson` (~23 KB): `FeatureCollection` gồm 3 đối tượng trích trực tiếp từ OpenStreetMap:
  - `TSN-AERODROME` (`Polygon`, 223 đỉnh): ranh giới Cảng hàng không quốc tế Tân Sơn Nhất (`VVTS` / `SGN`).
  - `TSN-RWY-07L-25R` (`LineString`, 13 đỉnh): đường băng `07L/25R` (3048 m × 46 m).
  - `TSN-RWY-07R-25L` (`LineString`, 19 đỉnh): đường băng `07R/25L` (3800 m × 46 m).

## Nguồn dữ liệu

- **OpenStreetMap** (`© OpenStreetMap contributors`, giấy phép [ODbL 1.0](https://opendatacommons.org/licenses/odbl/)):
  - Ranh giới sân bay: `way/54242195` (`aeroway=aerodrome`, `icao=VVTS`, `iata=SGN`, `ele=10`).
  - Đường băng `07R/25L`: `way/54242256` (`aeroway=runway`, `length=3800`, `width=46`, `ele=10`).
  - Đường băng `07L/25R`: `way/60946402` (`aeroway=runway`, `length=3048`, `width=46`, `ele=10`).
- **Truy xuất:** Overpass API (`https://overpass.kumi.systems/api/interpreter`), ngày `2026-12-24`.
- **Ghi chú phạm vi:** Ranh giới trong `tsn.geojson` là ranh giới địa lý sân bay và tim đường băng từ OpenStreetMap dùng cho PoC mô phỏng (giả định A5 trong đề cương); khi có dữ liệu hành lang cấm bay chính thức của cơ quan hàng không, thay thế đa giác tương ứng mà không phải đổi mã chuyển đổi tọa độ.
