# Quy trình làm việc

Mục tiêu: `main` lúc nào cũng chạy được, và không ai phải sửa lỗi kiểu "máy em chạy được".

## 1. Lần đầu

```bash
make setup    # cài Python 3.11, thư viện theo uv.lock và hook pre-commit
make test
```

## 2. Mỗi việc

1. **Issue trước.** Mỗi việc có một issue gắn nhãn mô-đun (`module:dsp`, `module:tracker`...) và milestone của sprint.
2. **Tạo nhánh từ `main` mới nhất**, đặt tên `feat/<số-issue>-<tên-ngắn>`:
   ```bash
   git switch main && git pull
   git switch -c feat/12-cfar-2d
   ```
   Sửa lỗi dùng `fix/<số-issue>-<tên>`; tài liệu dùng `docs/...`; hạ tầng dùng `chore/...`.
3. **Nhánh sống không quá 1 ngày.** Việc lớn thì chia thành nhiều PR nhỏ. Code chưa xong có thể merge sau một cờ trong config, miễn `main` vẫn chạy.
4. **Commit thường xuyên.** Hook pre-commit tự chạy ruff và chặn tệp lớn hơn 1 MB. Nếu hook sửa tệp, chạy `git add` lại rồi commit tiếp.
5. **Trước khi mở PR**, chạy `make lint` và `make test`.
6. **Mở PR** vào `main`, ghi `Closes #<số-issue>` trong mô tả. GitHub tự gửi yêu cầu review cho chủ mô-đun theo [CODEOWNERS](.github/CODEOWNERS).
7. **Merge** khi có đủ: 1 người duyệt, CI xanh (`lint` và `test`), nhánh đã cập nhật theo `main` và mọi bình luận đã được xử lý. Repo chỉ cho phép **squash merge**; nhánh tự xóa sau khi merge.

Không ai push thẳng lên `main` được, kể cả admin.

## 3. Thư viện

```bash
uv add <gói>                # thư viện cho code trong src/
uv add --group app <gói>    # chỉ dùng cho app Streamlit
uv add --dev <gói>          # công cụ phát triển, kiểm thử
```

Lệnh nào cũng cập nhật `pyproject.toml` và `uv.lock`, và **phải commit cả hai tệp**. CI chạy `uv sync --locked`, nên sẽ báo lỗi nếu hai tệp không khớp nhau.

## 4. Kiểm thử

- Đặt test trong `tests/` với tên `test_<mô-đun>_<chủ-đề>.py`, ví dụ `tests/test_dsp_cfar.py`. Đặt tên như vậy để CODEOWNERS biết ai duyệt test của mô-đun nào.
- Dùng seed cố định (`numpy.random.default_rng(seed)`) để test cho cùng kết quả mỗi lần chạy.
- Test chạy lâu thì đánh dấu `@pytest.mark.slow`; test đo hiệu năng thì đánh dấu `@pytest.mark.perf`.

## 5. Dữ liệu và bí mật

- `results/` không được commit. Dữ liệu sinh ra từ code thì sinh lại, không lưu vào repo.
- Không commit `.npy`, `.mat`, `.h5`, `.pkl`... (đã có trong `.gitignore`). Baseline nhỏ cho kiểm thử hồi quy thì lưu dạng JSON trong `tests/`.
- Không đưa khóa API hay mật khẩu vào code. Dùng biến môi trường hoặc `.streamlit/secrets.toml` (đã có trong `.gitignore`). GitHub sẽ chặn push nếu phát hiện bí mật.

## 6. Phát hành

Cuối mỗi sprint, DevOps gắn tag `v0.1`, `v0.2`... trên `main` kèm ghi chú phát hành. Bản nộp cuối cùng được gắn tag `v1.0`.
