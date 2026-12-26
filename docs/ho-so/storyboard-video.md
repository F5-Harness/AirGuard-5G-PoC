# Storyboard video demo

**Trạng thái:** bản nháp, chờ Tech Lead và V2 duyệt (#22). Quay ngày 30/12 (#36).

Tổng thời lượng: **2 phút 40 giây**, 8 cảnh (đề án của BTC, mục 6.1: 2–3 phút, giải thích vấn đề, giải pháp, phần đóng góp của đội và nội dung đã kiểm thử). Màn hình theo wireframe: [Giám sát](../ux/01-giam-sat.png), [Tín hiệu](../ux/02-phan-tich-tin-hieu.png), [Phát lại](../ux/03-phat-lai.png).

## Tóm tắt

| Cảnh | Thời gian | Thời lượng | Nội dung | Hình |
|---|---|---|---|---|
| 1 | 0:00–0:15 | 15 s | Vấn đề | Hình tự làm |
| 2 | 0:15–0:35 | 20 s | Ý tưởng | Sơ đồ hình học 2 UE, UAV, gNB |
| 3 | 0:35–0:55 | 20 s | Bật/tắt SVD | Màn Tín hiệu |
| 4 | 0:55–1:15 | 20 s | Phát hiện và theo dõi | Màn Giám sát, mức Theo dõi |
| 5 | 1:15–1:30 | 15 s | UAV vào vùng cấm bay | Màn Giám sát, mức Cảnh báo |
| 6 | 1:30–1:55 | 25 s | UAV vào hành lang cất hạ cánh | Màn Giám sát, mức Khẩn |
| 7 | 1:55–2:15 | 20 s | Số liệu | Bảng số liệu |
| 8 | 2:15–2:40 | 25 s | Đóng góp của đội, giới hạn và bước tiếp theo | Khung chữ, tên đội |

## Lời thoại nháp

### Cảnh 1. Vấn đề

- **Hình:** bản đồ tự vẽ khu vực quanh sân bay, một UAV nhỏ bay tới.
- **Lời:** "Một chiếc UAV nhỏ bay lạc vào khu vực sân bay có thể đe dọa máy bay đang cất, hạ cánh. Nhưng UAV nhỏ và bay thấp nên rất khó phát hiện sớm."

### Cảnh 2. Ý tưởng

- **Hình:** hai thiết bị phát cố định, UAV và trạm gốc 5G; đường tín hiệu phản xạ từ UAV hiện dần.
- **Lời:** "AirGuard thử một cách khác: tận dụng chính tín hiệu 5G. Tín hiệu từ hai thiết bị phát cố định phản xạ qua UAV rồi tới trạm gốc. Từ phần phản xạ đó, hệ thống ước lượng UAV ở đâu và bay hướng nào."

### Cảnh 3. Bật/tắt SVD

- **Hình:** màn Tín hiệu; để tắt SVD khoảng 5 giây, rồi bấm bật; khoanh mục tiêu vừa lộ ra.
- **Lời:** "Khó nhất là phản xạ từ nhà cửa mạnh hơn UAV rất nhiều. Khi tắt bộ lọc, mục tiêu bị che. Bật bộ lọc SVD, nền tĩnh giảm xuống và mục tiêu hiện ra."

### Cảnh 4. Phát hiện và theo dõi

- **Hình:** màn Giám sát; UAV xuất hiện ngoài vùng cấm bay; chọn mục tiêu để mở thẻ chi tiết.
- **Lời:** "Trên màn hình giám sát, người trực thấy ngay có mấy mục tiêu, đang ở đâu, bay hướng nào, cao bao nhiêu và nhanh bao nhiêu. UAV còn ở ngoài vùng cấm nên ở mức Theo dõi."

### Cảnh 5. Vào vùng cấm bay

- **Hình:** UAV đi qua ranh giới; mức chuyển sang Cảnh báo; dòng mới hiện trong Diễn biến.
- **Lời:** "Khi UAV vượt ranh giới vùng cấm bay, hệ thống chuyển sang mức Cảnh báo và ghi lại thời điểm."

### Cảnh 6. Vào hành lang cất hạ cánh

- **Hình:** UAV vào hành lang; banner Khẩn; người dùng bấm Xác nhận.
- **Lời:** "Nguy hiểm nhất là hành lang cất, hạ cánh. Khi UAV đi vào hoặc được dự báo sắp vào đây, cảnh báo lên mức Khẩn. Người trực xác nhận và báo người có thẩm quyền. AirGuard chỉ phát hiện và cảnh báo, quyết định luôn thuộc về con người."

### Cảnh 7. Số liệu

- **Hình:** bảng 3–4 chỉ số, kèm kịch bản, seed và số lần chạy.
- **Lời:** "Trên dữ liệu mô phỏng, hệ thống phát hiện đúng `[số liệu: Pd]` phần trăm, sai số vị trí ngang khoảng `[số liệu: RMSE ngang]` mét, và xử lý mỗi lượt đo trong `[số liệu: thời gian mỗi CPI]` mili giây."

Chỉ điền số từ kết quả thí nghiệm thật (tối 29/12). Không lấy số từ mock run.

### Cảnh 8. Đóng góp của đội, giới hạn và bước tiếp theo

- **Hình:** một dòng cho mỗi phần việc của đội, ba dòng chữ ngắn về giới hạn và bước tiếp theo, sau đó là tên đội.
- **Lời:** "Nhóm năm sinh viên tự xây dựng bộ mô phỏng, phần xử lý tín hiệu và giao diện, có AI hỗ trợ lập trình. Đây mới là kết quả mô phỏng. Bước tiếp theo là thử với tín hiệu 5G thật, khi có đủ giấy phép. AirGuard: thêm một lớp cảnh báo cho bầu trời sân bay."

## Màn hình và trạng thái app bắt buộc

Danh sách này là phạm vi UI tối thiểu cho video. Phần không có ở đây thì chưa cần làm vì video.

| # | Màn hình | Trạng thái cần có | Cảnh |
|---|---|---|---|
| 1 | Tín hiệu | SVD tắt: vệt nền che mục tiêu | 3 |
| 2 | Tín hiệu | SVD bật: mục tiêu lộ ra, có đánh dấu CFAR | 3 |
| 3 | Giám sát | 1 UAV mức Theo dõi, có quỹ đạo | 4 |
| 4 | Giám sát | Thẻ chi tiết: hướng bay, độ cao, tốc độ, khoảng cách | 4 |
| 5 | Giám sát | Mức Cảnh báo, có dòng mới trong Diễn biến | 5 |
| 6 | Giám sát | Mức Khẩn, có banner; vẽ được hành lang cất hạ cánh | 6 |
| 7 | Giám sát | Bấm Xác nhận, trạng thái đổi | 6 |
| 8 | Mọi màn | Nhãn "Dữ liệu mô phỏng" và "© OpenStreetMap" | 3–6 |

Màn Phát lại không có cảnh riêng; dùng để tua tới đúng thời điểm khi quay cảnh 4–6.

**Phương án dự phòng.** Đề xuất mốc chốt: **tối 28/12**. Tới lúc đó hành lang 3D hoặc màn Tín hiệu chưa chạy thì dùng phương án dưới đây, để còn ngày 29/12 chuẩn bị và 30/12 quay.

- Chưa kịp hành lang 3D: cảnh 6 dùng hình động tự làm, ghi chữ "minh họa".
- Cảnh 3: chuẩn bị ngay hai ảnh Range-Doppler trước và sau SVD xuất từ Python, vì chưa có màn Tín hiệu (PR #62) và việc xuất bản đồ từ pipeline (#71) chưa xếp lịch.
- Phải quay cảnh 4–6 bằng mock: ghi rõ trên hình là dữ liệu giả và sửa lời cả ba cảnh. Mock chỉ có một lớp vùng: Cảnh báo hiện khi UAV còn ở ngoài, cách vùng không quá 250 m; vào vùng là Khẩn ngay.
- Số liệu chưa có: bỏ cảnh 7, video còn 2 phút 20 giây, vẫn đủ 2 phút.

## Yêu cầu khi quay và dựng

- [ ] Quay từ một lần chạy thật của pipeline, ghi lại kịch bản, seed, commit. Nếu buộc phải dùng mock run thì ghi rõ trên hình
- [ ] Phụ đề tiếng Việt cho toàn bộ lời thoại
- [ ] Hình ngoài có ghi nguồn; ưu tiên hình tự làm
- [ ] Không quay lộ thông tin cá nhân, thông báo hay tab khác
- [ ] Thời lượng bản cuối từ 2 đến 3 phút

## Cần chốt

- [ ] Điều kiện 3 mức cảnh báo. Storyboard đang theo đề xuất của Khuyên ở PR #43: Theo dõi (ngoài vùng cấm bay), Cảnh báo (trong vùng cấm bay), Khẩn (trong hoặc sắp vào hành lang)
- [ ] V2: đồng ý chuẩn bị ảnh Python cho cảnh 3 và mốc chốt phương án dự phòng tối 28/12
- [ ] V1: kịch bản để quay cảnh 4–6, bắt đầu ngoài ranh giới sân bay rồi đi vào hành lang (#59). S1 chưa dùng được: UAV ở trong ranh giới suốt 60 giây, nên không có mức Theo dõi. Cần kiểm lại giới hạn Doppler (tốc độ dưới khoảng 8 m/s) và tầm đo
- [ ] Ai thu giọng, ai dựng video
