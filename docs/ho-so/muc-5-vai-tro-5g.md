# Mục 5: Vai trò của 5G (bản nháp)

AirGuard dùng tín hiệu tham chiếu SRS mà điện thoại gửi lên trạm gốc làm sóng radar. Muốn tách tiếng vọng của UAV khỏi đường truyền thẳng, hệ thống phải phân biệt được hai quãng đường gần nhau. Độ phân giải này xấp xỉ c/B, nên băng thông B càng rộng thì càng tốt.

| Tiêu chí | 5G (sub-6 GHz) | 4G LTE | Wi-Fi 7 | NB-IoT |
|---|---|---|---|---|
| Băng thông tối đa một sóng mang | 100 MHz [1] | 20 MHz [2] | 320 MHz [3] | 0,18 MHz [4] |
| Độ phân giải c/B | **3,0 m** (*) | 15 m | 0,9 m | 1666 m |
| Độ phủ ở Việt Nam | 93,4% dân số (12/2026) [5] | 99,8% dân số (2023) [6] | Từng điểm; băng 6 GHz chỉ dùng trong nhà [7] | TP.HCM 100% (2019) [8]; toàn quốc: cần kiểm chứng |
| Băng tần cấp phép | Có, đấu giá theo khối [9] | Có (cần dẫn nguồn) | Không [7] | Có (cần dẫn nguồn) |
| Độ trễ vô tuyến một chiều | 4 ms; URLLC 0,5 ms [10] | < 5 ms [2] | Cần kiểm chứng | ≤ 10 s [4] |
| Tín hiệu kiểu SRS | Có, tới 272 RB ≈ 98 MHz [11] | Có, tới 96 RB ≈ 17 MHz [12] | Có gói dò kênh NDP [13] | Cần kiểm chứng |

(*) Tính theo băng thông kênh 100 MHz. Phần tín hiệu SRS thực chiếm là 97,86 MHz (1632 tone cách nhau 60 kHz), cho độ phân giải khoảng 3,06 m.

**Vì sao cần khối 100 MHz của 5G?**

- **4G và NB-IoT quá thô.** Ô quãng đường 15 m của 4G lớn gấp 5 lần 5G. Với ô 1666 m, NB-IoT không tách được UAV khỏi đường truyền thẳng.
- **Wi-Fi mịn hơn 5G nhưng không hợp bài toán.** Wi-Fi dùng băng miễn cấp phép, ai cũng phát được, và kênh rộng ở băng 6 GHz chỉ được dùng trong nhà [7]. Mức phủ Wi-Fi ngoài trời quanh sân bay: cần kiểm chứng.
- **5G có đủ ba điều kiện:** băng thông rộng, sóng phủ rộng trên băng tần được cấp phép, và SRS có sẵn trong chuẩn. So với khối 40 MHz (7,5 m), khối 100 MHz mịn hơn 2,5 lần.
- **Việt Nam đã có khối này.** Viettel giữ 2500–2600 MHz, VNPT 3700–3800 MHz, MobiFone 3800–3900 MHz [9]. AirGuard mô phỏng ở 3,75 GHz, giữa khối của VNPT.

Độ trễ không phải lý do chính: mục tiêu thiết kế của 4G và 5G chỉ chênh khoảng 1 ms, trong khi AirGuard cần gom tín hiệu 320 ms cho mỗi lần đo. Việc nhà mạng có cấu hình SRS trên toàn bộ 100 MHz ngoài thực tế hay không: **cần kiểm chứng**.

## Nguồn

1. 3GPP TS 38.101-1 V17.8.0, bảng 5.3.2-1 (273 RB ở SCS 30 kHz): [ETSI](https://www.etsi.org/deliver/etsi_ts/138100_138199/13810101/17.08.00_60/ts_13810101v170800p.pdf)
2. 3GPP TR 25.913 V8.0.0, mục 6.2.2 và yêu cầu băng thông: [ETSI](https://www.etsi.org/deliver/etsi_TR/125900_125999/125913/08.00.00_60/tr_125913v080000p.pdf)
3. IEEE Std 802.11be-2024: [IEEE SA](https://standards.ieee.org/ieee/802.11be/7516/); độ rộng kênh 320 MHz theo trang trình bày của Chủ tịch nhóm IEEE 802.11, 2/2023, trang 6: [IEEE](https://engagestandards.ieee.org/rs/211-FYL-955/images/02_IEEE%20Next%20Gen%20Connectivity%20Workshop%20802-11%20standards02072023.pdf)
4. Wang và cộng sự, A Primer on 3GPP Narrowband Internet of Things: [arXiv:1606.04171](https://arxiv.org/abs/1606.04171)
5. TTXVN, 23/12/2026: [VietnamPlus](https://www.vietnamplus.vn/nam-2026-ha-tang-so-but-pha-cong-nghe-chien-luoc-tung-buoc-di-vao-thuc-tien-post1156249.vnp)
6. Bộ trưởng Bộ TT&TT trả lời Quốc hội, 11/2023: [VnEconomy](https://vneconomy.vn/viet-nam-dat-ty-le-phu-song-4g-hon-cac-nuoc-thu-nhap-cao-trung-binh.htm)
7. Thông tư 01/2025/TT-BKHCN: [VnEconomy](https://vneconomy.vn/viet-nam-bo-sung-tan-so-de-tang-toc-do-internet-wifi.htm)
8. Viettel phát sóng 1.000 trạm NB-IoT, 9/2019: [Báo Thanh tra](https://thanhtra.com.vn/dau-tu-72A9E3223/viettel-trien-khai-1-000-tram-nb-iot-phu-kin-tp-ho-chi-minh-02E4EC5F.html)
9. Đấu giá băng tần 2024: [Viettel](https://en.baochinhphu.vn/viettel-wins-first-5g-broadband-network-auction-111240313124326059.htm), [VNPT](https://plo.vn/vnpt-dau-gia-thanh-cong-bang-tan-3700-3800-mhz-de-trien-khai-5g-post781219.html), [MobiFone](https://viettimes.vn/trung-dau-gia-bang-tan-5g-mobifone-cam-ket-gi-post176320.html)
10. 3GPP TR 38.913 V17.0.0, mục 7.5 (mục tiêu thiết kế): [ETSI](https://www.etsi.org/deliver/etsi_tr/138900_138999/138913/17.00.00_60/tr_138913v170000p.pdf)
11. 3GPP TS 38.211 V17.5.0, bảng 6.4.1.4.3-1: [ETSI](https://www.etsi.org/deliver/etsi_ts/138200_138299/138211/17.05.00_60/ts_138211v170500p.pdf)
12. 3GPP TS 36.211 V19.3.0, bảng 5.5.3.2-4 (m_SRS,0 = 96 RB): [ETSI](https://www.etsi.org/deliver/etsi_ts/136200_136299/136211/19.03.00_60/ts_136211v190300p.pdf)
13. Du và cộng sự, An Overview on IEEE 802.11bf: [arXiv:2207.04859](https://arxiv.org/abs/2207.04859)
