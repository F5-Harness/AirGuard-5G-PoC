# Kiểm thử

Tài liệu này nói test gì, viết test thế nào, và mỗi PR phải kiểm đến đâu trước khi merge vào `dev`. Áp dụng cho code do người hay AI agent viết. Quy trình nhánh và review: [CONTRIBUTING.md](../CONTRIBUTING.md).

## 1. Lệnh

| Lệnh | Không có `make` | Dùng khi |
|---|---|---|
| `make test` | `uv run pytest` | Mọi lúc |
| `uv run pytest tests/test_dsp_cfar.py -q` | | Chạy một file |
| `uv run pytest -m "not slow and not perf"` | | Chạy nhanh khi đang code |
| `uv run pytest -m "slow or perf"` | | Đổi thuật toán, trước PR phát hành |
| `make cov` | `uv run pytest --cov --cov-report=term-missing` | Xem dòng nào chưa có test |
| `make check` | `make lint`, `make test`, rồi `uv run python -m airguard --scenario S1 --seed 7` cho S1–S4 | Sửa pipeline hoặc `config/` |

## 2. Loại test

| Loại | Kiểm gì | Ví dụ | Ở đâu |
|---|---|---|---|
| Ca giải tích | Đầu vào có đáp án biết trước | Một mục tiêu ở khoảng cách R, vận tốc v → đỉnh Range-Doppler đúng ô; kênh đơn vị → SVD trả giá trị suy biến 1 | `tests/test_<mô-đun>_*.py` |
| Bất biến | Tính chất luôn đúng | Shape, dtype, năng lượng (Parseval), đối xứng, ma trận hiệp phương sai EKF đối xứng và xác định dương | như trên |
| Thống kê | Tỉ lệ đúng trong giới hạn | Nhiễu thuần → tỉ lệ báo động giả của CFAR gần Pfa đặt trước, trong khoảng tin cậy của phân phối nhị thức | như trên, đánh dấu `slow` nếu chạy quá 2 giây |
| Tích hợp | Mô-đun nối với nhau đúng giao diện | Đầu ra `dsp` đưa vào `tracker` không lỗi, đúng đơn vị | `tests/test_pipeline_*.py` |
| Hồi quy | Số liệu không đổi ngoài ý muốn | Pd, Pfa, RMSE của S1 với seed 7 so với baseline | `tests/baselines/*.json` (mục 6) |
| Kịch bản | Chạy được đầu–cuối | `python -m airguard --scenario S1..S4 --seed 7` thoát mã 0 | CI, `make check` |
| Hiệu năng | Thời gian mỗi CPI dưới `run.cpi_ms` | Đo trung vị nhiều lần chạy | đánh dấu `perf` |
| App | Trang Streamlit chạy không lỗi | `AppTest.from_file("app/streamlit_app.py").run()`, rồi `assert not at.exception` | `tests/test_app_*.py`, đầu file `pytest.importorskip("streamlit")` |

## 3. Viết test số

- **Tên:** file `tests/test_<mô-đun>_<chủ-đề>.py` (CODEOWNERS dựa vào tên này để gửi review), hàm `test_<cái-gì>_<điều-kiện>_<kết-quả>`.
- **Seed cố định:** `rng = np.random.default_rng(7)`, truyền `rng` vào hàm cần ngẫu nhiên. Không dùng `np.random.seed`, không phụ thuộc giờ thật hay thứ tự chạy test.
- **So sánh số thực:** `np.testing.assert_allclose(actual, expected, rtol=..., atol=...)`, không dùng `==`. Comment một dòng giải thích vì sao tolerance đó đúng: sai số lượng tử hóa của lưới FFT, sai số làm tròn, độ lệch Monte Carlo.
- **Test thống kê:** chọn số lần thử N đủ lớn để giới hạn chặt; kiểm trong khoảng, ví dụ `|p̂ − p| ≤ 3·sqrt(p(1−p)/N)`.
- **Đơn vị:** dữ liệu test ghi rõ đơn vị (`range_m = 1500.0`, `snr_db = 10.0`).
- **Nhanh:** test thường chạy dưới 1 giây. Chậm hơn 2 giây thì `@pytest.mark.slow`; đo thời gian thì `@pytest.mark.perf`. Dùng `pytest.mark.parametrize` thay vì vòng lặp trong một test.
- **Lỗi đã biết:** `@pytest.mark.xfail(reason="#<số issue>", strict=True)`. Không xóa test, không nới tolerance, không đổi seed để test xanh.

## 4. Mức rủi ro của PR

Tác giả chọn mức trong template PR; người duyệt sửa nếu thấy sai. PR chạm nhiều loại thì lấy mức cao nhất.

| Mức | Khi nào | Tác giả phải chạy | Người duyệt |
|---|---|---|---|
| **D** – tài liệu | Chỉ `*.md`, `docs/` | Kiểm link tương đối | Đọc nội dung, đối chiếu code |
| **T** – test | Chỉ `tests/` | Test mới chạy 3 lần đều xanh; mutation check (mục 5) | Test có kiểm đúng điều cần kiểm không |
| **M** – một mô-đun | Bên trong một mô-đun `src/airguard/<mô-đun>/`, `app/` hoặc `frontend/`, không đổi giao diện công khai | `make lint`, `make test`; `frontend/` thì `npm run lint`, `npm test`, `npm run build`; có test cho phần đổi | Chủ mô-đun: đọc code và test |
| **X** – liên mô-đun | Đổi giao diện giữa mô-đun, `io/` (schema, config), `config/`, `pyproject.toml`, `uv.lock`, thư viện trong `frontend/package.json`, `.github/`, `Dockerfile`, hoặc đổi số liệu đầu ra | Như M, thêm `make check`; số liệu đổi thì bảng trước/sau (mục 5) | Chạy lại "Cách kiểm tra" trên máy mình; báo chủ các mô-đun bị ảnh hưởng |

**Cờ U** (cộng thêm vào mức): đổi điều người xem app thấy (bố cục, nhãn, biểu đồ, bản đồ, mức cảnh báo hiển thị). PR gắn nhãn `UX`, điền "Phiếu UX" trong template và có ảnh chụp trước/sau đính kèm trong mô tả PR (không commit ảnh vào repo). **Người** duyệt UX trên bản chạy thật, không chỉ xem ảnh: Thạch duyệt; PR có commit của Thạch thì Khuyên, Dương hoặc Lan Anh, miễn là người đó không có commit trong PR. Người duyệt comment `UX: Duyệt` hoặc `UX: Yêu cầu sửa` kèm lý do. Đổi giao diện sau khi đã duyệt thì duyệt lại.

**Không tự QA:** PR tính năng hoặc sửa lỗi cần một phiên agent hoặc một người khác với phiên viết code đối chiếu với docs và issue, rồi ghi vào comment PR: commit đã kiểm, yêu cầu nào đạt, yêu cầu nào không, lệnh đã chạy.

## 5. Bằng chứng trong PR

**Tự kiểm tra** (mục "Tự kiểm tra" của template): commit đã kiểm, lệnh, kết quả bằng số.

```
Commit a1b2c3d (đã merge origin/dev @ e4f5a6b)
make lint   → pass
make test   → 48 passed, 0 failed, 1 xfailed (#21)
make check  → S1–S4 thoát mã 0
```

**Bảng trước/sau** khi thuật toán đổi số liệu. Cùng kịch bản, cùng seed, cùng số lần chạy:

| Kịch bản | Chỉ số | `dev` (e4f5a6b) | PR (a1b2c3d) | Chênh |
|---|---|---|---|---|
| S1, seed 7, 100 lần | Pd | 0.91 | 0.94 | +0.03 |
| S1, seed 7, 100 lần | RMSE vị trí (m) | 12.4 | 11.8 | −0.6 |
| S1 | Thời gian mỗi CPI (ms, trung vị) | 210 | 235 | +25 |

Số kém đi cũng ghi, kèm lý do chấp nhận hoặc issue theo dõi.

**Mutation check** cho test mới hoặc test sửa lỗi: tạm bỏ phần code mà test kiểm (hoặc đổi dấu, đổi ngưỡng), chạy lại, test phải đỏ. Ghi một dòng vào PR: "Bỏ dòng X ở `dsp/cfar.py:42` → `test_cfar_noise_only_pfa` đỏ". Không commit bản đã phá.

## 6. Baseline hồi quy

- Lưu ở `tests/baselines/<mô-đun>_<chủ-đề>.json`, nhỏ (vài KB), gồm: kịch bản, seed, số lần chạy, commit tạo ra, các chỉ số và tolerance.
- Test hồi quy đọc baseline, chạy lại đúng cấu hình, so bằng `assert_allclose` với tolerance trong file.
- Chỉ cập nhật baseline khi thay đổi số liệu là **có chủ đích**. PR cập nhật baseline phải có bảng trước/sau và lý do; người duyệt kiểm hai thứ này trước khi duyệt.
- Không lưu dữ liệu thô (`.npy`, `.mat`) làm baseline.

## 7. CI

| Job | Khi nào | Làm gì |
|---|---|---|
| `lint` | Mọi PR, push lên `dev`, `main` | `make lint`: ruff, định dạng, tệp lớn, YAML, khóa bí mật |
| `test` | như trên | `make cov` (mọi test, kèm độ phủ), rồi chạy S1–S4 với seed 7 |
| `pr-title` | Mọi PR | Tiêu đề đúng Conventional Commits |
| `source-branch` | PR vào `main` | Chỉ nhận PR từ `dev` hoặc `hotfix/*` |
| `close-issues` | Push lên `dev` | Đóng issue ghi `Closes #`/`Fixes #` trong commit (squash commit chứa mô tả PR) |

Test `slow` và `perf` hiện vẫn chạy trong `test`. Khi chúng làm CI chậm quá 3 phút, DevOps tách sang workflow riêng chạy theo lịch hoặc bằng tay (#5, #6).

## 8. Kiểm tra trước khi phát hành

Trước PR phát hành `dev` → `main` (CONTRIBUTING mục 5): CI xanh trên `dev`; `make check`; `uv run pytest -m "slow or perf"`; bảng số liệu S1–S4 so với bản phát hành trước; thử app theo một charter test khám phá (skill `exploratory-test-charter`), mỗi lỗi một issue. Kết luận go/no-go ghi trong PR phát hành.
