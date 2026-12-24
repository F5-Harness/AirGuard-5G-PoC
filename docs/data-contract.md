# Hợp đồng dữ liệu

Dữ liệu đi giữa Python và giao diện: tệp nào, cột nào, đơn vị gì. Kiểu gốc nằm ở [src/airguard/types.py](../src/airguard/types.py); đổi cột thì sửa `types.py`, file này và `schema_version` trong cùng một PR, rồi báo chủ `app`.

## Quy ước

- Đơn vị SI: m, s, m/s, rad, Hz. Công suất tính bằng dB.
- Tọa độ ENU (đông `x`, bắc `y`, lên `z`) tính bằng m, gốc ở mặt đất ngay dưới gNB. Lat/lon của gốc nằm trong `meta.origin`. Trên deck.gl, vẽ thẳng bằng `coordinateSystem: COORDINATE_SYSTEM.METER_OFFSETS` và `coordinateOrigin: [lon_deg, lat_deg]`, không cần tự đổi tọa độ.
- `cpi` đếm từ 0. Trạng thái (truth, track, alert) lấy ở **cuối** CPI: `t = (cpi + 1) * meta.cpi_s`.
- Phát hiện và bản đồ Range-Doppler đo trên cả CPI, thời điểm tham chiếu ở **giữa** CPI: `t = (cpi + 0.5) * meta.cpi_s`. So phát hiện với `truth.json` thì tính hình học đúng tại thời điểm này, không dùng dòng truth cùng `cpi` (lệch nửa CPI; trong mock, `r_bi` lệch tới khoảng 2 m).
- Mức cảnh báo, tăng dần: `theo_doi`, `canh_bao`, `khan`. Giao diện tự đặt tên hiển thị, ví dụ `khan` → `danger`. Python quyết định mức; giao diện không tự tính lại.

## Thư mục một lần chạy

Mỗi lần chạy là một thư mục chứa các tệp JSON (UTF-8, không có `NaN`). Bảng là mảng các object, mỗi object một dòng.

| Tệp | Nội dung |
|---|---|
| `meta.json` | Thông tin lần chạy, hình học, vùng cấm |
| `truth.json` | Quỹ đạo thật của từng mục tiêu |
| `detections.json` | Phát hiện trên bản đồ Range-Doppler (`Detection`) |
| `tracks.json` | Trạng thái track (`Track`) |
| `alerts.json` | Mức cảnh báo của từng track ở từng CPI (`Alert`) |
| `rd_raw.json`, `rd_svd.json` | Bản đồ Range-Doppler trước và sau khử nhiễu tĩnh bằng SVD, chỉ ở vài CPI mẫu |

### `meta.json`

| Khóa | Kiểu | Ý nghĩa |
|---|---|---|
| `schema_version` | int | Phiên bản hợp đồng, hiện là `1` |
| `mock` | bool | `true`: dữ liệu giả lập để dựng giao diện, không phải kết quả thuật toán |
| `run_id`, `scenario_id`, `scenario_name` | str | Mã lần chạy, mã và tên kịch bản |
| `seed` | int | Seed đã dùng |
| `duration_s`, `cpi_s` | float | Thời lượng kịch bản, độ dài một CPI (s) |
| `n_cpi`, `n_targets` | int | Số CPI, số mục tiêu |
| `carrier_hz`, `srs_period_s` | float | Tần số sóng mang (Hz), chu kỳ SRS (s) |
| `origin` | `{lat_deg, lon_deg}` | Lat/lon WGS84 của gốc ENU |
| `gnb_m`, `ues_m`, `antenna_axis` | `[x, y, z]`, list `[x, y, z]`, `[x, y, z]` | Vị trí gNB, các UE (m), trục dãy anten |
| `zones` | list `{id, name, polygon_m}` | Vùng cấm; `polygon_m` là đa giác khép kín `[[x, y], ...]` (m, ENU) |
| `alert_levels` | list str | Các mức cảnh báo theo thứ tự tăng dần |
| `warn_distance_m` | float | Ngoài vùng và cách vùng ≤ mức này thì `canh_bao` |
| `files` | `{tên: tệp}` | Các tệp bảng của lần chạy |

### `truth.json`

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `cpi` | int | Chỉ số CPI |
| `t` | float | Thời điểm (s), cuối CPI |
| `target_id` | int | Mã mục tiêu, đếm từ 0 |
| `x`, `y`, `z` | float | Vị trí ENU (m) |
| `vx`, `vy`, `vz` | float | Vận tốc ENU (m/s) |

### `detections.json` (`Detection`)

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `cpi` | int | Chỉ số CPI |
| `ue_id` | int | UE của cặp UE–gNB, theo thứ tự trong `meta.ues_m` |
| `r_bi` | float | Quãng đường hai trạm R1 + R2 (m), UE → mục tiêu → gNB |
| `rdot_bi` | float | Tốc độ thay đổi `r_bi` (m/s). Doppler `f_D = −rdot_bi / λ` |
| `theta` | float | Góc tới tại gNB (rad), trong [−π/2, π/2]; 0 là hướng vuông góc với dãy anten |
| `power_db` | float | Công suất đỉnh (dB) so với mức nhiễu nền trung bình của chính bản đồ Range-Doppler chứa phát hiện, sau tích lũy FFT: tức SNR của đỉnh |

### `tracks.json` (`Track`)

Track tồn tại ở CPI `k` khi và chỉ khi có dòng `(cpi = k, track_id)`; không có dòng là track chưa khởi tạo hoặc đã mất. Mock hiện có đủ dòng ở mọi CPI cho mọi track. Track xuất hiện muộn, mất giữa chừng và việc không dùng lại `track_id` đang chờ chốt ở #60.

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `track_id` | int | Mã track, giữ nguyên qua các CPI |
| `cpi` | int | Chỉ số CPI |
| `x`, `y`, `z` | float | Vị trí ước lượng ENU (m) |
| `vx`, `vy`, `vz` | float | Vận tốc ước lượng ENU (m/s) |

### `alerts.json` (`Alert`)

Mỗi track có một dòng ở mỗi CPI: đây là chuỗi trạng thái, không phải danh sách sự kiện. Bảng sự kiện "vào mức mới" thì lấy các dòng có `level` khác dòng trước của cùng `track_id`. Gần biên vùng, mức có thể nhảy qua lại vài CPI do sai số vị trí; giao diện cần chịu được điều này.

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `t` | float | Thời điểm (s), cuối CPI |
| `track_id` | int | Track được cảnh báo |
| `level` | str | `theo_doi`, `canh_bao` hoặc `khan` (trong vùng cấm) |

### `rd_raw.json`, `rd_svd.json`

Mảng các bản đồ, mỗi bản đồ ứng với một cặp (CPI, UE).

| Khóa | Kiểu | Ý nghĩa |
|---|---|---|
| `cpi`, `t`, `ue_id` | int, float, int | CPI, thời điểm giữa CPI (s), UE |
| `range_m` | list float, độ dài R | Trục quãng đường hai trạm (m) |
| `doppler_hz` | list float, độ dài M | Trục Doppler (Hz), từ `−prf/2` tới `prf/2` (không tính `prf/2`), `prf = 1 / srs_period_s` |
| `power_db` | list M × R | `power_db[i][j]` là công suất (dB) tại `doppler_hz[i]`, `range_m[j]`, so với mức nhiễu nền trung bình (công suất tuyến tính) của bản đồ: nền ≈ 0 dB |

Mỗi bản đồ 128 × 250 ô ở dạng JSON nặng khoảng 150 KB. Chỉ ghi vài CPI mẫu; ghi bản đồ ở mọi CPI (187 CPI × 2 UE) thì mỗi tệp lên khoảng 57 MB, khi đó cần định dạng nhị phân (#26).

## Mock run cho giao diện

```bash
uv run python -m airguard.io.mock                               # ghi vào results/mock/
uv run python -m airguard.io.mock --out frontend/public/data/mock
```

Tham số nằm trong [config/mock.yaml](../config/mock.yaml): 60 s, CPI 0,32 s (187 CPI), 2 UE, 2 mục tiêu. Mục tiêu 0 bay vào vùng cấm giả lập ở t ≈ 42,9 s và đi qua đủ ba mức cảnh báo; mục tiêu 1 luôn ở ngoài vùng. Bản đồ Range-Doppler có ở CPI 0, 93, 186. Tổng dung lượng khoảng 2 MB, trong đó `rd_raw.json` và `rd_svd.json` mỗi tệp khoảng 0,9 MB.

Mock dựng phát hiện từ hình học đúng tại giữa CPI cộng nhiễu Gauss (độ lệch chuẩn trong `mock.noise`); track là truth cuối CPI cộng nhiễu; mức cảnh báo tính từ chính các dòng `tracks.json` đã làm tròn, nên hai tệp không lệch nhau. Đỉnh mục tiêu trên bản đồ là đỉnh Gauss có độ lệch chuẩn `mock.rd.peak_width_bins` ô theo cả hai chiều.

Vùng cấm và gốc lat/lon trong mock là **tạm**, chờ #11 và #28. Không dùng mock để báo số liệu. Không commit thư mục kết quả (`results/` và `frontend/public/data/` đã nằm trong `.gitignore`). Lệnh ghi đè các tệp trong danh sách bảng nhưng không xóa tệp khác có sẵn trong thư mục: đổi tên bảng thì xóa thư mục cũ trước khi chạy.
