# Release Notes – Nhóm 13 VR1

## Thông tin nhóm và đóng góp

Bảng đầu giữ nguyên phân công và tỷ lệ trong báo cáo giữa kỳ để đối chiếu. Bảng thứ hai ghi tỷ lệ tham gia bài cuối kỳ theo thông tin Lê Hữu Tiến cung cấp; chi tiết công việc cuối kỳ của hai thành viên tham gia chưa được cung cấp.

| Thành viên | Công việc ghi trong báo cáo giữa kỳ | Tỷ lệ giữa kỳ |
| --- | --- | ---: |
| Nguyễn Hoàng Việt | Tổng quan, phạm vi, cơ sở lý thuyết | 25% |
| Lê Hữu Tiến | Phân tích nghiệp vụ, quyền Admin/Staff, đặc tả chức năng | 25% |
| Trương Công Hào Vấn | UML, luồng xử lý | 25% |
| Đỗ Thành Danh | CSDL, ERD, khóa, ràng buộc, kiến trúc | 5% |
| Đăng Công Hoài Linh | Chức năng Admin | 10% |
| Hồ Sĩ Quân | Chức năng Staff, đánh giá và báo cáo | 10% |

### Tham gia bài cuối kỳ (theo thông tin Lê Hữu Tiến cung cấp)

| Thành viên | Tình trạng | Tỷ lệ cuối kỳ |
| --- | --- | ---: |
| Nguyễn Hoàng Việt | Không tham gia bài cuối kỳ | 0% |
| Lê Hữu Tiến | Tham gia; chi tiết công việc cần bổ sung | 80% |
| Trương Công Hào Vấn | Không tham gia bài cuối kỳ | 0% |
| Đỗ Thành Danh | Không tham gia bài cuối kỳ | 0% |
| Đăng Công Hoài Linh | Tham gia; chi tiết công việc cần bổ sung | 20% |
| Hồ Sĩ Quân | Không tham gia bài cuối kỳ | 0% |

## Phiên bản cuối kỳ

Phần nghiệp vụ Python và SQLite kế thừa từ bài kiểm thử giữa kỳ. Bản này thêm giao diện web cục bộ bằng thư viện chuẩn Python. Admin có thể xem/tìm, tạo, sửa họ tên, đổi vai trò và khóa/mở khóa tài khoản. Staff xem xe, danh sách Customer, lập hợp đồng liên kết Customer và xem báo cáo cá nhân. Customer đăng ký, xem danh mục xe, xem/sửa họ tên và xem hợp đồng của mình. Mọi thao tác dữ liệu đi qua `VR1Service` để kiểm tra quyền. Mật khẩu được băm PBKDF2-HMAC-SHA256 với salt ngẫu nhiên. Giao diện thoát nội dung HTML, dùng cookie HttpOnly/SameSite và mã CSRF cho biểu mẫu sau đăng nhập. Máy chủ chỉ lắng nghe `127.0.0.1`.

Các dữ liệu xe, báo cáo và hợp đồng chi tiết do phân hệ khác cung cấp hoặc được nhập qua bản demo. Bản này tập trung vào VR1 và không trình bày các quyền chưa có nghiệp vụ tương ứng như chức năng đã hoàn thành.

## Cài đặt và chạy

1. Cài Python 3.10 trở lên. Không cần cài thư viện ngoài.
2. Mở Terminal tại thư mục `02_Source_Code`.
3. Chạy `python3 web.py --init-admin`. Nhập email, họ tên và mật khẩu ít nhất 8 ký tự cho Admin đầu tiên. Mỗi CSDL chỉ cho phép bước này một lần.
4. Chạy `python3 web.py` rồi mở `http://127.0.0.1:8000`.
5. Đăng nhập bằng Admin vừa tạo. Dùng giao diện để tạo Staff, hoặc tự đăng ký Customer.
6. Mở Terminal khác tại `03_Unit_Test`, chạy `python3 run_tests.py` để kiểm thử và cập nhật `results/test_results.json`, `results/test_results.txt` cùng báo cáo HTML.

Trên Windows, dùng `py` thay `python3`. Dữ liệu chạy thật được lưu trong `02_Source_Code/data/vr1.sqlite3`. Để trình bày nhanh không tạo dữ liệu lâu dài, chạy `python3 demo.py`.

## Kết quả và việc cần xác nhận

Lần kiểm thử mới nhất trên máy ghi nhận **81 test methods, 0 failure, 0 error** gồm 73 ca nghiệp vụ/đầu vào và 8 ca HTTP. Thời điểm, môi trường và kết quả từng ca nằm trong `../03_Unit_Test/results/test_results.json`. Trưởng nhóm cần bổ sung chi tiết công việc cuối kỳ của Tiến và Linh, đồng thời cập nhật link GitHub vào biểu mẫu do cô cung cấp. Việc nộp biểu mẫu là một bước riêng sau khi kiểm tra repository công khai.

## Cập nhật giao diện AutoFleet VR1

Bản FINAL bổ sung bố cục navy–trắng–xám, trang đăng nhập/đăng ký có thương hiệu AutoFleet, sidebar theo quyền, badge vai trò, tìm kiếm/lọc tài khoản, ma trận quyền đọc từ CSDL và trang từ chối 403. Các trang xe, khách hàng, hợp đồng chỉ minh họa kiểm soát truy cập. Không đổi lớp nghiệp vụ hoặc lược đồ SQLite.
