# Tài liệu

Cần biết gì thì mở file nào. Mỗi chủ đề một file nguồn: sửa ở đó, không tạo bản sao. Thêm file tài liệu mới thì thêm một dòng vào đây trong cùng PR.

| Cần biết | File |
|---|---|
| Cài đặt, lệnh, cấu trúc repo | [README.md](../README.md) |
| Vai trò, nhãn, nhánh, PR, review, phát hành, hotfix | [CONTRIBUTING.md](../CONTRIBUTING.md) |
| Checklist mỗi phiên làm việc (người và AI agent) | [AGENTS.md](../AGENTS.md) |
| Vì sao quy trình nhóm như hiện nay (chốt 26/12) | [design/2026-12-26-quy-trinh-nhom-design.md](design/2026-12-26-quy-trinh-nhom-design.md) |
| Ràng buộc cho AI agent | [SOUL.md](../SOUL.md) |
| Viết test, mức rủi ro PR, baseline hồi quy, CI | [TESTING.md](TESTING.md) |
| Wireframe 3 màn hình | [Giám sát](ux/01-giam-sat.png), [Phân tích tín hiệu](ux/02-phan-tich-tin-hieu.png), [Phát lại](ux/03-phat-lai.png) |
| Tệp, cột, đơn vị của dữ liệu giữa Python và giao diện; mock run | [data-contract.md](data-contract.md) |
| Bộ skill, agent và cấu hình Claude Code của nhóm | [.claude/README.md](../.claude/README.md) |
| Hồ sơ dự thi, mục 5: vai trò của 5G | [ho-so/muc-5-vai-tro-5g.md](ho-so/muc-5-vai-tro-5g.md) |
| Dữ liệu GeoJSON vùng cấm | [data/geo/README.md](../data/geo/README.md) |
| Vì sao giao diện dùng React thay vì Streamlit | [adr/0002-ui-stack.md](adr/0002-ui-stack.md) |
| Ai làm phần nào, ai được tự động nhờ review | [CONTRIBUTING.md](../CONTRIBUTING.md#ai-làm-gì), [.github/CODEOWNERS](../.github/CODEOWNERS) |
| Màu, font, mức cảnh báo và cách chạy front-end | [ux/design-tokens.md](ux/design-tokens.md) |
| Checklist hồ sơ dự thi, câu hỏi gửi BTC | [ho-so/checklist.md](ho-so/checklist.md) |
| Dàn ý và phân công viết thuyết minh | [ho-so/thuyet-minh.md](ho-so/thuyet-minh.md) |
| Bản nháp hồ sơ vòng 1 theo mẫu WIC-02 của BTC (Word) | [ho-so/WIC-02-Si-Nong-Cong-Thuong-Binh.docx](ho-so/WIC-02-Si-Nong-Cong-Thuong-Binh.docx) |

Thư mục dùng khi có nội dung:

| Thư mục | Chứa |
|---|---|
| `docs/design/` | Thiết kế thuật toán, giao diện giữa mô-đun: `YYYY-MM-DD-<chủ-đề>-design.md` |
| `docs/adr/` | Ghi lại quyết định và lý do: `NNNN-<tên>.md` |
| `docs/architecture/` | Sơ đồ C4 (Mermaid), sơ đồ tương tác trong `interactive/` |
| `docs/plans/` | Kế hoạch làm việc của từng người, **không commit** |

Lỗi và việc cần làm: [GitHub Issues](https://github.com/F5-Harness/AirGuard-5G-PoC/issues). Kết quả test, review, số liệu: comment trong PR hoặc issue, không tạo file báo cáo trong repo.
