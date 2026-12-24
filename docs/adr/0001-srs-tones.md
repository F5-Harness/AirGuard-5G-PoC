# Chọn số tone SRS K = 1632 cho cấu hình 100 MHz, SCS 30 kHz, comb-2

* Status: Accepted
* Date: 2026-12-24
* Issue: #23. Người quyết: Khuyên (`@PasserineVKK`).

## Context and Problem Statement

Hồ sơ mô phỏng Việt Nam của AirGuard dùng băng thông kênh $B = 100\ \text{MHz}$, khoảng cách sóng mang con $\text{SCS} = 30\ \text{kHz}$ (numerology $\mu = 1$), băng n78 ($f_c = 3{,}75\ \text{GHz}$) với dạng sóng UL-SRS comb-2 ($K_{\text{TC}} = 2$, khoảng cách tone $\Delta f_{\text{SRS}} = 60\ \text{kHz}$).

Đề cương mục 7.2 ghi cấu hình 272 PRB $\rightarrow K = 1632$ tone, trong khi một số cấu hình thực tế dùng 264 PRB $\rightarrow K = 1584$ tone. Cần đối chiếu trực tiếp chuẩn 3GPP TS 38.211 để xác định giá trị nào hợp lệ và chọn giá trị chuẩn dùng trong [config/base.yaml](../../config/base.yaml).

## Đối chiếu chuẩn 3GPP

### 1. Số PRB tối đa của kênh 100 MHz, SCS 30 kHz

Theo **3GPP TS 38.101-1**, Bảng 5.3.2-1 (*Maximum transmission bandwidth configuration $N_{\text{RB}}$* cho FR1): ở băng thông kênh $100\ \text{MHz}$ và $\text{SCS} = 30\ \text{kHz}$, số khối tài nguyên vật lý tối đa là:

$$
N_{\text{RB}} = 273\ \text{PRB} \quad (273 \times 12 = 3276\ \text{sóng mang con}, \text{chiếm } 98{,}28\ \text{MHz}).
$$

> *Nguồn:* 3GPP TS 38.101-1 (V17.8.0), *NR; User Equipment (UE) radio transmission and reception; Part 1: Range 1 Standalone*, Table 5.3.2-1.

### 2. Công thức độ dài chuỗi SRS và Bảng 6.4.1.4.3-1

Theo **ETSI TS 138 211 V18.6.0 (2025-04)** (= 3GPP TS 38.211 Release 18), **Mục 6.4.1.4.3** (*Mapping to physical resources*, tr. 112), độ dài chuỗi SRS (số tone SRS chiếm dụng trong một ký hiệu OFDM) được cho bởi:

$$
M_{\text{sc}, b}^{\text{SRS}} = \frac{m_{\text{SRS}, b} \cdot N_{\text{sc}}^{\text{RB}}}{K_{\text{TC}} \cdot P_F},
$$

> *Nguồn:* ETSI TS 138 211 V18.6.0 (2025-04) (= 3GPP TS 38.211 Release 18), *NR; Physical channels and modulation*, Clause 6.4.1.4.3 (tr. 112) & Table 6.4.1.4.3-1 (tr. 116–117).

trong đó:

- $N_{\text{sc}}^{\text{RB}} = 12$ sóng mang con mỗi PRB;
- $K_{\text{TC}} \in \{2, 4, 8\}$ là hệ số lược (`transmissionComb`); với comb-2 thì $K_{\text{TC}} = 2$;
- $P_F \in \{1, 2, 4\}$ là hệ số tỉ lệ tần số (`FreqScalingFactor`); khi không cấu hình partial-frequency sounding thì $P_F = 1$;
- $m_{\text{SRS}, b}$ lấy từ **Bảng 6.4.1.4.3-1** (*SRS bandwidth configuration*, ETSI TS 138 211 V18.6.0, tr. 116–117) theo cặp chỉ số $C_{\text{SRS}} \in \{0, \dots, 63\}$ và $b = B_{\text{SRS}} \in \{0, 1, 2, 3\}$.

Với cấu hình quét toàn băng rộng không nhảy tần ($B_{\text{SRS}} = 0$, $K_{\text{TC}} = 2$, $P_F = 1$), ta có $K = M_{\text{sc}, 0}^{\text{SRS}} = 6 \cdot m_{\text{SRS}, 0}$. Tra trực tiếp các hàng cuối của **Bảng 6.4.1.4.3-1** thỏa điều kiện $m_{\text{SRS}, 0} \le N_{\text{RB}} = 273$:

| Hàng $C_{\text{SRS}}$ | $m_{\text{SRS}, 0}$ (PRB) | PRB dư ($273 - m_{\text{SRS}, 0}$) | Số tone $K = 6 \cdot m_{\text{SRS}, 0}$ | Khẩu độ SRS $B_{\text{SRS}} = (K-1)\Delta f_{\text{SRS}}$ | Độ phân giải $\Delta R_{\text{bi}} = c / B_{\text{SRS}}$ |
| --- | --- | --- | --- | --- | --- |
| `57`–`59` | `256` | `17` | `1536` | `92,10 MHz` | `3,255 m` |
| `60` | `264` | `9` | **`1584`** | `94,98 MHz` | `3,156 m` |
| `61`, `62`, `63` | `272` | `1` | **`1632`** | `97,86 MHz` | `3,063 m` |

> *Nguồn công thức khẩu độ và độ phân giải hai trạm:* $B_{\text{SRS}} = (K - 1)\,\Delta f_{\text{SRS}}$ và $\Delta R_{\text{bi}} = c / B_{\text{SRS}}$ (Gurung et al. 2026, *5G ISAC-Based UAV Detection and 3-D Tracking Using UL-SRS*, `arXiv:2608.05826`, Sec. III-C, Eq. (11)); so với quy ước một trạm $c/(2B)$ trong Braun (2014), `doi:10.5445/IR/1000038892`, mục 3.2.2, tổng quãng đường hai trạm $R_{\text{bi}} = R_1 + R_2$ không có hệ số 2.

**Kết luận kiểm chứng chuẩn:** **Cả `1632` ($C_{\text{SRS}} \in \{61, 62, 63\}$, $m_{\text{SRS}, 0} = 272$) và `1584` ($C_{\text{SRS}} = 60$, $m_{\text{SRS}, 0} = 264$) đều hoàn toàn hợp lệ** theo 3GPP TS 38.211 Bảng 6.4.1.4.3-1 cho kênh 100 MHz, SCS 30 kHz, comb-2.

## Decision Drivers

* Đúng chuẩn 3GPP TS 38.211 mà không vi phạm giới hạn 273 PRB của kênh 100 MHz.
* Nhất quán với cách chọn băng rộng tối đa của nghiên cứu nền (Gurung et al., 2026 chọn $C_{\text{SRS}} = 25 \Rightarrow m_{\text{SRS}, 0} = 104$ PRB trên tổng 106 PRB của kênh 40 MHz, tức $K = 624$ tone).
* Nhất quán với đề cương mục 7.2 và bộ sinh kênh đang triển khai (#11, #47, #50), tránh phát sinh xáo trộn không cần thiết khi chênh lệch độ phân giải chỉ 3,1%.
* Nêu rõ giới hạn thực tế triển khai thương mại (dành PRB biên cho PUCCH) để trả lời phản biện minh bạch.

## Considered Options

* **(a) $K = 1632$** ($C_{\text{SRS}} = 61$, $B_{\text{SRS}} = 0$, $m_{\text{SRS}, 0} = 272$ PRB, $K_{\text{TC}} = 2$, $P_F = 1$).
* **(b) $K = 1584$** ($C_{\text{SRS}} = 60$, $B_{\text{SRS}} = 0$, $m_{\text{SRS}, 0} = 264$ PRB, $K_{\text{TC}} = 2$, $P_F = 1$).

## Decision Outcome

**Chọn phương án (a): giữ `channel.num_tones: 1632` trong [config/base.yaml](../../config/base.yaml)** (không cần đổi cấu hình ở #11/#47/#50).

Ghi rõ cấu hình chuẩn đầy đủ trong tài liệu và phản biện:
- $C_{\text{SRS}} = 61$ (hoặc $62, 63$), $B_{\text{SRS}} = 0$, $m_{\text{SRS}, 0} = 272$ PRB, $K_{\text{TC}} = 2$, $P_F = 1$ $\Rightarrow K = 1632$ tone, $\Delta f_{\text{SRS}} = 60\ \text{kHz}$, khẩu độ $B_{\text{SRS}} = 97{,}86\ \text{MHz}$, độ phân giải quãng đường hai trạm $\Delta R_{\text{bi}} \approx 3{,}06\ \text{m}$.
- Phương án (b) ($C_{\text{SRS}} = 60$, $m_{\text{SRS}, 0} = 264$, $K = 1584$, $\Delta R_{\text{bi}} \approx 3{,}16\ \text{m}$) được ghi nhận là lựa chọn thực tế hơn trên mạng 5G thương mại khi cần chừa 9 PRB biên cho kênh điều khiển đường lên PUCCH; sự khác biệt về độ phân giải chỉ $0{,}093\ \text{m}$ ($\approx 3{,}1\%$), không làm thay đổi kết luận nghiên cứu.

### Positive Consequences

* Trích dẫn chuẩn hóa trực tiếp tới ETSI TS 138 211 V18.6.0 Mục 6.4.1.4.3 và Bảng 6.4.1.4.3-1, đủ cơ sở trả lời ban giám khảo.
* Khớp hoàn toàn với Đề cương mục 7.2 và các PR `channel` (#47, #48, #50), không phải sửa lại cấu hình hay test đã viết.
* Giá trị `num_tones` vẫn là khóa trong `config/base.yaml`, nên có thể kiểm chứng nhanh với `1584` bằng một dòng override cấu hình nếu cần.

### Negative Consequences

* Chừa chỉ $273 - 272 = 1$ PRB biên nên sát giới hạn lý thuyết hơn so với cấu hình mạng thương mại có PUCCH biên rộng (như $C_{\text{SRS}} = 60$, 264 PRB). Điều này cần nêu rõ khi trình bày giả định hệ thống.
