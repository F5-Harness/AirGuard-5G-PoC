# AirGuard 5G PoC

PoC phát hiện và theo dõi mục tiêu bay bằng tín hiệu 5G, cảnh báo khi mục tiêu đi vào vùng cấm quanh sân bay Tân Sơn Nhất.

Pipeline: `channel` (sinh kênh H[k, m]) → `dsp` (SVD, Range-Doppler, CFAR) → `tracker` (Gauss-Newton, EKF, Hungarian) → `geofence` (vùng cấm, mức cảnh báo) → `app` (Streamlit).

## Bắt đầu nhanh

Cần cài [uv](https://docs.astral.sh/uv/getting-started/installation/) và `make`. uv tự tải Python 3.11 nên không cần cài Python riêng.

```bash
git clone https://github.com/F5-Harness/AirGuard-5G-PoC.git
cd AirGuard-5G-PoC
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
| `make fmt` | Tự sửa lỗi lint và định dạng code | `uv run ruff check --fix .` rồi `uv run ruff format .` |
| `make run SCENARIO=S2 SEED=1` | Chạy một kịch bản | `uv run python -m airguard --scenario S2 --seed 1` |
| `make app` | Chạy Streamlit | `uv run --group app streamlit run app/streamlit_app.py` |

**Windows:** cài `make` bằng `winget install ezwinports.make` (mở lại terminal sau khi cài), hoặc dùng cột lệnh tương đương ở trên. Nên chạy lệnh trong Git Bash.

## Cấu trúc repo

```
src/airguard/
├── channel/    bộ sinh kênh H[k, m]             V1 (chưa chốt)
├── dsp/        SVD, Range-Doppler, CFAR         @PasserineVKK
├── tracker/    Gauss-Newton, EKF, Hungarian     @PasserineVKK
├── geofence/   vùng cấm, mức cảnh báo           @pd-phuc
├── io/         schema, đọc ghi dữ liệu, config  @ThachTheStone
└── eval/       chỉ số, runner Monte Carlo       @ThachTheStone
app/            giao diện Streamlit              @pd-phuc
config/         base.yaml + scenarios/S1..S4.yaml
data/geo/       GeoJSON vùng cấm Tân Sơn Nhất    @pd-phuc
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

## Quy trình làm việc

Đọc [CONTRIBUTING.md](CONTRIBUTING.md). Tóm tắt:

1. Mỗi việc có một issue. Tạo nhánh `feat/<số-issue>-<tên-ngắn>` từ `main` và merge trong vòng 1 ngày.
2. Mở PR. Cần 1 người duyệt và CI xanh mới merge được; repo chỉ cho phép squash merge.
3. Không push thẳng lên `main`. Không commit dữ liệu nặng hay khóa API.

## Giấy phép

[MIT](LICENSE)
