# Dàn ý thuyết minh ý tưởng

**Trạng thái:** bản đề xuất, chờ cả nhóm chốt trong họp tối 24/12 (#32). Bản đầy đủ theo dõi ở #35.

Giới hạn: tối đa 5 trang Word/PDF, đủ 7 mục. Chưa rõ trang bìa có tính vào 5 trang không (đã đưa vào câu hỏi gửi BTC, #16); dàn ý này tính cả bìa để an toàn.

## Phân công

| Mục | Số trang | Người viết | Hỗ trợ | Issue |
|---|---|---|---|---|
| 1. Trang bìa | 0,5 | V3 | | #33 |
| 2. Vấn đề và người dùng | 0,6 | V3 | | #19 |
| 3. Khoảng trống hiện tại | 0,5 | V3 | V1 | #35 |
| 4. Giải pháp và kiến trúc | 1,2 | Tech Lead + Khuyên | | #35 |
| 5. Vai trò của 5G | 0,75 | V1 | | #31 |
| 6. Tác động và tính khả thi | 0,8 | Khuyên + V3 | | #35 |
| 7. Bước tiếp theo | 0,5 | Tech Lead | | #35 |
| **Tổng** | **4,85** | | | |

Còn dư 0,15 trang. Mục nào viết dài hơn thì phải lấy từ mục khác.

## Mốc thời gian

| Hạn | Kết quả |
|---|---|
| Tối 24/12 | Chốt dàn ý, phân công, trang bìa |
| Tối 28/12 | Bản nháp đủ 7 mục |
| Tối 29/12 | Thay bằng số liệu thật từ thí nghiệm |
| Tối 30/12 | Bản cuối, xuất PDF |
| 31/12 | Nộp |

## Quy ước khi viết

- Mỗi con số có nguồn, hoặc ghi rõ là kết quả mô phỏng hay giả định. Chưa có nguồn thì ghi "cần kiểm chứng".
- Chưa có số liệu thì để `[số liệu: tên chỉ số]`, không điền số ước đoán.
- Viết cho người không chuyên xử lý tín hiệu; thuật ngữ giải thích ngắn ở lần đầu dùng.
- Không ghi số điện thoại, email thành viên vào repo (repo public).

## Dàn ý từng mục

### 1. Trang bìa

- Tên đội, trường, thành viên, nhóm chủ đề
- 5 từ khóa
- Giá trị đề xuất trong 1 câu

### 2. Vấn đề và người dùng

- Vấn đề: UAV nhỏ xâm nhập khu vực quanh sân bay, vì sao nguy hiểm (cần dẫn chứng có nguồn)
- Người dùng: nhân viên trực giám sát an ninh khu bay; người quyết định tạm dừng cất hạ cánh. Ghi rõ là giả định của nhóm
- Người dùng cần biết gì: có UAV không, ở đâu và đi đâu, nguy hiểm mức nào

### 3. Khoảng trống hiện tại

- Các cách phát hiện UAV đang có: radar chuyên dụng, camera, âm thanh, bắt sóng điều khiển
- Mỗi cách thiếu gì trong tình huống sân bay (mỗi nhận định cần nguồn)
- Khoảng trống nhóm nhắm tới: tận dụng tín hiệu 5G làm lớp cảnh báo bổ sung, không thay thế hệ thống hiện có

### 4. Giải pháp và kiến trúc

- Ý tưởng trong 2–3 câu, kèm hình học hai trạm với 2 UE phát cố định và 1 gNB thu mảng anten (cơ chế quan sát độ cao 3D theo Gurung et al. 2026)
- Sơ đồ chuỗi xử lý: sinh kênh 2 UE → lọc nền SVD, Range-Doppler, CFAR → định vị 3D (Gauss–Newton) và theo dõi (EKF) → 2 lớp cảnh báo (vùng cấm bay + hành lang cất hạ cánh 3D dốc 3 độ) với 3 mức cảnh báo → giao diện
- Mỗi bước 1–2 câu: đầu vào, đầu ra, vì sao cần
- Một hình kết quả: Range-Doppler trước và sau SVD, hoặc màn Giám sát
- Câu bắt buộc về dữ liệu: *dữ liệu tổng hợp do mô phỏng tạo ra; bản đồ từ dữ liệu công khai OpenStreetMap; không dùng dữ liệu người dùng hay dữ liệu vận hành thực tế*

### 5. Vai trò của 5G

- Bảng so sánh 5G với 4G, Wi-Fi, NB-IoT (nội dung cột theo #31)
- Vì sao cần khối 100 MHz: độ phân giải quãng đường hai trạm khoảng 3,1 m theo khẩu độ SRS 97,9 MHz (so với 7,9–8,0 m ở khối 40 MHz, khớp Đề cương mục 7.2 và ADR 0001)
- Tín hiệu tham chiếu SRS dùng để làm gì trong hệ thống; ghi rõ tham số nào là giả định

### 6. Tác động và tính khả thi

- Tác động: ai được lợi, lợi gì
- Kết quả PoC: `[số liệu: Pd, Pfa, RMSE ngang, RMSE độ cao, NEES, độ chính xác cảnh báo, độ nhạy mức Khẩn, thời gian xử lý mỗi CPI]`, kèm kịch bản, seed, số lần chạy
- Kết quả 2 thí nghiệm loại trừ (ablation): `[số liệu E2: bật/tắt lọc nền SVD]` và `[số liệu E3: băng thông 40 MHz so với 100 MHz]`
- Khả thi: phần nào đã chạy được, cần gì để triển khai thật
- Giới hạn: mới mô phỏng, chưa phân loại UAV với chim, UAV treo tại chỗ có thể bị lọc cùng nền tĩnh (Khuyên xác nhận)

### 7. Bước tiếp theo

- Kỹ thuật: thử với tín hiệu thật, mở rộng kịch bản
- Pháp lý: giấy phép tần số, đăng ký UAV, xin phép bay trước khi thử nghiệm thật (đối chiếu #39)
- Hợp tác cần có: nhà mạng, đơn vị khai thác sân bay

## Nguồn dùng lại

| Nguồn | Dùng cho mục | Link |
|---|---|---|
| Proposal ý tưởng | 2, 3, 4 | Cần bổ sung |
| Đề cương nghiên cứu | 4, 5, 6 | [Google Docs](https://docs.google.com/document/d/1mhknaqqbnbs61I6hJeyiI4KVPJkS3_SW8c7UlZgkU_Y/edit) |
| Kế hoạch Agile 21–31/12 | 4, 6, 7 | [Google Docs](https://docs.google.com/document/d/1Lk0WkWQNtKvHHLMCOneVU6h8_Ao7GDGyMwQY3nJhQ3I/edit) |
| Slide của nhóm | 1, 4, 7 | Cần bổ sung |

## Cần chốt trong họp tối 24/12

- [ ] Đồng ý dàn ý và số trang từng mục
- [ ] Từng người nhận mục của mình
- [ ] Viết bản đầy đủ ở đâu: repo (ai cũng đọc được trước hạn nộp) hay Google Drive. Đề xuất: Drive, issue #35 chỉ ghi link
- [ ] Ai gộp bản cuối và rà lỗi chính tả. Đề xuất: V3
