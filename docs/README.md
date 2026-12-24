# Tài liệu

Cần biết gì thì mở file nào. Mỗi chủ đề một file nguồn: sửa ở đó, không tạo bản sao. Thêm file tài liệu mới thì thêm một dòng vào đây trong cùng PR.

| Cần biết | File |
|---|---|
| Cài đặt, lệnh, cấu trúc repo | [README.md](../README.md) |
| Nhánh, PR, review, phát hành, hotfix | [CONTRIBUTING.md](../CONTRIBUTING.md) |
| Checklist mỗi phiên làm việc (người và AI agent) | [AGENTS.md](../AGENTS.md) |
| Ràng buộc cho AI agent | [SOUL.md](../SOUL.md) |
| Viết test, mức rủi ro PR, baseline hồi quy, CI | [TESTING.md](TESTING.md) |
| Bộ skill, agent và cấu hình Claude Code của nhóm | [.claude/README.md](../.claude/README.md) |
| Dữ liệu GeoJSON vùng cấm | [data/geo/README.md](../data/geo/README.md) |
| Ai phụ trách mô-đun nào | [.github/CODEOWNERS](../.github/CODEOWNERS) |
| ADR 0001: chọn số tone SRS K = 1632 (TS 38.211) | [adr/0001-srs-tones.md](adr/0001-srs-tones.md) |

Thư mục dùng khi có nội dung:

| Thư mục | Chứa |
|---|---|
| `docs/design/` | Thiết kế thuật toán, giao diện giữa mô-đun: `YYYY-MM-DD-<chủ-đề>-design.md` |
| `docs/adr/` | Ghi lại quyết định và lý do: `NNNN-<tên>.md` |
| `docs/architecture/` | Sơ đồ C4 (Mermaid), sơ đồ tương tác trong `interactive/` |
| `docs/plans/` | Kế hoạch làm việc của từng người, **không commit** |

Lỗi và việc cần làm: [GitHub Issues](https://github.com/F5-Harness/AirGuard-5G-PoC/issues). Kết quả test, review, số liệu: comment trong PR hoặc issue, không tạo file báo cáo trong repo.
