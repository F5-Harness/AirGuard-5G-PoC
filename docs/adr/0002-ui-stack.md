# Giao diện dùng front-end riêng (React + deck.gl)

* Status: Accepted
* Date: 2026-12-24
* Issue: #21. Người quyết: V2 và Tech Lead.

## Context and Problem Statement

Giao diện AirGuard có ba màn: Giám sát, Phân tích tín hiệu, Phát lại. Màn Giám sát đặt bản đồ toàn màn hình, các bảng nổi phía trên cho 1–3 mục tiêu UAV di chuyển (theo Đề cương mục 6.1), cần phát lại mượt từng CPI và phải nhận ra cảnh báo ngay. `app/streamlit_app.py` hiện chỉ là khung hiển thị cấu hình kịch bản.

Dùng Streamlit tùy biến hay viết front-end riêng?

## Decision Drivers

* Bám được wireframe: bảng nổi trên bản đồ, chọn mục tiêu đồng bộ giữa bản đồ và danh sách.
* Phát lại có animation mượt.
* Bản đồ có khả năng hiển thị 3D.
* Chất lượng hình ảnh cho video demo và hồ sơ dự thi.
* Số ngày công và rủi ro trễ Sprint 1.

## Considered Options

* (a) Streamlit + theme + CSS + PyDeck/Plotly.
* (b) Front-end riêng React + deck.gl, đọc dữ liệu đã chạy sẵn.

So sánh dưới đây dựa trên đặc tính đã biết của hai công cụ. Nhóm **chưa làm thử song song** và chưa đo số ngày công.

| Tiêu chí | (a) Streamlit | (b) React |
|---|---|---|
| Bám wireframe | Bố cục theo cột; bảng nổi phải ép bằng CSS, dễ vỡ khi nâng phiên bản | Tự do bố cục |
| Phát lại | Mỗi thay đổi chạy lại script, khó mượt | Vẽ lại phía trình duyệt |
| Bản đồ 3D | Được, qua PyDeck | Được, qua deck.gl |
| Công sức | Ít; chỉ cần Python | Nhiều hơn; thêm Node, npm và bước xuất dữ liệu |
| Rủi ro tiến độ | Thấp | Cao hơn |
| Triển khai | Streamlit Community Cloud (#7) | Không chạy trên Streamlit Cloud |

## Decision Outcome

Chọn (b). Issue #21 đặt mặc định là (a) trừ khi có lý do rõ; lý do ở đây là màn Giám sát và Phát lại cần bố cục nổi trên bản đồ và animation mà Streamlit làm khó và kém bền. Đổi lại, nhóm chấp nhận tốn công hơn.

Phạm vi quyết định:

* Mã front-end nằm trong `frontend/`: React, Vite, TypeScript, Tailwind CSS, Zustand, Zod, deck.gl, MapLibre, Vitest.
* Không có API server. Python xuất JSON đã tính sẵn vào `frontend/public/data/` (sinh ra, không commit); trình duyệt đọc và kiểm tra bằng Zod.
* Mức cảnh báo, khoảng cách tới vùng cấm, ngưỡng và vùng cấm do Python và `config/` quyết định; front-end chỉ hiển thị.
* `app/` (Streamlit) được giữ nguyên, chưa xóa.

### Điều kiện khi chấp nhận (Tech Lead, 24/12)

1. Hợp đồng dữ liệu do `io` giữ: tệp, cột, đơn vị theo `docs/data-contract.md`; Zod schema bám đúng tài liệu này. Đổi cột thì sửa `types.py`, tài liệu và `schema_version` trong cùng một PR.
2. CI cho `frontend/` (lint, test, build) do DevOps thêm (#57); trước đó PR chạm `frontend/` ghi kết quả chạy tay vào mô tả PR.
3. Triển khai dự phòng (#7) dùng GitHub Pages thay Streamlit Community Cloud: front-end chỉ là file tĩnh cộng JSON tính sẵn.
4. Mốc cắt 27/12: cuối ngày 27/12 mà màn Giám sát chưa chạy được trên mock run (#56) thì quay về (a) Streamlit cho bản nộp; `app/` giữ nguyên tới lúc đó.

### Positive Consequences

* Dựng được giao diện theo wireframe.
* Front-end phát triển được bằng fixture JSON, không phải chờ thuật toán hay #17.
* Demo chỉ cần file tĩnh, không cần server Python lúc chạy.

### Negative Consequences

* Repo có hai giao diện và hai bộ công cụ (uv và npm) cho tới khi quyết định bỏ `app/`.
* CI chưa kiểm tra `frontend/`. Cần thêm job (DevOps); trước đó, kết quả lint, test, build chạy tay phải ghi vào PR.
* Python ghi thẳng JSON theo `docs/data-contract.md` (#17); Parquet chỉ dùng để lưu lần chạy ở #26, sau đó xuất JSON theo cùng hợp đồng.
* Dữ liệu là bản ghi sẵn từ Python, không có chế độ chạy lại mô phỏng trực tiếp tham số mới trên trình duyệt.
* `make app` vẫn chạy Streamlit. Tiêu chí của #29 (`make app` hiển thị mock run) cần sửa `Makefile` hoặc sửa tiêu chí.
* Việc `.streamlit/config.toml` trong #27 được thay bằng token trong `frontend/`.

## Việc còn mở (DevOps)

* Triển khai dự phòng: đổi #7 và `CONTRIBUTING.md` sang GitHub Pages (DevOps) cho khớp điều kiện 3; lưu ý tại Kickoff 22/12 (Discussion #44 Slide 14) nhóm đã cắt yêu cầu triển khai cloud mặc định, trước mắt demo chạy cục bộ trên máy.
* CODEOWNERS cho `frontend/`, job CI, lệnh `make`.
