# Nhóm 13 – VR1 Phân quyền trong hệ thống quản lý cho thuê xe

Gói cuối kỳ gồm bốn phần giảng viên yêu cầu. Phạm vi thực hành là phân hệ tài khoản và phân quyền Admin, Staff, Customer. Mã chạy bằng Python 3.10 trở lên và SQLite, dùng thư viện chuẩn. Thiết kế giữa kỳ dùng MySQL. Bản thực hành giữ các bảng và quan hệ nghiệp vụ tương ứng trên SQLite.

| Phần | File |
| --- | --- |
| Requirement & Design | `13_VR1_Bao_cao_cuoi_ky.docx` (86 trang, mục lục tự động, ảnh chụp thật), `13_VR1_requirement_design.docx`, `Requirement_Design.md` |
| Source Code | `13_VR1_unit_test/vr1.py`, `schema.sql`, `web.py`, `demo.py` |
| Unit Test | `13_VR1_unit_test/tests/`, `run_tests.py`, `results/` |
| Release Notes | `Release_Notes.md` |

## Chạy nhanh

Mở Terminal trong thư mục `13_VR1_unit_test`. Chạy `python3 web.py --init-admin` để tạo Admin đầu tiên, rồi chạy `python3 web.py`. Mở `http://127.0.0.1:8000`. Chạy `python3 run_tests.py` để kiểm thử. Dữ liệu cục bộ nằm trong `13_VR1_unit_test/data/` và được bỏ qua khi đưa lên GitHub.

Đọc `Release_Notes.md` để biết chức năng đã triển khai, cách chạy chi tiết và các mục cần nhóm xác nhận trước khi nộp. Tài liệu giữa kỳ và báo cáo kiểm thử gốc được giữ làm bằng chứng phát triển.

Các ảnh minh chứng đã được nhúng trong `13_VR1_Bao_cao_cuoi_ky.docx`. Báo cáo trình bày 12 User Story, ma trận quyền, UML/ERD, thiết kế CSDL, giao diện chạy trên máy và hồ sơ 77 ca kiểm thử. Bảng đóng góp trong báo cáo chỉ phản ánh số liệu giữa kỳ; nhóm cần xác nhận tỷ lệ thực tế cuối kỳ trước khi nộp.
