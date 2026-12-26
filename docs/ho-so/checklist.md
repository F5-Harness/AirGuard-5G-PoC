# Checklist hồ sơ dự thi

Hạn nộp: **hết ngày 31/12/2026**, nộp trực tuyến tại [revwic.vn](https://revwic.vn/) (giờ chốt chính xác chưa rõ, xem câu hỏi 1). Nhóm đặt mốc xong bản cuối tối 30/12.

> Nguồn: yêu cầu nhóm đã ghi trong các issue hồ sơ (#16, #32, #33, #35, #36, #38, #39). Đã đối chiếu ngày 26/12/2026 với trang [revwic.vn](https://revwic.vn/), mẫu WIC-02 và đề án tổ chức cuộc thi (kèm Quyết định 61/QĐ-REV ngày 23/11/2026, mục VI là thể lệ). Chỗ nào khác thể lệ thì theo thể lệ và sửa file này.

- [x] Đã đối chiếu toàn bộ checklist với thể lệ gốc

## 1. Thuyết minh ý tưởng (#35)

Hình thức:

- [ ] Dùng đúng mẫu WIC-02 của BTC (bản nháp: [WIC-02-Si-Nong-Cong-Thuong-Binh.docx](WIC-02-Si-Nong-Cong-Thuong-Binh.docx))
- [ ] Tối đa 5 trang, **tính cả trang bìa** (ghi trong mẫu WIC-02)
- [ ] Định dạng Word hoặc PDF; bản PDF hiển thị đúng font tiếng Việt
- [ ] Số liệu trong bài khớp với kết quả chạy thật; số nào là giả định thì ghi rõ

Đủ 9 mục theo mẫu WIC-02 (mục 1-7 là yêu cầu tối thiểu; mẫu thêm mục 8 và 9):

- [ ] 1\. Trang bìa: tên đội, trường, thành viên, nhóm chủ đề, 5 từ khóa, giá trị đề xuất 1 câu (#33)
- [ ] 2\. Vấn đề và người dùng (#19): có nguồn tham khảo; nên có ý kiến từ phỏng vấn hoặc quan sát thật
- [ ] 3\. Hiện trạng và khoảng trống
- [ ] 4\. Giải pháp và kiến trúc
- [ ] 5\. Vai trò của 5G và phương án kết nối: có so sánh 4G/Wi-Fi/NB-IoT và phương án dự phòng (#31)
- [ ] 6\. Tác động và tính khả thi: có ước tính thời gian cảnh báo, vùng phủ, chi phí, rủi ro, đối tác
- [ ] 7\. Kế hoạch kiểm chứng tiếp theo (30-90 ngày)
- [ ] 8\. Minh chứng và đóng góp của đội
- [ ] 9\. Tuyên bố trách nhiệm và quyền (#38, #39); có chữ ký đại diện đội

Phân công và số trang từng mục: #32.

Ghi rõ loại dữ liệu:

- [ ] Có câu: *dữ liệu tổng hợp do mô phỏng tạo ra; bản đồ từ dữ liệu công khai OpenStreetMap; không dùng dữ liệu người dùng hay dữ liệu vận hành thực tế*

## 2. Video demo (#36)

BTC khuyến khích, không bắt buộc.

- [ ] Dài 2–3 phút
- [ ] Nêu đủ vấn đề, giải pháp, phần đóng góp của đội và nội dung đã kiểm thử
- [ ] Có phụ đề
- [ ] Ảnh và trích dẫn bên ngoài có ghi nguồn
- [ ] Ghi liên kết và quyền truy cập ở mục 8 của mẫu WIC-02; mở được khi không đăng nhập

## 3. Demo/PoC

Không bắt buộc ở vòng sơ loại (tối đa 5/100 điểm).

- [ ] App chạy được theo hướng dẫn trong [README](../../README.md) trên một máy mới clone
- [ ] Các kịch bản S1–S4 chạy không lỗi (`make check`)
- [ ] Bản nộp có tag phát hành trên `main`

## 4. Tuyên bố về đội và trách nhiệm (#38)

- [ ] Thành viên, vai trò, phần đóng góp, người liên hệ
- [ ] Cam kết trung thực về số liệu: số nào là mô phỏng, số nào là giả định
- [ ] Khai báo mức độ sử dụng AI (**bắt buộc**, mục 9 của mẫu WIC-02)
- [ ] Cả nhóm đã đọc và đồng ý

## 5. Tuyên bố về đạo đức và quyền (#39)

- [ ] Chỉ dùng dữ liệu mô phỏng, không thu thập dữ liệu cá nhân
- [ ] PoC không phát sóng, không bay thật; nêu rõ khung pháp lý và giấy phép cần có nếu thử nghiệm thật theo Nghị định 288/2025/NĐ-CP (quản lý, đăng ký và khai thác UAV)
- [ ] Hệ thống chỉ phát hiện và cảnh báo, không gây nhiễu hay can thiệp UAV; thẩm quyền xác minh và tạm dừng khai thác thuộc lực lượng chức năng theo Quyết định 824/QĐ-CHK
- [ ] Nêu nguy cơ lưỡng dụng và giới hạn của mô hình
- [ ] Giấy phép mã nguồn của nhóm và của thư viện đã dùng
- [ ] Ghi nguồn OpenStreetMap (ODbL), ảnh và trích dẫn báo chí
- [ ] Cả nhóm đã đọc và đồng ý

## 6. Slide thuyết trình và báo cáo số liệu định lượng (RQ1–RQ4)

- [ ] Slide thuyết trình khớp bố cục thuyết minh 5 trang, sử dụng đúng ảnh và số liệu đã kiểm chứng từ thí nghiệm
- [ ] Báo cáo số liệu định lượng trả lời đủ 4 câu hỏi nghiên cứu RQ1–RQ4 (theo Đề cương mục 9.2): Pd/Pfa, RMSE ngang và RMSE độ cao, NEES, độ chính xác cảnh báo và độ nhạy mức Khẩn, cùng 2 thí nghiệm loại trừ E2 (bật/tắt SVD) và E3 (40 MHz so với 100 MHz)

## 7. Trước khi bấm nộp

- [ ] Đã nộp đơn đăng ký theo mẫu WIC-01; tên đội, nhóm chủ đề khớp với hồ sơ
- [ ] Đủ các phần 1–6, mở thử từng tệp và từng link
- [ ] Không có số điện thoại, email của thành viên trong repo (repo public); thông tin liên hệ chỉ ghi trong bản nộp
- [ ] Nộp trực tuyến tại [revwic.vn](https://revwic.vn/), trước hết ngày 31/12/2026
- [ ] Lưu xác nhận đã nộp

## Câu hỏi gửi BTC

Ngày giờ gửi ghi trong #16. Câu trả lời bên dưới lấy từ trang revwic.vn và mẫu WIC-02, xem ngày 26/12/2026. Có thông tin mới thì điền vào bảng và sửa mục liên quan ở trên.

| # | Câu hỏi | Trả lời |
|---|---|---|
| 1 | Hạn nộp ngày 31/12 chốt chính xác lúc mấy giờ? | Trang BTC ghi "hết ngày 31/12/2026"; đề án cũng không ghi giờ cụ thể |
| 2 | Hồ sơ nộp qua kênh nào? | Trực tuyến tại revwic.vn |
| 3 | Trang bìa có tính vào giới hạn 5 trang không? | Có (mẫu WIC-02) |
| 4 | Video nộp dạng link hay tệp? Dung lượng tối đa bao nhiêu? | Ghi liên kết và quyền truy cập ở mục 8 mẫu WIC-02; dung lượng nếu nộp tệp: chưa có |
| 5 | Thể lệ có yêu cầu khai báo công cụ AI đã dùng không? Nếu có thì khai ở đâu? | Có, khai ở mục 9 mẫu WIC-02 |
