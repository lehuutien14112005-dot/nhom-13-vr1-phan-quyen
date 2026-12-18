# Nhóm 13 – VR1 Phân quyền trong hệ thống quản lý cho thuê xe

Gói cuối kỳ gồm bốn phần giảng viên yêu cầu. Phạm vi thực hành là phân hệ tài khoản và phân quyền Admin, Staff, Customer. Mã chạy bằng Python 3.10 trở lên và SQLite, dùng thư viện chuẩn. Thiết kế giữa kỳ dùng MySQL. Bản thực hành giữ các bảng và quan hệ nghiệp vụ tương ứng trên SQLite.

| Phần | File |
| --- | --- |
| Requirement & Design | `13_VR1_Bao_cao_cuoi_ky.docx` (báo cáo cuối kỳ, mục lục tự động, ảnh chụp thật), `13_VR1_requirement_design.docx` (bản giữa kỳ), `Requirement_Design.md` |
| Source Code | `13_VR1_unit_test/vr1.py`, `schema.sql`, `web.py`, `demo.py` |
| Unit Test | `13_VR1_unit_test/tests/`, `run_tests.py`, `results/` |
| Release Notes | `Release_Notes.md` |

## Chạy nhanh

Mở Terminal trong thư mục `13_VR1_unit_test`. Trên macOS, chạy `python3 web.py --init-admin` để tạo Admin đầu tiên, rồi chạy `python3 web.py`. Trên Windows, thay `python3` bằng `py`. Mở `http://127.0.0.1:8000`. Chạy `python3 run_tests.py` (Windows: `py run_tests.py`) để kiểm thử. Dữ liệu cục bộ nằm trong `13_VR1_unit_test/data/` và được bỏ qua khi đưa lên GitHub.

Đọc `Release_Notes.md` để biết chức năng đã triển khai, cách chạy chi tiết và các mục cần nhóm xác nhận trước khi nộp. Tài liệu giữa kỳ và báo cáo kiểm thử gốc được giữ làm bằng chứng phát triển.

## Demo khi bảo vệ

1. Đăng nhập Admin, mở **Tài khoản**, tạo Staff và kiểm tra thao tác đổi vai trò/khóa tài khoản.
2. Đăng ký Customer, đăng nhập để xem **Danh mục xe** và **Hồ sơ của tôi**.
3. Đăng nhập Staff, mở **Khách hàng**, **Xe**, **Lập hợp đồng** và **Báo cáo cá nhân**. Nhập ID Customer vừa tạo khi lập hợp đồng.
4. Thử mở trực tiếp `/users` hoặc `/reports-all` bằng Staff: ứng dụng trả **403**. Customer thử mở `/users` cũng bị từ chối.
5. Đăng nhập lại Customer để xem **Hợp đồng của tôi**; chạy `python3 run_tests.py` (Windows: `py run_tests.py`) để trình bày kết quả kiểm thử.

Các ảnh minh chứng đã được nhúng trong `13_VR1_Bao_cao_cuoi_ky.docx`. Báo cáo trình bày 12 User Story, ma trận quyền, UML/ERD, thiết kế CSDL và giao diện chạy trên máy. Bộ kiểm thử hiện có 81 ca; kết quả chạy mới nhất nằm trong `13_VR1_unit_test/results/`. Bảng đóng góp trong báo cáo chỉ phản ánh số liệu giữa kỳ; nhóm cần xác nhận tỷ lệ thực tế cuối kỳ trước khi nộp.
