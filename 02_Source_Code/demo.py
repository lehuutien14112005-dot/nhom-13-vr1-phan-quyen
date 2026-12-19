"""Chạy minh họa các chức năng của phân hệ, dữ liệu chỉ tồn tại trong lần chạy."""
from vr1 import VR1Service, AuthorizationError


def main():
    app = VR1Service()
    try:
        app.bootstrap_admin('admin@example.com', 'AdminDemo123', 'Quản trị viên')
        admin = app.login('admin@example.com', 'AdminDemo123')
        staff_id = app.create_user(admin, 'Nhân viên', 'staff@example.com', 'StaffDemo123', 2)
        customer_id = app.register('Lê Hữu Tiến', 'tien@example.com', 'Customer123', 'Customer123', role_id=1)
        customer = app.login('tien@example.com', 'Customer123')
        staff = app.login('staff@example.com', 'StaffDemo123')
        print('1. Customer đăng ký thành công, quyền nhận được:', sorted(app.permissions(customer)))
        print('2. Hồ sơ cá nhân:', app.get_profile(customer))
        app.create_contract(staff, customer_id, 'Thuê Honda Vision')
        print('3. Hợp đồng đã liên kết:', app.contracts(customer))
        try:
            app.list_users(customer)
        except AuthorizationError as error:
            print('4. Customer gọi chức năng quản trị bị chặn:', error)
        app.change_access(admin, staff_id, role_id=3)
        print('5. Staff được đổi thành Customer, quyền mới:', sorted(app.permissions(staff)))
        app.logout(customer)
        print('6. Đã đăng xuất Customer.')
    finally:
        app.close()


if __name__ == '__main__':
    main()
