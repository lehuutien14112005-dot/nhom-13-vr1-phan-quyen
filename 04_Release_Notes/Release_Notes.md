# Release Notes – Nhóm 13 VR1

## Thông tin nhóm và đóng góp

Tỷ lệ dưới đây theo phân bổ Lê Hữu Tiến cung cấp. Các việc kiểm tra trước khi nộp được phân công cho Việt, Vấn, Danh và Quân; kết quả thực hiện cần nhóm xác nhận.

### Tham gia bài cuối kỳ (theo thông tin Lê Hữu Tiến cung cấp)

| Thành viên | Phần việc cuối kỳ | Tỷ lệ cuối kỳ |
| --- | --- | ---: |
| Nguyễn Hoàng Việt | Được phân công tải bài về máy khác, chạy web và test | 10% |
| Lê Hữu Tiến | Phụ trách chính; tổng hợp và kiểm tra gói sản phẩm, quản lý bản nộp | 50% |
| Trương Công Hào Vấn | Được phân công kiểm tra ba vai trò và ghi kết quả | 10% |
| Đỗ Thành Danh | Được phân công thử demo và kiểm tra link nộp | 5% |
| Đăng Công Hoài Linh | Chạy web, kiểm tra ba vai trò Admin/Staff/Customer và rà soát báo cáo | 20% |
| Hồ Sĩ Quân | Được phân công soát báo cáo | 5% |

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

Lần kiểm thử mới nhất trên máy ghi nhận **81 test methods, 0 failure, 0 error** gồm 73 ca nghiệp vụ/đầu vào và 8 ca HTTP. Thời điểm, môi trường và kết quả từng ca nằm trong `../03_Unit_Test/results/test_results.json`. Trưởng nhóm cần cập nhật link GitHub vào biểu mẫu do cô cung cấp. Việc nộp biểu mẫu là một bước riêng sau khi kiểm tra repository công khai.

## Cập nhật giao diện AutoFleet VR1

Bản FINAL bổ sung bố cục navy–trắng–xám, trang đăng nhập/đăng ký có thương hiệu AutoFleet, sidebar theo quyền, badge vai trò, tìm kiếm/lọc tài khoản, ma trận quyền đọc từ CSDL và trang từ chối 403. Các trang xe, khách hàng, hợp đồng chỉ minh họa kiểm soát truy cập. Không đổi lớp nghiệp vụ hoặc lược đồ SQLite.
