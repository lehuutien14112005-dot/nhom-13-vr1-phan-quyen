# Nhóm 13 – VR1 Phân quyền trong hệ thống quản lý cho thuê xe

Gói cuối kỳ gồm bốn phần theo yêu cầu của giảng viên. VR1 là phân hệ đăng nhập, tài khoản và kiểm tra quyền cho Admin, Staff, Customer trong hệ thống cho thuê xe trực tuyến. Gói chưa triển khai thanh toán, tính giá hoặc bàn giao xe.

| Thư mục | Nội dung |
| --- | --- |
| `01_Requirement_Design/` | Báo cáo Word cuối kỳ và bản tóm tắt thiết kế |
| `02_Source_Code/` | Mã nguồn chạy độc lập với Python 3.10+ và SQLite |
| `03_Unit_Test/` | Mã unittest, kết quả TXT/JSON và báo cáo HTML từ lần chạy thật |
| `04_Release_Notes/` | Thông tin nhóm, tỷ lệ cuối kỳ, giới hạn và hướng dẫn |

## Chạy ứng dụng

Mở Terminal hoặc Command Prompt trong `02_Source_Code`:

- macOS: `python3 web.py --init-admin`, sau đó `python3 web.py`.
- Windows: `py web.py --init-admin`, sau đó `py web.py`.

Lần đầu nhập email, mật khẩu từ 8 ký tự và họ tên của Admin. Mở `http://127.0.0.1:8000`. Admin tạo Staff tại trang **Tài khoản**; Customer tự đăng ký. Dữ liệu khi chạy được lưu trong `02_Source_Code/data/`. Bản tải từ GitHub không kèm database hay tài khoản của máy này; lần đầu cần tạo Admin.

## Chạy kiểm thử

Mở Terminal hoặc Command Prompt trong `03_Unit_Test`:

- macOS: `python3 run_tests.py`.
- Windows: `py run_tests.py`.

Lệnh cập nhật `results/test_results.txt`, `results/test_results.json` và `13_VR1_bao_cao_unit_test.html`. Mã test tự tìm mã nguồn trong `../02_Source_Code`, không cần sửa đường dẫn. Trên macOS có thể mở `Chay_kiem_thu.command`.

## Trình bày nhanh

Đăng nhập Admin để quản lý tài khoản; đăng nhập Staff để xem xe, khách hàng, lập hợp đồng và thử mở `/users` để thấy lỗi 403; đăng nhập Customer để xem hồ sơ và hợp đồng của mình. Chạy kiểm thử để xem kết quả thực tế. Tỷ lệ đóng góp cuối kỳ do Lê Hữu Tiến cung cấp nằm trong `04_Release_Notes/Release_Notes.md`; chi tiết công việc của hai người tham gia cần bổ sung.

## Giao diện AutoFleet VR1

Giao diện responsive có sidebar, badge vai trò, lọc tài khoản theo email/vai trò, ma trận quyền đọc từ CSDL và trang 403. Nghiệp vụ và phân quyền vẫn được kiểm tra ở backend.
