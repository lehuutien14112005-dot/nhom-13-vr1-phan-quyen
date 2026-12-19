"""Test scripts dùng unittest, mỗi test độc lập và có tiêu chí mong đợi."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch

from vr1 import (
    VR1Service, AuthenticationError, AuthorizationError, ValidationError,
    hash_password, verify_password, normalize_email, validate_name, validate_password,
)


class InputTests(unittest.TestCase):
    def test_email_normalized(self):
        """TC01 | US10 | Bỏ khoảng trắng và chuyển email sang chữ thường."""
        self.assertEqual(normalize_email('  Tien@Example.COM '), 'tien@example.com')

    def test_email_invalid_formats(self):
        """TC02 | US10 | Từ chối các email sai định dạng."""
        for value in ('', 'abc', 'a@', '@a.com', 'a b@c.com', 'a..b@c.com', '.a@c.com', 'a.@c.com', 'a@-c.com', None, 12):
            with self.subTest(email=value), self.assertRaises(ValidationError):
                normalize_email(value)

    def test_email_length_64(self):
        """TC03 | US10 | Chấp nhận email đúng 64 ký tự."""
        self.assertEqual(len(normalize_email('a' * 52 + '@example.com')), 64)

    def test_email_length_65(self):
        """TC04 | US10 | Từ chối email 65 ký tự."""
        with self.assertRaises(ValidationError):
            normalize_email('a' * 53 + '@example.com')

    def test_name_boundaries(self):
        """TC05 | US10 | Chấp nhận họ tên 1 và 120 ký tự sau chuẩn hóa."""
        for value in (' A ', 'Á' * 120):
            with self.subTest(value=value):
                self.assertEqual(validate_name(value), value.strip())

    def test_name_invalid(self):
        """TC06 | US10 | Từ chối họ tên rỗng, 121 ký tự và sai kiểu."""
        for value in ('', '   ', 'A' * 121, None, 3):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validate_name(value)

    def test_password_eight_characters(self):
        """TC07 | US10 | Chấp nhận mật khẩu đúng 8 ký tự."""
        self.assertIsNone(validate_password('12345678', '12345678'))

    def test_short_password(self):
        """TC08 | US10 | Từ chối mật khẩu dưới 8 ký tự hoặc sai kiểu."""
        for value in ('', '1234567', None, 12345678):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                validate_password(value, value)

    def test_confirmation_mismatch(self):
        """TC09 | US10 | Từ chối xác nhận mật khẩu khác nhau."""
        with self.assertRaises(ValidationError):
            validate_password('Password1', 'Password2')

    def test_password_round_trip(self):
        """TC10 | US01 US03 | Giá trị băm xác minh đúng và từ chối mật khẩu sai."""
        encoded = hash_password('Password1')
        self.assertNotIn('Password1', encoded)
        self.assertTrue(verify_password('Password1', encoded))
        self.assertFalse(verify_password('WrongPass', encoded))

    def test_random_salts(self):
        """TC11 | US03 | Cùng mật khẩu tạo hai giá trị băm khác nhau."""
        self.assertNotEqual(hash_password('Password1'), hash_password('Password1'))

    def test_malformed_hash(self):
        """TC12 | US01 | Giá trị băm sai định dạng không xác thực được."""
        for value in ('invalid', '', None, 'unknown$600000$aa$bb'):
            with self.subTest(value=value):
                self.assertFalse(verify_password('Password1', value))


class ServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Một giá trị băm thật dùng chung cho dữ liệu mẫu, mỗi test có DB riêng.
        cls.password_hash = hash_password('Password1')

    def setUp(self):
        self.app = VR1Service()
        self.addCleanup(self.app.close)
        self.seed(self.app)

    def seed(self, app):
        for user_id, role_id, name, active in (
            (1, 1, 'admin', 1), (2, 2, 'staff', 1), (3, 3, 'customer', 1),
            (4, 3, 'other', 1), (5, 3, 'locked', 0),
        ):
            app.db.execute('INSERT INTO Users VALUES (?, ?, ?, ?, ?, ?)',
                           (user_id, role_id, name + '@example.com', self.password_hash, name, active))
            if active:
                app.db.execute('INSERT INTO Sessions VALUES (?, ?)', (name, user_id))
        app.db.execute("INSERT INTO Contracts(customer_id, description) VALUES (3, 'Hợp đồng A')")
        app.db.execute("INSERT INTO Contracts(customer_id, description) VALUES (4, 'Hợp đồng B')")
        app.db.execute("INSERT INTO WorkReports(user_id, content) VALUES (1, 'Admin report')")
        app.db.execute("INSERT INTO WorkReports(user_id, content) VALUES (2, 'Staff report')")
        app.db.execute("INSERT INTO Vehicles(model) VALUES ('Honda Vision')")

    def test_register_success(self):
        """TC13 | US10 | Đăng ký tạo Customer hoạt động và lưu mật khẩu băm."""
        user_id = self.app.register(' Tiến ', ' NEW@Example.com ', 'Password1', 'Password1')
        row = self.app.db.execute('SELECT * FROM Users WHERE id_user = ?', (user_id,)).fetchone()
        self.assertEqual((row['full_name'], row['username'], row['role_id'], row['is_active']),
                         ('Tiến', 'new@example.com', 3, 1))
        self.assertTrue(verify_password('Password1', row['password_hash']))

    def test_register_ignores_role_input(self):
        """TC14 | US10 | Gửi role_id Admin vẫn tạo vai trò Customer."""
        user_id = self.app.register('Khách', 'new@example.com', 'Password1', 'Password1', role_id=1, is_active=False)
        row = self.app.db.execute('SELECT role_id, is_active FROM Users WHERE id_user = ?', (user_id,)).fetchone()
        self.assertEqual(tuple(row), (3, 1))

    def test_duplicate_email(self):
        """TC15 | US10 | Email trùng sau chuẩn hóa bị từ chối, số tài khoản giữ nguyên."""
        with self.assertRaises(ValidationError):
            self.app.register('Khách', ' CUSTOMER@Example.com ', 'Password1', 'Password1')
        self.assertEqual(self.app.db.execute('SELECT COUNT(*) FROM Users').fetchone()[0], 5)

    def test_invalid_registration_no_insert(self):
        """TC16 | US10 | Đăng ký sai dữ liệu không tạo bản ghi."""
        for name, email, password, confirmation in (
            ('', 'new@example.com', 'Password1', 'Password1'),
            ('Khách', 'invalid', 'Password1', 'Password1'),
            ('Khách', 'new@example.com', '1234567', '1234567'),
            ('Khách', 'new@example.com', 'Password1', 'different'),
        ):
            with self.subTest(email=email, name=name), self.assertRaises(ValidationError):
                self.app.register(name, email, password, confirmation)
        self.assertEqual(self.app.db.execute('SELECT COUNT(*) FROM Users').fetchone()[0], 5)

    def test_register_without_contract(self):
        """TC17 | US10 US12 | Khách chưa có hợp đồng vẫn đăng ký và nhận danh sách rỗng."""
        self.app.register('Mới', 'new@example.com', 'Password1', 'Password1')
        token = self.app.login('new@example.com', 'Password1')
        self.assertEqual(self.app.contracts(token), [])

    def test_login_all_roles(self):
        """TC18 | US01 | Ba vai trò đăng nhập đúng và được cấp phiên."""
        for name in ('admin', 'staff', 'customer'):
            with self.subTest(role=name):
                token = self.app.login(name + '@example.com', 'Password1')
                self.assertTrue(self.app.permissions(token))

    def test_wrong_password(self):
        """TC19 | US01 | Sai mật khẩu bị từ chối và không tạo phiên."""
        before = self.app.db.execute('SELECT COUNT(*) FROM Sessions').fetchone()[0]
        with self.assertRaises(AuthenticationError):
            self.app.login('customer@example.com', 'WrongPass')
        self.assertEqual(self.app.db.execute('SELECT COUNT(*) FROM Sessions').fetchone()[0], before)

    def test_unknown_login(self):
        """TC20 | US01 | Email chưa tồn tại bị từ chối."""
        with self.assertRaises(AuthenticationError):
            self.app.login('missing@example.com', 'Password1')

    def test_locked_login(self):
        """TC21 | US01 US05 | Tài khoản bị khóa không đăng nhập được."""
        with self.assertRaises(AuthenticationError):
            self.app.login('locked@example.com', 'Password1')

    def test_invalid_email_login(self):
        """TC22 | US01 | Email đăng nhập sai định dạng trả lỗi xác thực."""
        with self.assertRaises(AuthenticationError):
            self.app.login('invalid', 'Password1')

    def test_logout_revokes_token(self):
        """TC23 | US09 | Đăng xuất khiến phiên cũ bị từ chối."""
        self.app.logout('customer')
        with self.assertRaises(AuthenticationError):
            self.app.get_profile('customer')

    def test_logout_twice(self):
        """TC24 | US09 | Đăng xuất lặp lại không gây lỗi."""
        self.app.logout('customer')
        self.app.logout('customer')
        self.assertIsNone(self.app.db.execute("SELECT 1 FROM Sessions WHERE token='customer'").fetchone())

    def test_invalid_session(self):
        """TC25 | US07 | Token giả bị từ chối trước khi truy cập tài khoản."""
        with self.assertRaises(AuthenticationError):
            self.app.list_users('fake-token')

    def test_admin_permission_set(self):
        """TC26 | US06 | Admin có đúng 19 quyền trong thiết kế."""
        expected = {'user.view', 'user.create', 'user.update', 'user.lock', 'user.assign_role',
                    'vehicle.view', 'vehicle.manage', 'vehicle.delete', 'customer.view',
                    'customer.manage', 'customer.delete', 'customer.blacklist', 'contract.manage',
                    'pricing.manage', 'voucher.manage', 'part.manage', 'report.all', 'report.own', 'settings.manage'}
        self.assertEqual(self.app.permissions('admin'), expected)

    def test_staff_permission_set(self):
        """TC27 | US06 | Staff có đúng 5 quyền trong thiết kế."""
        self.assertEqual(self.app.permissions('staff'),
                         {'vehicle.view', 'customer.view', 'customer.manage', 'contract.manage', 'report.own'})

    def test_customer_permission_set(self):
        """TC28 | US06 | Customer có đúng 4 quyền trong thiết kế."""
        self.assertEqual(self.app.permissions('customer'),
                         {'vehicle.catalog.view', 'profile.view.own', 'profile.update.own', 'contract.view.own'})

    def test_unknown_permission_denied(self):
        """TC29 | US07 | Mã quyền không tồn tại bị từ chối."""
        with self.assertRaises(AuthorizationError):
            self.app.require('admin', 'unknown.permission')

    def test_admin_lists_accounts(self):
        """TC30 | US02 | Admin xem danh sách không chứa password_hash."""
        rows = self.app.list_users('admin')
        self.assertEqual(len(rows), 5)
        self.assertNotIn('password_hash', rows[0])

    def test_search_account(self):
        """TC31 | US02 | Tìm tài khoản theo tên đăng nhập."""
        self.assertEqual([r['id_user'] for r in self.app.list_users('admin', ' STAFF ')], [2])

    def test_staff_cannot_list_accounts(self):
        """TC32 | US02 US07 | Staff gọi trực tiếp chức năng quản lý bị từ chối."""
        with self.assertRaises(AuthorizationError):
            self.app.list_users('staff')

    def test_customer_cannot_list_accounts(self):
        """TC33 | US02 US07 | Customer không được xem danh sách tài khoản."""
        with self.assertRaises(AuthorizationError):
            self.app.list_users('customer')

    def test_admin_creates_staff(self):
        """TC34 | US03 | Admin tạo được tài khoản Staff."""
        user_id = self.app.create_user('admin', 'Staff mới', 'new@example.com', 'Password1', 2)
        self.assertEqual(self.app.db.execute('SELECT role_id FROM Users WHERE id_user=?', (user_id,)).fetchone()[0], 2)

    def test_unauthorized_create(self):
        """TC35 | US03 US07 | Staff và Customer không được tạo tài khoản quản trị."""
        for token in ('staff', 'customer'):
            with self.subTest(token=token), self.assertRaises(AuthorizationError):
                self.app.create_user(token, 'Mới', 'new@example.com', 'Password1', 1)
        self.assertEqual(len(self.app.list_users('admin')), 5)

    def test_invalid_role(self):
        """TC36 | US03 US04 | Từ chối mã vai trò không tồn tại và sai kiểu."""
        for role in (0, 4, '1', True):
            with self.subTest(role=role), self.assertRaises(ValidationError):
                self.app.create_user('admin', 'Mới', 'new@example.com', 'Password1', role)

    def test_admin_updates_user(self):
        """TC37 | US03 | Admin sửa họ tên tài khoản."""
        self.app.update_user('admin', 2, ' Staff mới ')
        self.assertEqual(self.app.list_users('admin', 'staff')[0]['full_name'], 'Staff mới')

    def test_staff_cannot_update_user(self):
        """TC38 | US03 | Staff không được sửa tài khoản người dùng."""
        with self.assertRaises(AuthorizationError):
            self.app.update_user('staff', 3, 'Đổi tên')

    def test_role_change_immediate(self):
        """TC39 | US04 | Quyền mới có hiệu lực ở yêu cầu tiếp theo với cùng token."""
        self.app.change_access('admin', 2, role_id=3)
        with self.assertRaises(AuthorizationError):
            self.app.require('staff', 'contract.manage')
        self.assertEqual(self.app.get_profile('staff')['id_user'], 2)

    def test_staff_cannot_assign_role(self):
        """TC40 | US04 | Staff không tự nâng vai trò Admin."""
        with self.assertRaises(AuthorizationError):
            self.app.change_access('staff', 2, role_id=1)
        self.assertEqual(len(self.app.permissions('staff')), 5)

    def test_lock_revokes_current_session(self):
        """TC41 | US05 | Khóa tài khoản làm phiên hiện tại bị từ chối."""
        self.app.change_access('admin', 3, is_active=False)
        with self.assertRaises(AuthenticationError):
            self.app.get_profile('customer')

    def test_unlock_allows_new_login(self):
        """TC42 | US05 | Mở khóa cho phép đăng nhập lại."""
        self.app.change_access('admin', 5, is_active=True)
        self.assertTrue(self.app.login('locked@example.com', 'Password1'))

    def test_unlock_does_not_restore_old_session(self):
        """TC43 | US05 | Mở khóa vẫn cần đăng nhập lại sau khi phiên đã bị thu hồi."""
        self.app.change_access('admin', 3, is_active=False)
        self.app.change_access('admin', 3, is_active=True)
        with self.assertRaises(AuthenticationError):
            self.app.get_profile('customer')

    def test_last_admin_cannot_be_locked(self):
        """TC44 | US05 US07 | Giữ ít nhất một Admin hoạt động khi khóa."""
        with self.assertRaises(ValidationError):
            self.app.change_access('admin', 1, is_active=False)
        self.assertEqual(len(self.app.permissions('admin')), 19)

    def test_last_admin_cannot_be_demoted(self):
        """TC45 | US04 US07 | Không đổi vai trò của Admin hoạt động cuối cùng."""
        with self.assertRaises(ValidationError):
            self.app.change_access('admin', 1, role_id=2)
        self.assertEqual(len(self.app.permissions('admin')), 19)

    def test_lock_one_of_two_admins(self):
        """TC46 | US05 | Cho phép khóa một Admin khi còn Admin hoạt động khác."""
        self.app.change_access('admin', 2, role_id=1)
        self.app.change_access('admin', 2, is_active=False)
        self.assertEqual(len(self.app.permissions('admin')), 19)

    def test_missing_user_rollback(self):
        """TC47 | US04 | Tài khoản không tồn tại trả lỗi và giao dịch được rollback."""
        with self.assertRaises(ValidationError):
            self.app.change_access('admin', 999, role_id=2)
        self.assertFalse(self.app.db.in_transaction)
        self.assertEqual(len(self.app.permissions('admin')), 19)

    def test_combined_access_failure_atomic(self):
        """TC48 | US04 US05 | Yêu cầu hạ vai trò và khóa Admin cuối cùng không ghi một phần."""
        with self.assertRaises(ValidationError):
            self.app.change_access('admin', 1, role_id=2, is_active=False)
        row = self.app.db.execute('SELECT role_id, is_active FROM Users WHERE id_user=1').fetchone()
        self.assertEqual(tuple(row), (1, 1))

    def test_profile_own(self):
        """TC49 | US11 | Customer xem đúng hồ sơ của mình."""
        self.assertEqual(self.app.get_profile('customer')['username'], 'customer@example.com')

    def test_profile_other_denied(self):
        """TC50 | US11 | Đổi mã chủ hồ sơ không xem được dữ liệu người khác."""
        with self.assertRaises(AuthorizationError):
            self.app.get_profile('customer', 4)

    def test_profile_update_name(self):
        """TC51 | US11 | Customer sửa được họ tên của mình."""
        self.app.update_profile('customer', ' Tiến ')
        self.assertEqual(self.app.get_profile('customer')['full_name'], 'Tiến')

    def test_profile_cannot_change_role(self):
        """TC52 | US11 | Gửi vai trò hoặc trạng thái qua hồ sơ bị từ chối toàn bộ."""
        with self.assertRaises(ValidationError):
            self.app.update_profile('customer', 'Tên mới', role_id=1, is_active=False)
        self.assertEqual(self.app.get_profile('customer')['full_name'], 'customer')
        self.assertEqual(len(self.app.permissions('customer')), 4)

    def test_update_other_profile_denied(self):
        """TC53 | US11 | Customer không sửa được họ tên tài khoản khác."""
        with self.assertRaises(AuthorizationError):
            self.app.update_profile('customer', 'Tên mới', owner_id=4)
        self.assertEqual(self.app.get_profile('other')['full_name'], 'other')

    def test_contracts_filtered_by_session(self):
        """TC54 | US12 | Danh sách hợp đồng chỉ chứa dữ liệu của Customer trong phiên."""
        rows = self.app.contracts('customer')
        self.assertEqual([r['description'] for r in rows], ['Hợp đồng A'])
        self.assertTrue(all(r['customer_id'] == 3 for r in rows))

    def test_other_contracts_denied(self):
        """TC55 | US12 | Customer không xem được hợp đồng của người khác."""
        with self.assertRaises(AuthorizationError):
            self.app.contracts('customer', 4)

    def test_customer_cannot_create_contract(self):
        """TC56 | US12 US07 | Customer chỉ đọc, gọi tạo hợp đồng bị từ chối."""
        with self.assertRaises(AuthorizationError):
            self.app.create_contract('customer', 3, 'Hợp đồng mới')
        self.assertEqual(len(self.app.contracts('customer')), 1)

    def test_staff_creates_linked_contract(self):
        """TC57 | US07 US12 | Staff lập hợp đồng liên kết tài khoản Customer."""
        self.app.create_contract('staff', 3, 'Hợp đồng mới')
        self.assertEqual(len(self.app.contracts('customer')), 2)

    def test_contract_invalid_customer(self):
        """TC58 | US12 | Hợp đồng từ chối liên kết Staff hoặc tài khoản không tồn tại."""
        for owner in (2, 999):
            with self.subTest(owner=owner), self.assertRaises(ValidationError):
                self.app.create_contract('staff', owner, 'Hợp đồng mới')
        self.assertEqual(self.app.db.execute('SELECT COUNT(*) FROM Contracts').fetchone()[0], 2)

    def test_staff_report_own(self):
        """TC59 | US08 | Staff chỉ nhận báo cáo gắn với tài khoản của mình."""
        self.assertEqual([r['user_id'] for r in self.app.reports('staff')], [2])

    def test_staff_report_other_denied(self):
        """TC60 | US08 | Đổi mã nhân viên không mở rộng quyền báo cáo cá nhân."""
        with self.assertRaises(AuthorizationError):
            self.app.reports('staff', owner_id=1)

    def test_staff_report_all_denied(self):
        """TC61 | US08 | Staff không có quyền báo cáo toàn cửa hàng."""
        with self.assertRaises(AuthorizationError):
            self.app.reports('staff', all_store=True)

    def test_admin_report_all(self):
        """TC62 | US08 | Admin xem được báo cáo toàn cửa hàng."""
        self.assertEqual(len(self.app.reports('admin', all_store=True)), 2)

    def test_customer_report_denied(self):
        """TC63 | US08 | Customer bị từ chối xem báo cáo nhân viên."""
        with self.assertRaises(AuthorizationError):
            self.app.reports('customer')

    def test_customer_catalog(self):
        """TC64 | US11 | Customer tra cứu danh mục xe dành cho khách."""
        self.assertEqual(self.app.vehicle_catalog('customer'), [{'id_vehicle': 1, 'model': 'Honda Vision'}])

    def test_permission_revocation_immediate(self):
        """TC65 | US06 US07 | Thay đổi tập quyền có hiệu lực ngay ở yêu cầu tiếp theo."""
        self.app.db.execute("DELETE FROM RolePermissions WHERE role_id=2 AND permission_code='contract.manage'")
        with self.assertRaises(AuthorizationError):
            self.app.create_contract('staff', 3, 'Hợp đồng mới')

    def test_sql_input_is_data(self):
        """TC66 | US02 | Chuỗi tìm kiếm có ký tự SQL được xử lý như dữ liệu."""
        self.assertEqual(self.app.list_users('admin', "' OR 1=1 --"), [])
        self.assertEqual(len(self.app.list_users('admin')), 5)

    def test_duplicate_role_permission_constraint(self):
        """TC67 | US07 | Khóa chính ghép ngăn gán trùng quyền cho vai trò."""
        with self.assertRaises(sqlite3.IntegrityError):
            self.app.db.execute("INSERT INTO RolePermissions VALUES (2, 'vehicle.view')")

    def test_user_role_foreign_key(self):
        """TC68 | US04 | Khóa ngoại từ chối vai trò không tồn tại."""
        with self.assertRaises(sqlite3.IntegrityError):
            self.app.db.execute('UPDATE Users SET role_id=99 WHERE id_user=2')

    def test_simultaneous_duplicate_registration(self):
        """TC69 | US10 | Hai kết nối đăng ký cùng email chỉ tạo một tài khoản."""
        with tempfile.TemporaryDirectory() as folder:
            database = str(Path(folder) / 'race.db')
            initial = VR1Service(database)
            initial.close()
            barrier = threading.Barrier(2)

            def register_once():
                app = VR1Service(database)
                try:
                    barrier.wait(timeout=10)
                    app.register('Khách', 'race@example.com', 'Password1', 'Password1')
                    return 'created'
                except ValidationError:
                    return 'duplicate'
                finally:
                    app.close()

            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(lambda _: register_once(), range(2)))
            self.assertCountEqual(outcomes, ['created', 'duplicate'])
            check = VR1Service(database)
            try:
                self.assertEqual(check.db.execute('SELECT COUNT(*) FROM Users').fetchone()[0], 1)
            finally:
                check.close()

    def test_concurrent_admin_protection(self):
        """TC70 | US04 US05 | Hai Admin tự khóa đồng thời vẫn còn một Admin hoạt động."""
        with tempfile.TemporaryDirectory() as folder:
            database = str(Path(folder) / 'admins.db')
            initial = VR1Service(database)
            self.seed(initial)
            initial.change_access('admin', 2, role_id=1)
            initial.close()
            barrier = threading.Barrier(2)

            def lock_self(item):
                token, user_id = item
                app = VR1Service(database)
                try:
                    barrier.wait(timeout=10)
                    app.change_access(token, user_id, is_active=False)
                    return 'locked'
                except ValidationError:
                    return 'protected'
                finally:
                    app.close()

            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(lock_self, [('admin', 1), ('staff', 2)]))
            self.assertCountEqual(outcomes, ['locked', 'protected'])
            check = VR1Service(database)
            try:
                count = check.db.execute('SELECT COUNT(*) FROM Users WHERE role_id=1 AND is_active=1').fetchone()[0]
                self.assertEqual(count, 1)
            finally:
                check.close()

    def test_bootstrap_once(self):
        """TC71 | US03 | Khởi tạo Admin đầu tiên đúng và từ chối chạy lại."""
        app = VR1Service()
        self.addCleanup(app.close)
        user_id = app.bootstrap_admin('admin@example.com', 'Password1', 'Admin')
        self.assertEqual(user_id, 1)
        with self.assertRaises(ValidationError):
            app.bootstrap_admin('second@example.com', 'Password1', 'Admin hai')
        self.assertEqual(app.db.execute('SELECT COUNT(*) FROM Users').fetchone()[0], 1)

    def test_failure_before_insert(self):
        """TC72 | US10 | Lỗi xử lý mật khẩu không để lại tài khoản dở dang."""
        with patch('vr1.hash_password', side_effect=RuntimeError('Lỗi giả lập')):
            with self.assertRaises(RuntimeError):
                self.app.register('Khách', 'new@example.com', 'Password1', 'Password1')
        self.assertEqual(len(self.app.list_users('admin')), 5)

    def test_revoked_permission_survives_reopen(self):
        """TC73 | US06 US07 | Mở lại database giữ nguyên quyền đã thu hồi."""
        with tempfile.TemporaryDirectory() as folder:
            database = str(Path(folder) / 'permissions.db')
            app = VR1Service(database)
            self.seed(app)
            app.db.execute("DELETE FROM RolePermissions WHERE role_id=2 AND permission_code='contract.manage'")
            app.close()
            reopened = VR1Service(database)
            try:
                with self.assertRaises(AuthorizationError):
                    reopened.require('staff', 'contract.manage')
            finally:
                reopened.close()


if __name__ == '__main__':
    unittest.main(verbosity=2)
