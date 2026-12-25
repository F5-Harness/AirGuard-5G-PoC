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
| `schema_version` | int | Phiên bản hợp đồng, hiện là `2` (xem [Lịch sử phiên bản](#lịch-sử-phiên-bản)) |
| `mock` | bool | `true`: dữ liệu giả lập để dựng giao diện, không phải kết quả thuật toán |
| `run_id`, `scenario_id`, `scenario_name` | str | Mã lần chạy, mã và tên kịch bản |
| `seed` | int | Seed đã dùng |
| `duration_s`, `cpi_s` | float | Thời lượng kịch bản, độ dài một CPI (s) |
| `n_cpi`, `n_targets` | int | Số CPI, số mục tiêu trong `truth.json` |
| `carrier_hz`, `srs_period_s` | float | Tần số sóng mang (Hz), chu kỳ SRS (s) |
| `origin` | `{lat_deg, lon_deg}` | Lat/lon WGS84 của gốc ENU |
| `gnb_m`, `ues_m`, `antenna_axis` | `[x, y, z]`, list `[x, y, z]`, `[x, y, z]` | Vị trí gNB, các UE (m), trục dãy anten |
| `zones` | list `{id, name, polygon_m, kind?}` | Vùng cấm, ít nhất một vùng; `polygon_m` là đa giác khép kín `[[x, y], ...]` (m, ENU). `kind` tùy chọn: `no_fly` (vùng cấm bay) hoặc `corridor` (hành lang cất hạ cánh, khối 3D); không có `kind` là vùng một lớp như mock. Tham số 3D của hành lang (trần, mặt dốc) do geofence thêm vào hợp đồng khi làm logic cảnh báo 3D |
| `alert_levels` | list str | Các mức cảnh báo theo thứ tự tăng dần |
| `warn_distance_m` | float | Với vùng một lớp: ngoài vùng và cách vùng ≤ mức này thì `canh_bao` |
| `files` | `{tên: tệp}` | Các tệp bảng của lần chạy |

### `truth.json`

Có dòng cho mọi mục tiêu ở mọi CPI, kể cả lúc mục tiêu chưa được phát hiện hoặc đang mất dấu. Không có cột nối mục tiêu với track: ghép track với truth là việc của `eval`.

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `cpi` | int | Chỉ số CPI |
| `t` | float | Thời điểm (s), cuối CPI |
| `target_id` | int | Mã mục tiêu, đếm từ 0 |
| `x`, `y`, `z` | float | Vị trí ENU (m) |
| `vx`, `vy`, `vz` | float | Vận tốc ENU (m/s) |

### `detections.json` (`Detection`)

Chỉ có dòng khi mục tiêu được phát hiện. Một CPI có thể không có phát hiện nào.

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `cpi` | int | Chỉ số CPI |
| `ue_id` | int | UE của cặp UE–gNB, theo thứ tự trong `meta.ues_m` |
| `r_bi` | float | Quãng đường hai trạm R1 + R2 (m), UE → mục tiêu → gNB |
| `rdot_bi` | float | Tốc độ thay đổi `r_bi` (m/s). Doppler `f_D = −rdot_bi / λ` |
| `theta` | float | Góc tới tại gNB (rad), trong [−π/2, π/2]; 0 là hướng vuông góc với dãy anten |
| `power_db` | float | Công suất đỉnh (dB) so với mức nhiễu nền trung bình của chính bản đồ Range-Doppler chứa phát hiện, sau tích lũy FFT: tức SNR của đỉnh |

### `tracks.json` (`Track`)

Vòng đời track (#60):

- Track tồn tại ở CPI `k` khi và chỉ khi có dòng `(cpi = k, track_id)`. Không có dòng nghĩa là track chưa khởi tạo hoặc đã mất.
- Các CPI của một `track_id` liền nhau. Track đã mất thì không quay lại: bắt lại cùng mục tiêu thì có `track_id` mới.
- `track_id` không dùng lại trong một lần chạy.
- Giao diện chỉ vẽ vị trí hiện tại của track có dòng ở CPI đang xem. Không tự nối hai track thành một quỹ đạo.

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `track_id` | int | Mã track, đếm từ 0, giữ nguyên suốt đời track, không dùng lại |
| `cpi` | int | Chỉ số CPI |
| `x`, `y`, `z` | float | Vị trí ước lượng ENU (m) |
| `vx`, `vy`, `vz` | float | Vận tốc ước lượng ENU (m/s) |

### `alerts.json` (`Alert`)

Mỗi dòng của `tracks.json` có đúng một dòng ở đây, cùng `(cpi, track_id)`, và không có dòng nào khác: đây là chuỗi trạng thái, không phải danh sách sự kiện. Bảng sự kiện "vào mức mới" thì lấy các dòng có `level` khác dòng trước của cùng `track_id`; dòng đầu của một track mới cũng là một sự kiện. Gần biên vùng, mức có thể nhảy qua lại vài CPI do sai số vị trí; giao diện cần chịu được điều này.

`zone_id` là vùng quyết định `level`: vùng cho mức cao nhất; bằng mức thì vùng gần hơn; vẫn bằng thì vùng đứng trước trong `meta.zones`. `distance_m` là khoảng cách tới đúng vùng đó, nên `level`, `zone_id` và `distance_m` của một dòng luôn nói về cùng một vùng. Với một vùng, hoặc khi mọi vùng dùng chung ngưỡng cảnh báo và không có trễ chuyển mức, vùng này cũng là vùng gần nhất.

`level` không suy ra từ `distance_m`. `distance_m = 0` chỉ nói hình chiếu ngang của track nằm trong đa giác `zone_id`; mức do geofence quyết định theo vùng hai lớp. Ví dụ ở trong vùng cấm bay nhưng ngoài hành lang thì `canh_bao`, ở trên trần của hành lang 3D thì có thể chỉ là `theo_doi` (#61). Ngược lại, `khan` có thể đi kèm `distance_m > 0`: geofence có thể giữ mức `khan` một lúc sau khi track ra khỏi vùng, để mức không nhảy ở biên; khi đó `zone_id` là vùng đang giữ mức. `Alert` chỉ kiểm `distance_m` hữu hạn và ≥ 0. Giao diện hiển thị `level` và `distance_m` như Python ghi, không tự tính lại.

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `cpi` | int | Chỉ số CPI, cùng dòng track được đánh giá |
| `t` | float | Thời điểm (s), cuối CPI: `(cpi + 1) * meta.cpi_s` |
| `track_id` | int | Track được cảnh báo |
| `level` | str | `theo_doi`, `canh_bao` hoặc `khan`, do geofence quyết định (xem trên) |
| `zone_id` | str | `id` trong `meta.zones` của vùng quyết định `level` (xem trên) |
| `distance_m` | float | Khoảng cách ngang (m) từ track tới đa giác `zone_id`, ≥ 0; bằng 0 khi hình chiếu ngang nằm trong đa giác |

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

Tham số nằm trong [config/mock.yaml](../config/mock.yaml): 60 s, CPI 0,32 s (187 CPI), 2 UE, 3 mục tiêu, 4 track:

| Track | Mục tiêu | Có track | Cảnh báo |
|---|---|---|---|
| 0 | 0 | cả lần chạy | bay vào vùng ở t ≈ 42,9 s, có đủ ba mức |
| 1 | 1 | cả lần chạy | luôn `theo_doi` |
| 2 | 2 | 10–30 s (CPI 31–93): xuất hiện muộn | `theo_doi` |
| 3 | 2 | 33–60 s (CPI 103–186): bắt lại sau 3 s mất dấu, `track_id` mới | `canh_bao` từ t ≈ 35,7 s |

Mục tiêu thấy được lúc nào thì ghi ở `scenario.targets[].visible_s`. Ngoài lúc đó, mục tiêu không có detection, track, alert hay đỉnh trên bản đồ RD, nhưng vẫn có truth. Bản đồ Range-Doppler có ở CPI 0, 93, 186; ở CPI 0 chưa có đỉnh của mục tiêu 2. Tổng dung lượng khoảng 2,1 MB, trong đó `rd_raw.json` và `rd_svd.json` mỗi tệp khoảng 0,9 MB.

Mock dựng phát hiện từ hình học đúng tại giữa CPI cộng nhiễu Gauss (độ lệch chuẩn trong `mock.noise`); track là truth cuối CPI cộng nhiễu; `distance_m` tính từ chính các dòng `tracks.json` đã làm tròn rồi làm tròn tiếp, và `level` tính từ `distance_m` đó, nên `alerts.json` khớp `tracks.json` và khớp chính nó. Mock dùng vùng một lớp (không có `kind`) và không có trễ chuyển mức: `khan` khi và chỉ khi `distance_m = 0`. Đỉnh mục tiêu trên bản đồ là đỉnh Gauss có độ lệch chuẩn `mock.rd.peak_width_bins` ô theo cả hai chiều.

Vùng cấm và gốc lat/lon trong mock là **tạm**, chờ #11 và #28. Không dùng mock để báo số liệu. Không commit thư mục kết quả (`results/` và `frontend/public/data/` đã nằm trong `.gitignore`). Lệnh ghi đè các tệp trong danh sách bảng nhưng không xóa tệp khác có sẵn trong thư mục: đổi tên bảng thì xóa thư mục cũ trước khi chạy.

## Lịch sử phiên bản

| `schema_version` | Thay đổi |
|---|---|
| 1 | Bản đầu (#17) |
| 2 | #60: `Alert` thêm `cpi`, `zone_id`, `distance_m`; quy ước vòng đời track; detection, track, alert chỉ có khi mục tiêu được phát hiện. Đọc v1 thì ghép alert với track bằng `t`; v2 ghép bằng `(cpi, track_id)`. #61: `level` không ràng buộc theo `distance_m` (vùng hai lớp); `meta.zones[].kind` tùy chọn |
