# Người dùng, tình huống sử dụng và luồng thao tác

> Persona, tình huống và quy trình dưới đây là **giả định của nhóm**, chưa phỏng vấn hay kiểm chứng với đơn vị vận hành sân bay.

## Mục tiêu giao diện

Nhìn màn Giám sát trong 5 giây, người trực trả lời được 3 câu:

| Câu hỏi | Thông tin phải thấy ngay |
|---|---|
| Có UAV không? | Trạng thái chung và số mục tiêu đang theo dõi |
| Nó ở đâu, đang đi đâu? | Vị trí trên bản đồ, quỹ đạo đã đi, hướng và tốc độ, độ cao (m), khoảng cách tới vùng cấm bay hoặc hành lang cất hạ cánh |
| Nguy hiểm mức nào, cần làm gì? | Mức cảnh báo (màu + icon + chữ) và một câu gợi ý hành động |

## Persona (giả định)

### P1. Nhân viên trực giám sát an ninh khu bay (người dùng chính)

- **Bối cảnh:** trực theo ca trong phòng giám sát, theo dõi nhiều màn hình cùng lúc, không chuyên về xử lý tín hiệu.
- **Cần:** biết sớm khi có UAV, vị trí và hướng bay, đủ thông tin để báo cấp trên.
- **Khó khăn:** UAV nhỏ, khó thấy bằng mắt thường; cảnh báo sai nhiều sẽ khiến người trực bỏ qua cảnh báo thật.
- **Với giao diện:** đọc được từ xa, không có thuật ngữ như CFAR hay SVD trên màn Giám sát, ít thao tác.

### P2. Người ra quyết định tạm dừng cất hạ cánh

- **Bối cảnh:** không nhìn màn hình liên tục; nhận báo cáo từ P1 khi có mức Khẩn.
- **Cần:** biết UAV đã vào vùng cấm bay hay hành lang cất hạ cánh chưa, độ cao bao nhiêu, đang tiến lại hay rời đi, cảnh báo bắt đầu lúc nào.
- **Khó khăn:** dừng khai thác gây thiệt hại, không dừng thì có rủi ro an toàn, và thời gian quyết định ngắn.
- **Với giao diện:** tóm tắt một mục tiêu trên một khung nhìn; xem lại được diễn biến.

AirGuard chỉ phát hiện và cảnh báo. Quyết định dừng bay thuộc về con người; hệ thống không gây nhiễu hay can thiệp UAV.

## Tình huống sử dụng chính

Một UAV bay từ khu dân cư vào vùng cấm bay quanh sân bay Tân Sơn Nhất, rồi tới hành lang cất hạ cánh.

1. Màn Giám sát đang ở trạng thái không có mục tiêu.
2. Hệ thống phát hiện UAV ở ngoài vùng cấm bay; một điểm mới và quỹ đạo của nó xuất hiện trên bản đồ, mức Theo dõi.
3. UAV vào vùng cấm bay nhưng còn ở ngoài hành lang cất hạ cánh, mức tăng lên Cảnh báo. P1 chọn mục tiêu để xem hướng, tốc độ, độ cao (m) và khoảng cách.
4. UAV vào hành lang cất hạ cánh, hoặc được dự báo sắp vào, mức tăng lên Khẩn. P1 bấm xác nhận đã thấy và báo P2 qua kênh liên lạc sẵn có.
5. P2 xem tóm tắt và quyết định có tạm dừng cất hạ cánh hay không.
6. UAV rời đi hoặc mất dấu. P1 ghi nhận kết quả; sự kiện nằm trong bảng cảnh báo để xem lại.

## Luồng thao tác

```mermaid
flowchart TD
    A[Giám sát: chưa có mục tiêu] --> B[Phát hiện mục tiêu]
    B --> C[Theo dõi: vị trí, độ cao, hướng, tốc độ]
    C --> D{Trong vùng cấm bay, hoặc trong hay sắp vào hành lang?}
    D -- Không --> C
    D -- Có --> E[Cảnh báo theo mức]
    E --> F[P1 xác nhận đã thấy]
    F -- Mức Khẩn --> G[P1 báo P2 ngay]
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
| Theo dõi | Cập nhật vị trí, độ cao, quỹ đạo, hướng, tốc độ | Chọn mục tiêu để xem chi tiết | Giám sát |
| Cảnh báo | Hiện mức cảnh báo và gợi ý hành động | Mức Cảnh báo: xác nhận và chuẩn bị báo cáo. Mức Khẩn: xác nhận và báo P2 ngay | Giám sát |
| Xác nhận, ghi nhận | Lưu thời điểm, mức cảnh báo, trạng thái xác nhận | Bấm Xác nhận hoặc Báo giả; ghi kết quả khi sự kiện kết thúc (bước tiếp theo, chưa làm trong PoC) | Giám sát |
| Xem lại | Phát lại theo thanh thời gian | Chọn kịch bản, tua tới lúc có cảnh báo | Kịch bản / phát lại |

Màn Phân tích tín hiệu phục vụ nhóm kỹ thuật và phần trình bày, không nằm trong luồng của P1 và P2.

## Mức cảnh báo

Điều kiện theo Đề cương nghiên cứu mục 7.5, dùng hai lớp: vùng cấm bay (đa giác ngang) và hành lang cất hạ cánh (khối 3D). Python (`geofence`) quyết định mức; giao diện chỉ hiển thị, không tự tính lại. `t_pred` và biên an toàn đặt trong `config/`.

| Mức | Khi nào | Gợi ý hành động hiển thị |
|---|---|---|
| 1. Theo dõi (`theo_doi`) | Vị trí UAV ngoài đa giác vùng cấm bay | "Tiếp tục theo dõi" |
| 2. Cảnh báo (`canh_bao`) | Vị trí UAV trong đa giác vùng cấm bay nhưng ngoài hành lang cất hạ cánh 3D | "Xác nhận và chuẩn bị báo cáo" |
| 3. Khẩn (`khan`) | Vị trí UAV trong khối hành lang cất hạ cánh 3D (dưới mặt tiếp cận dốc 3 độ cộng biên an toàn), hoặc vị trí dự báo sau `t_pred` giây rơi vào hành lang | "Báo ngay người có thẩm quyền" |

Khi nhiều điều kiện cùng đúng thì lấy mức cao nhất. Độ cao quyết định UAV ở trong hay ở trên hành lang, nên phải luôn hiển thị.

Trường hợp cần thể hiện rõ:

- **Mất dấu:** đây là hành vi hiển thị của giao diện, không phải trạng thái trong dữ liệu. [Hợp đồng dữ liệu](../data-contract.md) không có cột `lost`: track không có dòng ở CPI đang xem là chưa khởi tạo hoặc đã mất. Khi một track vừa biến mất, giao diện:
  - giữ bóng mờ ở vị trí cuối tới hết lượt phát lại, phân biệt rõ với vị trí hiện tại;
  - gắn nhãn "Mất dấu từ MM:SS", tính từ đầu lượt chạy (dữ liệu không có giờ thực);
  - không tự nối với track mới khi xuất hiện `track_id` mới.

  Mất dấu không có nghĩa là an toàn.
- **Nhiều mục tiêu:** mục tiêu có mức cao nhất đứng đầu danh sách.
- **Dữ liệu giả (mock):** mock chỉ có một lớp vùng, nên mức Cảnh báo hiện khi UAV còn ở ngoài vùng (cách không quá 250 m) và vào vùng là Khẩn ngay. Đây không phải lỗi giao diện; mô hình hai lớp có khi `geofence` thật xong (#84).
- **Dữ liệu mô phỏng:** giao diện luôn có nhãn "Dữ liệu mô phỏng".

## Phạm vi PoC

Ưu tiên cho video demo: bản đồ, quỹ đạo, mức cảnh báo, bảng cảnh báo, nút Xác nhận và Báo giả (PR #62). Ghi kết quả khi sự kiện kết thúc là bước tiếp theo, chưa làm trong PoC.

## Cần chốt

- [ ] V2 xác nhận cách hiển thị "Mất dấu" (Tech Lead đã chốt ở PR #43)
- [ ] Tech Lead duyệt tài liệu
