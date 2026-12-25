# AirGuard 5G PoC

PoC phát hiện và theo dõi mục tiêu bay bằng tín hiệu 5G, cảnh báo khi mục tiêu đi vào vùng cấm quanh sân bay Tân Sơn Nhất.

Pipeline: `channel` (sinh kênh H[k, m]) → `dsp` (SVD, Range-Doppler, CFAR) → `tracker` (Gauss-Newton, EKF, Hungarian) → `geofence` (vùng cấm, mức cảnh báo) → `app` (Streamlit).

## Bắt đầu nhanh

Cần cài [uv](https://docs.astral.sh/uv/getting-started/installation/) và `make`. uv tự tải Python 3.11 nên không cần cài Python riêng.

```bash
git clone https://github.com/F5-Harness/AirGuard-5G-PoC.git
cd AirGuard-5G-PoC
git switch dev    # làm việc trên dev; main chỉ nhận bản phát hành
make setup        # cài Python 3.11, thư viện theo uv.lock và git hook pre-commit
make test         # chạy pytest
make run          # chạy pipeline với kịch bản S1, seed 7
make app          # mở giao diện Streamlit tại http://localhost:8501
```

| Lệnh | Việc nó làm | Lệnh tương đương nếu không có `make` |
|---|---|---|
| `make setup` | Cài môi trường và hook pre-commit | `uv sync --all-groups` rồi `uv run pre-commit install` |
| `make test` | Chạy kiểm thử | `uv run pytest` |
| `make cov` | Kiểm thử kèm báo cáo độ phủ | `uv run pytest --cov --cov-report=term-missing` |
| `make lint` | Chạy toàn bộ kiểm tra như CI (ruff, tệp lớn, YAML...) | `uv run pre-commit run --all-files` |
| `make check` | Trước khi mở PR sửa pipeline hay config: lint, test, chạy S1–S4 | Ba lệnh trên, rồi `uv run python -m airguard --scenario S1 --seed 7` cho từng S1..S4 |
| `make fmt` | Tự sửa lỗi lint và định dạng code | `uv run ruff check --fix .` rồi `uv run ruff format .` |
| `make run SCENARIO=S2 SEED=1` | Chạy một kịch bản | `uv run python -m airguard --scenario S2 --seed 1` |
| `make mock` | Sinh mock run cho giao diện vào `results/mock/` ([docs/data-contract.md](docs/data-contract.md)) | `uv run python -m airguard.io.mock` |
| `make app` | Chạy Streamlit | `uv run --group app streamlit run app/streamlit_app.py` |

**Windows:** cài `make` bằng `winget install ezwinports.make` (mở lại terminal sau khi cài), hoặc dùng cột lệnh tương đương ở trên. Nên chạy lệnh trong Git Bash.

## Cấu trúc repo

```
src/airguard/
├── channel/    bộ sinh kênh H[k, m]             @pd-phuc
├── dsp/        SVD, Range-Doppler, CFAR         @PasserineVKK
├── tracker/    Gauss-Newton, EKF, Hungarian     @PasserineVKK
├── geofence/   vùng cấm, mức cảnh báo           @NgoHoangThaiDuong
├── io/         schema, đọc ghi dữ liệu, config  @ThachTheStone
└── eval/       chỉ số, runner Monte Carlo       @ThachTheStone
app/            giao diện Streamlit              @NgoHoangThaiDuong
config/         base.yaml + scenarios/S1..S4.yaml
data/geo/       GeoJSON vùng cấm Tân Sơn Nhất    @NgoHoangThaiDuong
tests/          pytest, đặt tên test_<mô-đun>_<chủ đề>.py
results/        kết quả chạy, không commit (đã có trong .gitignore)
```

Bảng phân công đầy đủ nằm trong [.github/CODEOWNERS](.github/CODEOWNERS). Khi bạn mở PR, GitHub tự gửi yêu cầu review cho chủ mô-đun.

## Cấu hình

`config/base.yaml` chứa tham số chung. Mỗi kịch bản trong `config/scenarios/` chỉ ghi lại những khóa khác với base. Trong code, đọc cấu hình bằng:

```python
from airguard.io.config import load_scenario

cfg = load_scenario("S1")  # base.yaml đã được gộp với scenarios/S1.yaml
```

## Hợp đồng dữ liệu

Kiểu dữ liệu nằm trong [src/airguard/types.py](src/airguard/types.py), nối các bước bằng `airguard.pipeline.run(cfg)`. Đơn vị SI, tọa độ ENU (m) gốc dưới gNB.

- `simulate(cfg, rng, t_start)` → kênh `H` phức, shape `(U, N, K, M)`: UE, anten gNB, tone SRS, lần SRS trong một CPI.
- `detect(H, cfg, cpi)` → `list[Detection(cpi, ue_id, r_bi, rdot_bi, theta, power_db)]`: `r_bi` = R1 + R2 (m), `rdot_bi` (m/s), `theta` góc tới (rad), `power_db` (dB so với nền nhiễu của bản đồ Range-Doppler); đo trên cả CPI, tham chiếu giữa CPI.
- `track(detections, cfg)` → `list[Track(track_id, cpi, x, y, z, vx, vy, vz)]`: vị trí (m) và vận tốc (m/s) ENU.
- `assess(tracks, cfg)` → `list[Alert(cpi, t, track_id, level, zone_id, distance_m)]`: mỗi trạng thái track một `Alert`; `t` (s) là cuối CPI, `level` ∈ `theo_doi`, `canh_bao`, `khan`, `distance_m` (m) tới vùng `zone_id` quyết định mức, bằng 0 khi hình chiếu ngang nằm trong vùng. Mức do geofence quyết định, không suy ra từ `distance_m` (chi tiết: [docs/data-contract.md](docs/data-contract.md)).
- Bước nào chưa có hàm thật thì lấy hàm giả trong [src/airguard/stubs.py](src/airguard/stubs.py). Có hàm thật cùng chữ ký thì đổi dòng import trong `pipeline.py`.

## Quy trình làm việc

Đọc [CONTRIBUTING.md](CONTRIBUTING.md); checklist mỗi phiên ở [AGENTS.md](AGENTS.md), cách kiểm thử ở [docs/TESTING.md](docs/TESTING.md). Tóm tắt:

1. Mỗi việc có một issue. Lấy `dev` mới nhất (`git switch dev && git pull --ff-only origin dev`), tạo nhánh `feat/<số-issue>-<tên-ngắn>` và merge trong vòng 1 ngày.
2. Mở PR vào `dev`, tiêu đề dạng `feat(dsp): ...`. Cần 1 người khác duyệt và CI xanh mới merge được; PR vào `dev` dùng squash merge.
3. Cuối mỗi sprint, DevOps phát hành `dev` → `main` và gắn tag `v0.N`. `main` là bản để demo và nộp.
4. Không push thẳng lên `dev` hay `main`. Không commit dữ liệu nặng hay khóa API.

Tài liệu khác: [docs/README.md](docs/README.md).

## Giấy phép

[MIT](LICENSE)
