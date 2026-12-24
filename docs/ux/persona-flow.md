# Người dùng, tình huống sử dụng và luồng thao tác

> Persona, tình huống và quy trình dưới đây là **giả định của nhóm**, chưa phỏng vấn hay kiểm chứng với đơn vị vận hành sân bay.

## Mục tiêu giao diện

Nhìn màn Giám sát trong 5 giây, người trực trả lời được 3 câu:

| Câu hỏi | Thông tin phải thấy ngay |
|---|---|
| Có UAV không? | Trạng thái chung và số mục tiêu đang theo dõi |
| Nó ở đâu, đang đi đâu? | Vị trí trên bản đồ, quỹ đạo đã đi, hướng và tốc độ, khoảng cách tới vùng cấm |
| Nguy hiểm mức nào, cần làm gì? | Mức cảnh báo (màu + icon + chữ) và một câu gợi ý hành động |

## Persona (giả định)

### P1. Nhân viên trực giám sát an ninh khu bay (người dùng chính)

- **Bối cảnh:** trực theo ca trong phòng giám sát, theo dõi nhiều màn hình cùng lúc, không chuyên về xử lý tín hiệu.
- **Cần:** biết sớm khi có UAV, vị trí và hướng bay, đủ thông tin để báo cấp trên.
- **Khó khăn:** UAV nhỏ, khó thấy bằng mắt thường; cảnh báo sai nhiều sẽ khiến người trực bỏ qua cảnh báo thật.
- **Với giao diện:** đọc được từ xa, không có thuật ngữ như CFAR hay SVD trên màn Giám sát, ít thao tác.

### P2. Người ra quyết định tạm dừng cất hạ cánh

- **Bối cảnh:** không nhìn màn hình liên tục; nhận báo cáo từ P1 khi có cảnh báo.
- **Cần:** biết UAV đã vào vùng cấm chưa, đang tiến lại hay rời đi, cảnh báo bắt đầu lúc nào.
- **Khó khăn:** dừng khai thác gây thiệt hại, không dừng thì có rủi ro an toàn, và thời gian quyết định ngắn.
- **Với giao diện:** tóm tắt một mục tiêu trên một khung nhìn; xem lại được diễn biến.

AirGuard chỉ phát hiện và cảnh báo. Quyết định dừng bay thuộc về con người; hệ thống không gây nhiễu hay can thiệp UAV.

## Tình huống sử dụng chính

Một UAV bay từ khu dân cư về phía vùng cấm quanh sân bay Tân Sơn Nhất.

1. Màn Giám sát đang ở trạng thái không có mục tiêu.
2. Hệ thống phát hiện UAV; một điểm mới và quỹ đạo của nó xuất hiện trên bản đồ.
3. UAV tiến gần vùng cấm, mức cảnh báo tăng. P1 chọn mục tiêu để xem hướng, tốc độ và khoảng cách.
4. UAV vào vùng cấm, cảnh báo lên mức cao nhất. P1 bấm xác nhận đã thấy và báo P2 qua kênh liên lạc sẵn có.
5. P2 xem tóm tắt và quyết định có tạm dừng cất hạ cánh hay không.
6. UAV rời đi hoặc mất dấu. P1 ghi nhận kết quả; sự kiện nằm trong bảng cảnh báo để xem lại.

## Luồng thao tác

```mermaid
flowchart TD
    A[Giám sát: chưa có mục tiêu] --> B[Phát hiện mục tiêu]
    B --> C[Theo dõi: vị trí, hướng, tốc độ]
    C --> D{Gần hoặc trong vùng cấm?}
    D -- Không --> C
    D -- Có --> E[Cảnh báo theo mức]
    E --> F[P1 xác nhận đã thấy]
    F --> G[P1 báo P2]
    G --> H[P2 quyết định, ngoài hệ thống]
    F --> I{Mục tiêu rời đi hoặc mất dấu?}
    I -- Chưa, mức tăng --> E
    I -- Chưa, mức không tăng --> C
    I -- Rồi --> J[P1 ghi nhận sự kiện]
    J --> A
```

| Bước | Hệ thống làm | Người dùng làm | Màn hình (#20) |
|---|---|---|---|
| Phát hiện | Hiện mục tiêu mới trên bản đồ | Nhận biết có mục tiêu | Giám sát |
| Theo dõi | Cập nhật vị trí, quỹ đạo, hướng, tốc độ | Chọn mục tiêu để xem chi tiết | Giám sát |
| Cảnh báo | Hiện mức cảnh báo và gợi ý hành động | Đọc mức cảnh báo, báo P2 | Giám sát |
| Xác nhận, ghi nhận | Lưu thời điểm, mức cảnh báo, trạng thái xác nhận | Bấm xác nhận; ghi kết quả khi sự kiện kết thúc | Giám sát |
| Xem lại | Phát lại theo thanh thời gian | Chọn kịch bản, tua tới lúc có cảnh báo | Kịch bản / phát lại |

Màn Phân tích tín hiệu phục vụ nhóm kỹ thuật và phần trình bày, không nằm trong luồng của P1 và P2.

## Mức cảnh báo (đề xuất)

Tên mức theo `Alert.level` trong #10 (`theo_doi`, `canh_bao`, `khan`). Điều kiện là đề xuất để thống nhất với V2; ngưỡng cụ thể đặt trong `config/`.

| Mức | Khi nào | Gợi ý hành động hiển thị |
|---|---|---|
| 1. Theo dõi | Có mục tiêu, còn xa vùng cấm | "Tiếp tục theo dõi" |
| 2. Cảnh báo | Mục tiêu gần vùng cấm hoặc đang hướng vào | "Xác nhận và chuẩn bị báo cáo" |
| 3. Khẩn | Mục tiêu ở trong vùng cấm | "Báo ngay người có thẩm quyền" |

Trường hợp cần thể hiện rõ:

- **Mất dấu:** giữ vị trí cuối kèm thời điểm, không xóa ngay. Mất dấu không có nghĩa là an toàn.
- **Nhiều mục tiêu:** mục tiêu có mức cao nhất đứng đầu danh sách.
- **Dữ liệu mô phỏng:** giao diện luôn có nhãn "Dữ liệu mô phỏng".

## Phạm vi PoC

Ưu tiên cho video demo: bản đồ, quỹ đạo, mức cảnh báo, bảng cảnh báo. Nút xác nhận và ghi nhận nằm trong luồng nhưng **cần V2 xác nhận có kịp làm không**; nếu không kịp thì thể hiện trong wireframe và ghi là bước tiếp theo.

## Cần chốt

- [ ] Điều kiện của 3 mức cảnh báo (V2)
- [ ] Có làm nút xác nhận, ghi nhận trong PoC không (V2)
- [ ] Tech Lead duyệt tài liệu
