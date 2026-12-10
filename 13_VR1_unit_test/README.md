# Bài thực hành unit test VR1 của Nhóm 13

Bài tập môn Công nghệ phần mềm, đề tài hệ thống quản lý cho thuê xe, phân hệ phân quyền VR1. Bài gồm chương trình nghiệp vụ, test scripts bằng Python unittest, báo cáo và kết quả chạy thực tế.

## Chạy trên Mac

Cài Python 3.10 trở lên nếu máy chưa có. Bộ mã sử dụng thư viện chuẩn của Python. Mở Terminal trong thư mục này rồi chạy các lệnh sau.

```sh
python3 demo.py
python3 run_tests.py
python3 web.py --init-admin
python3 web.py
```

Có thể nhấp đúp `Chay_kiem_thu.command` trên Mac. Nếu macOS yêu cầu cấp quyền mở tệp tải về, dùng các lệnh Terminal phía trên.

Trên Windows, dùng `py demo.py` và `py run_tests.py`.

## Xem bài và kết quả

- `13_VR1_bao_cao_unit_test.html` là báo cáo đầy đủ, mở bằng Safari hoặc Chrome. Có thể in thành PDF bằng Cmd+P.
- `vr1.py` là chương trình nghiệp vụ.
- `web.py` là giao diện web cục bộ tại `http://127.0.0.1:8000`.
- `schema.sql` tạo các bảng SQLite.
- `tests/test_vr1.py` chứa 73 test scripts gốc, mỗi test có mã TC và User Story tương ứng.
- `tests/test_web.py` chứa 4 ca kiểm thử giao diện HTTP.
- `demo.py` minh họa đăng ký, đăng nhập, phân quyền, hợp đồng và đăng xuất.
- `run_tests.py` chạy các test, ghi log và JSON, cập nhật báo cáo HTML.
- `make_report.py` tạo báo cáo từ kết quả của lần chạy thật.
- `results/test_results.txt` lưu log unittest.
- `results/test_results.json` lưu kết quả có cấu trúc, môi trường và thời điểm chạy.

Chạy bằng lệnh chuẩn của unittest cũng được.

```sh
python3 -m unittest discover -s tests -v
```

Lệnh này in kết quả ra Terminal. Dùng `run_tests.py` để cập nhật các file báo cáo. Mã thoát là 0 khi bộ test thành công và 1 khi có test lỗi.

## Thuyết trình nhanh

1. Nêu mục tiêu kiểm thử đăng ký, đăng nhập và phân quyền theo 12 User Story VR1.
2. Mở `tests/test_vr1.py`, chỉ ra `TestCase`, `setUp`, `addCleanup`, `assertEqual` và `assertRaises`.
3. Giải thích TC13 theo Arrange–Act–Assert. Dữ liệu chuẩn bị trong setUp, thao tác là register và assert đối chiếu tài khoản đã tạo với kết quả mong đợi.
4. Chạy `python3 run_tests.py`, chỉ ra tổng số test, dòng OK và kết quả từng test.
5. Minh họa TC32 về Staff bị chặn quản lý tài khoản và TC14 về không tự gán vai trò Admin khi đăng ký.
6. Giải thích TC69 xử lý email trùng đồng thời bằng UNIQUE và TC70 giữ Admin cuối cùng bằng giao dịch BEGIN IMMEDIATE.

Chạy riêng test Staff vượt quyền như sau.

```sh
python3 -m unittest tests.test_vr1.ServiceTests.test_staff_cannot_list_accounts -v
```

## Các lựa chọn triển khai

Chọn Python unittest và SQLite để bài chạy trực tiếp với Python. Báo cáo thiết kế trước dùng MySQL. Bản thực hành dùng permission_code làm khóa thay cho id_permission ở bảng quyền. Mỗi tài khoản vẫn thuộc một trong ba vai trò, với số quyền Admin 19, Staff 5, Customer 4.

Phần nghiệp vụ được triển khai dưới dạng lớp Python và chương trình demo dòng lệnh. Bộ test gồm kiểm thử đơn vị các hàm và kiểm thử lớp nghiệp vụ với SQLite. Các ca về đồng thời và ràng buộc là kiểm thử tích hợp với database tạm. Báo cáo mô tả rõ phạm vi này.

Dữ liệu demo và test tự tạo riêng và tự dọn sau khi chạy. bootstrap_admin là thao tác thiết lập cục bộ, chỉ chạy khi chưa có tài khoản. Ví dụ tài khoản trong demo dùng thông tin giả phục vụ trình bày. Phiên tồn tại đến khi đăng xuất hoặc tài khoản bị khóa. Giao diện web cục bộ nằm trong `web.py`. Hết hạn phiên tự động, các nghiệp vụ xe và tài chính chi tiết thuộc bước phát triển tiếp.

## Nộp bài

Gói `13-VR1-unittest.zip` chứa toàn bộ mã, báo cáo HTML và log kiểm thử. Mở biểu mẫu theo liên kết trong thông báo của cô và điền thông tin nhóm theo các trường hiển thị. Nếu biểu mẫu cần link bài, tải file ZIP lên nơi chia sẻ của nhóm, bật quyền xem phù hợp rồi dán link. Nếu biểu mẫu nhận tệp, chọn file ZIP. Kiểm tra lại hướng dẫn và các trường bắt buộc trong biểu mẫu trước khi gửi.

Nguồn yêu cầu là ảnh thông báo “Sử dụng công cụ unit test để viết test scripts”. Ảnh nêu hạn 21 giờ ngày 18/11, phần chi tiết của biểu mẫu cần được đối chiếu khi nộp.
