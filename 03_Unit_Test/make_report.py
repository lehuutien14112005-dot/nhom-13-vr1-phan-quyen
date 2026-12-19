"""Tạo báo cáo HTML tự chứa từ kết quả chạy thực tế."""
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build_report(data):
    rows = []
    cases = sorted(data['cases'], key=lambda item: item['description'].split(' | ')[0])
    for case in cases:
        parts = case['description'].split(' | ', 2)
        number, story, expected = parts if len(parts) == 3 else ('', '', case['description'])
        values = (number, story, expected, case['test'].split('.')[-1], case['status'])
        rows.append('<tr>' + ''.join(f'<td>{escape(str(value))}</td>' for value in values) + '</tr>')
    passed = data['total'] - data['failures'] - data['errors'] - data['skipped']
    status = 'ĐẠT' if data['successful'] and not data['skipped'] else 'CẦN KIỂM TRA'
    details = ''.join('<pre>' + escape(case['detail']) + '</pre>' for case in cases if case['detail'])
    content = f'''<!doctype html><html lang="vi"><meta charset="utf-8">
<title>Nhóm 13 VR1 Báo cáo unit test</title>
<style>
body{{font:16px/1.6 Georgia,serif;color:#18232e;max-width:1100px;margin:40px auto;padding:0 24px}}
h1{{font-size:29px;color:#101820}}h2{{font-size:22px;margin-top:32px}}
table{{border-collapse:collapse;width:100%;font:14px/1.5 Arial,sans-serif;margin:20px 0}}
th,td{{border:1px solid #aab4be;padding:9px;text-align:left;vertical-align:top}}th{{background:#edf2f5}}
pre{{white-space:pre-wrap;background:#f2f4f6;padding:16px;font:13px/1.6 monospace}}
td{{overflow-wrap:anywhere}}td:nth-child(4){{max-width:240px}}a{{color:#175a87}}
.summary{{padding:18px;background:#edf5f0}}
@media print{{body{{margin:0;max-width:none;font-size:11pt}}h2{{break-after:avoid}}tr,pre{{break-inside:avoid}}thead{{display:table-header-group}}}}
</style>
<h1>Báo cáo thực hành sử dụng unittest để viết test scripts cho phân hệ VR1</h1>
<p><b>Môn học</b> Công nghệ phần mềm<br><b>Nhóm</b> 13<br><b>Đề tài</b> Hệ thống quản lý cho thuê xe — phân hệ phân quyền VR1<br><b>Giảng viên</b> TS. Vũ Thị Trà</p>
<h2>1 Mục tiêu và phạm vi thực hiện</h2>
<p>Xây dựng chương trình nghiệp vụ và test scripts dựa trên 12 User Story trong báo cáo phân tích thiết kế VR1. Các test tự động đối chiếu kết quả thực tế với tiêu chí chấp nhận về đăng ký, xác thực, phân quyền và phạm vi dữ liệu cá nhân.</p>
<p>Chương trình gồm lớp VR1Service, giao diện web cục bộ, các hàm kiểm tra đầu vào, cơ sở dữ liệu SQLite, bộ unittest và demo.py. Bài thực hành tập trung vào phân hệ phân quyền. Bàn giao xe, tất toán và tính giá thuộc phần phát triển tiếp của hệ thống.</p>
<h2>2 Công cụ và quyết định triển khai</h2>
<p>Chọn Python 3.10 trở lên và unittest trong thư viện chuẩn. TestCase tổ chức ca kiểm thử, setUp chuẩn bị dữ liệu, addCleanup đóng kết nối và assert kiểm tra kết quả. unittest.mock.patch mô phỏng lỗi xử lý mật khẩu ở TC72.</p>
<p>Bản thiết kế trước dùng MySQL 8. Bản thực hành chọn SQLite để chạy trực tiếp với Python. Giữ các bảng Users, Roles, Permissions và RolePermissions, dùng permission_code làm khóa của Permissions và khóa ngoại trong RolePermissions. Bổ sung Sessions, Contracts, WorkReports và Vehicles để kiểm tra phiên và phạm vi dữ liệu. Các ràng buộc SQLite được kiểm tra trực tiếp. Phiên bản MySQL cần được kiểm thử khi tích hợp.</p>
<p>Email theo định dạng ASCII thông dụng với miền có dấu chấm, dài tối đa 64 ký tự, được trim và chuyển sang chữ thường. Họ tên dài 1–120 ký tự sau trim, mật khẩu tối thiểu 8 ký tự và xác nhận khớp. Đăng ký tự gán Customer hoạt động, bỏ qua trường vai trò và trạng thái gửi thêm. Hồ sơ Customer chỉ cho phép sửa họ tên.</p>
<p>Mật khẩu dùng PBKDF2-HMAC-SHA256 600000 vòng và salt ngẫu nhiên 16 byte, xác minh bằng hmac.compare_digest. Token ngẫu nhiên được tra lại cùng trạng thái tài khoản và vai trò ở mỗi lần thao tác. Đăng xuất xóa token. Khóa tài khoản thu hồi mọi phiên của tài khoản đó. Phiên trong bài thực hành có hiệu lực đến khi đăng xuất hoặc bị thu hồi. Hết hạn tự động và giới hạn số lần đăng nhập là các phần cần bổ sung khi phục vụ người dùng thực tế.</p>
<h2>3 Phương pháp và dữ liệu kiểm thử</h2>
<p>InputTests kiểm thử đơn vị các hàm kiểm tra đầu vào và xử lý mật khẩu. ServiceTests kiểm tra lớp nghiệp vụ với SQLite, gồm các ca tích hợp ràng buộc và đồng thời. WebTests gửi yêu cầu HTTP đến máy chủ cục bộ với database tạm để kiểm tra giao diện và phân quyền. Mỗi test tự chuẩn bị dữ liệu độc lập; hai ca đồng thời dùng hai kết nối vào một file database tạm rồi tự dọn.</p>
<p>Dữ liệu mẫu gồm một Admin, một Staff, hai Customer hoạt động và một Customer bị khóa, hai hợp đồng có chủ sở hữu khác nhau, hai báo cáo và một xe. Giá trị băm thật được tạo một lần cho dữ liệu mẫu. Hai ca đồng thời dùng hai worker bắt đầu cùng lúc qua threading.Barrier.</p>
<table><thead><tr><th>Nghiệp vụ</th><th>User Story</th><th>Ca kiểm thử</th></tr></thead><tbody>
<tr><td>Chuẩn hóa, giá trị biên, mật khẩu</td><td>US01 US03 US10</td><td>TC01–TC12</td></tr>
<tr><td>Đăng ký Customer</td><td>US10 US12</td><td>TC13–TC17, TC69, TC72</td></tr>
<tr><td>Đăng nhập và phiên</td><td>US01 US05 US09</td><td>TC18–TC25</td></tr>
<tr><td>Ma trận và kiểm tra quyền</td><td>US06 US07</td><td>TC26–TC29, TC65, TC73</td></tr>
<tr><td>Quản lý tài khoản, Admin cuối cùng và CSDL</td><td>US02–US05 US07</td><td>TC30–TC48, TC66–TC68, TC70–TC71</td></tr>
<tr><td>Hồ sơ, hợp đồng và danh mục xe</td><td>US11 US12</td><td>TC49–TC58, TC64</td></tr>
<tr><td>Báo cáo</td><td>US08</td><td>TC59–TC63</td></tr></tbody></table>
<p>Phân lớp tương đương sử dụng dữ liệu hợp lệ và không hợp lệ. Giá trị biên gồm email 64/65 ký tự, họ tên 1/120/121 ký tự và mật khẩu 7/8 ký tự. Kiểm thử phủ định xác nhận từ chối vượt quyền. TC69 kiểm tra trùng email đồng thời. TC70 kiểm tra hai Admin tự khóa đồng thời vẫn giữ một Admin hoạt động. TC48 và TC72 kiểm tra trạng thái khi thao tác thất bại.</p>
<h2>4 Kết quả thực thi</h2>
<div class="summary"><b>{status}</b><br>Tổng số test methods {data['total']}<br>Đạt {passed} — Fail {data['failures']} — Error {data['errors']} — Bỏ qua {data['skipped']}<br>Thời gian {data['duration_seconds']} giây<br>Python {escape(data['python'])}<br>Môi trường {escape(data['platform'])}<br>Thời điểm {escape(data['generated_at'])}</div>
<p>Kết quả lấy từ lệnh python3 run_tests.py. Log lưu ở results/test_results.txt, dữ liệu từng test ở results/test_results.json. Một test có thể chứa nhiều subTest cho các bộ dữ liệu. Tổng số nêu trên là số phương thức kiểm thử. Bài thực hành chưa đo phần trăm bao phủ dòng và nhánh.</p>
<table><thead><tr><th>Mã</th><th>User Story</th><th>Điều kiện và kết quả mong đợi</th><th>Test script</th><th>Kết quả</th></tr></thead><tbody>{''.join(rows)}</tbody></table>{details}
<h2>5 Cách chạy và trình bày bài</h2>
<p>Mở Terminal tại 02_Source_Code để chạy demo, sau đó mở Terminal tại 03_Unit_Test để chạy kiểm thử. Trên Windows có thể thay python3 bằng py.</p>
<pre>cd 02_Source_Code
python3 demo.py
cd ../03_Unit_Test
python3 run_tests.py</pre>
<p>demo.py thực hiện tạo Admin, đăng ký Customer, lập và xem hợp đồng, chặn truy cập quản trị, thay vai trò và đăng xuất. Dữ liệu demo nằm trong bộ nhớ của lần chạy. run_tests.py cập nhật log, JSON và báo cáo HTML này. Mở báo cáo bằng trình duyệt và dùng chức năng in để xuất PDF.</p>
<p>Khi trình bày, giải thích Arrange–Act–Assert bằng TC13, kiểm tra ngoại lệ bằng TC32, giá trị biên bằng TC03–TC04, đồng thời bằng TC69–TC70. Có thể chạy riêng một test như sau.</p>
<pre>python3 -m unittest tests.test_vr1.ServiceTests.test_staff_cannot_list_accounts -v</pre>
<h2>6 Đánh giá và hướng phát triển</h2>
<p>Kết quả ghi nhận trong phạm vi các ca và môi trường nêu trên. Giao diện web cục bộ có kiểm thử HTTP cho các luồng quan trọng; chưa có kiểm thử trình duyệt tự động hoặc đánh giá sử dụng thực tế. Các quyền quản lý xe, giá và cấu hình được kiểm tra qua tập quyền khởi tạo; nghiệp vụ tương ứng chưa được triển khai. Thử nghiệm đồng thời hiện bao gồm hai yêu cầu mỗi tình huống và chưa đánh giá tải lớn.</p>
<h2>Tài liệu tham khảo</h2><ol>
<li>Python Software Foundation. unittest. <a href="https://docs.python.org/3/library/unittest.html">https://docs.python.org/3/library/unittest.html</a></li>
<li>Python Software Foundation. sqlite3. <a href="https://docs.python.org/3/library/sqlite3.html">https://docs.python.org/3/library/sqlite3.html</a></li>
<li>OWASP Foundation. Password Storage Cheat Sheet. <a href="https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html">https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html</a></li>
<li>Nhóm 13. Báo cáo cuối kỳ VR1, file ../01_Requirement_Design/13_VR1_Bao_cao_cuoi_ky.docx.</li></ol></html>'''
    (ROOT / '13_VR1_bao_cao_unit_test.html').write_text(content, encoding='utf-8')
