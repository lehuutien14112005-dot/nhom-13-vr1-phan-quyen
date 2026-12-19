# Requirement & Design – VR1 Phân quyền

## 1. Phạm vi và nguồn kế thừa

Tài liệu này tóm tắt thiết kế VR1 trong báo cáo cuối kỳ `13_VR1_Bao_cao_cuoi_ky.docx` và đối chiếu với mã nguồn. VR1 quản lý tài khoản, vai trò, phiên đăng nhập và kiểm soát truy cập của hệ thống cho thuê xe. Admin quản lý tài khoản, Staff vận hành trong phạm vi được cấp, Customer tự đăng ký và chỉ xem dữ liệu liên kết với tài khoản của mình. Các quyền dành cho phân hệ xe, giá, voucher, phụ tùng và cấu hình vẫn có trong danh mục để các phân hệ tương ứng tích hợp sau.

## 2. User Story và tiêu chí kiểm chứng

| US | Vai trò | Yêu cầu và tiêu chí chính | Hiện thực |
| --- | --- | --- | --- |
| US01 | Cả ba vai trò | Đăng nhập đúng tài khoản đang hoạt động, sai thông tin hoặc bị khóa bị từ chối | `login`, giao diện `/login` |
| US02 | Admin | Xem và tìm tài khoản, Staff/Customer bị từ chối | `list_users`, `/users` |
| US03 | Admin | Tạo và sửa tài khoản, email duy nhất, mật khẩu băm | `create_user`, `update_user`, `/users` |
| US04 | Admin | Đổi vai trò hợp lệ, hiệu lực từ yêu cầu tiếp theo | `change_access`, `/access` |
| US05 | Admin | Khóa/mở khóa, thu hồi phiên khi khóa | `change_access`, `/access` |
| US06 | Cả ba vai trò | Chỉ thấy chức năng được cấp | Trang chủ lọc theo `permissions` |
| US07 | Cả ba vai trò | Mỗi thao tác kiểm tra phiên, trạng thái và quyền | `require` tại lớp nghiệp vụ |
| US08 | Staff | Chỉ xem báo cáo gắn với tài khoản mình | `reports`, `/reports` |
| US09 | Cả ba vai trò | Đăng xuất và thu hồi phiên | `logout`, `/logout` |
| US10 | Khách chưa có tài khoản | Tự đăng ký Customer, chuẩn hóa email, kiểm tra đầu vào | `register`, `/register` |
| US11 | Customer | Xem danh mục xe, xem và sửa họ tên của mình | `vehicle_catalog`, `get_profile`, `update_profile` |
| US12 | Customer | Chỉ xem hợp đồng liên kết với tài khoản trong phiên | `contracts`, `/contracts` |

Đăng ký không cần hợp đồng. Họ tên sau khi bỏ khoảng trắng dài 1–120 ký tự, email hợp lệ dài tối đa 64 ký tự, mật khẩu ít nhất 8 ký tự và xác nhận trùng khớp. Email được chuyển về chữ thường. Quyền Customer do chương trình gán, biểu mẫu không được tự chọn vai trò. Admin cuối cùng đang hoạt động không thể bị khóa hoặc hạ vai trò.

## 3. Ma trận quyền VR1

| Thao tác | Admin | Staff | Customer |
| --- | --- | --- | --- |
| Xem/tạo/sửa tài khoản, gán vai trò, khóa/mở khóa | Có | Không | Không |
| Tra cứu xe nội bộ | Có | Có | Không |
| Xem khách hàng | Có | Có | Không |
| Lập hợp đồng liên kết Customer | Có | Có | Không |
| Xem báo cáo toàn cửa hàng | Có | Không | Không |
| Xem báo cáo cá nhân | Có | Chỉ của mình | Không |
| Tra cứu danh mục xe dành cho khách | Không | Không | Có |
| Xem/sửa họ tên hồ sơ | Không | Không | Chỉ của mình |
| Xem hợp đồng | Không | Không | Chỉ của mình |

Danh mục quyền trong mã còn có quyền quản lý xe, khách hàng, bảng giá, voucher, phụ tùng và cấu hình như bản giữa kỳ. Trong bản thực hành VR1, các quyền đó được lưu và kiểm tra, còn thao tác nghiệp vụ chi tiết của các phân hệ khác chưa có giao diện. Không dùng sự hiện diện của quyền trong CSDL làm bằng chứng rằng phân hệ đó đã hoàn thành.

## 4. UML luồng đăng nhập và kiểm tra quyền

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant W as Giao diện web
    participant S as VR1Service
    participant D as SQLite
    U->>W: Gửi email và mật khẩu
    W->>S: login(email, password)
    S->>D: Tìm tài khoản và trạng thái
    S-->>W: Phiên hoặc lỗi xác thực
    U->>W: Yêu cầu thao tác
    W->>S: Gọi phương thức nghiệp vụ với phiên
    S->>D: Kiểm tra trạng thái, vai trò, quyền
    alt Đủ quyền
        S-->>W: Dữ liệu được phép
    else Thiếu quyền
        S-->>W: AuthorizationError
    end
```

## 5. Cơ sở dữ liệu thực hành

```mermaid
erDiagram
    Roles ||--o{ Users : assigns
    Roles ||--o{ RolePermissions : grants
    Permissions ||--o{ RolePermissions : contains
    Users ||--o{ Sessions : owns
    Users ||--o{ Contracts : customer_id
    Users ||--o{ WorkReports : user_id
    Roles { int id_role PK string role_name UK }
    Users { int id_user PK int role_id FK string username UK string password_hash string full_name bool is_active }
    Permissions { string permission_code PK }
    RolePermissions { int role_id PK string permission_code PK }
    Sessions { string token PK int user_id FK }
    Contracts { int id_contract PK int customer_id FK string description }
    WorkReports { int id_report PK int user_id FK string content }
    Vehicles { int id_vehicle PK string model }
```

`../02_Source_Code/schema.sql` là lược đồ SQLite chạy thực tế. Báo cáo Word giữ thiết kế MySQL giữa kỳ để đối chiếu với bản thực hành SQLite. Khác biệt chủ yếu là kiểu dữ liệu, cú pháp SQL và khóa `permission_code` của bảng Permissions trong bản thực hành. Ràng buộc UNIQUE của `Users.username` xử lý đăng ký trùng email kể cả khi hai yêu cầu đến đồng thời. Kiểm tra Admin cuối cùng chạy trong giao dịch `BEGIN IMMEDIATE`.

## 6. Truy vết kiểm thử

Bộ 73 ca gốc `../03_Unit_Test/tests/test_vr1.py` liên kết mã TC01–TC73 với US01–US12. Tám ca HTTP trong `../03_Unit_Test/tests/test_web.py` kiểm tra đăng ký, truy cập trực tiếp URL, CSRF, tạo tài khoản, lập hợp đồng đúng phạm vi, đổi vai trò, khóa/mở khóa và đăng xuất. Đây là kiểm thử tích hợp giao diện, lớp nghiệp vụ và SQLite; `InputTests` mới là kiểm thử đơn vị thuần của các hàm đầu vào. Kết quả chạy thực tế được lưu trong `../03_Unit_Test/results/test_results.json` và `../03_Unit_Test/results/test_results.txt`.
