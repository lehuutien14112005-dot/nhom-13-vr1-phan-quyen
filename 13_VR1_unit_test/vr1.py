"""Phân hệ VR1 phục vụ bài thực hành kiểm thử của Nhóm 13."""
import hashlib
import hmac
from pathlib import Path
import re
import secrets
import sqlite3

ROLES = {1: 'Admin', 2: 'Staff', 3: 'Customer'}
PERMISSIONS = (
    'user.view', 'user.create', 'user.update', 'user.lock', 'user.assign_role',
    'vehicle.view', 'vehicle.manage', 'vehicle.delete', 'customer.view',
    'customer.manage', 'customer.delete', 'customer.blacklist', 'contract.manage',
    'pricing.manage', 'voucher.manage', 'part.manage', 'report.all', 'report.own',
    'settings.manage', 'vehicle.catalog.view', 'profile.view.own',
    'profile.update.own', 'contract.view.own',
)
ROLE_PERMISSIONS = {
    1: PERMISSIONS[:19],
    2: ('vehicle.view', 'customer.view', 'customer.manage', 'contract.manage', 'report.own'),
    3: PERMISSIONS[19:],
}


class ValidationError(ValueError):
    pass


class AuthenticationError(PermissionError):
    pass


class AuthorizationError(PermissionError):
    pass


def normalize_email(value):
    """Email dùng cho bài tập theo định dạng ASCII thông dụng, tối đa 64 ký tự."""
    if not isinstance(value, str):
        raise ValidationError('Email phải là chuỗi.')
    email = value.strip().lower()
    pattern = r"[a-z0-9!#$%&'*+/=?^_`{|}~.-]+@[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+"
    if len(email) > 64 or not re.fullmatch(pattern, email):
        raise ValidationError('Email không hợp lệ hoặc dài quá 64 ký tự.')
    local = email.split('@')[0]
    if local.startswith('.') or local.endswith('.') or '..' in local:
        raise ValidationError('Phần tên email không hợp lệ.')
    return email


def validate_name(value):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 120:
        raise ValidationError('Họ tên phải dài từ 1 đến 120 ký tự.')
    return value.strip()


def validate_password(password, confirmation):
    if not isinstance(password, str) or len(password) < 8:
        raise ValidationError('Mật khẩu phải dài ít nhất 8 ký tự.')
    if password != confirmation:
        raise ValidationError('Mật khẩu xác nhận không khớp.')


def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 600000)
    return f'pbkdf2_sha256$600000${salt}${digest.hex()}'


def verify_password(password, encoded):
    if not isinstance(password, str):
        return False
    try:
        algorithm, iterations, salt, expected = encoded.split('$')
        if algorithm != 'pbkdf2_sha256' or int(iterations) != 600000:
            return False
        actual = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), int(iterations))
        return hmac.compare_digest(actual.hex(), expected)
    except (ValueError, TypeError, AttributeError):
        return False


class VR1Service:
    """Lớp nghiệp vụ. Tài khoản thao tác được lấy từ session token."""

    def __init__(self, database=':memory:'):
        self.db = sqlite3.connect(database, isolation_level=None, timeout=10)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA foreign_keys = ON')
        self.db.executescript(Path(__file__).with_name('schema.sql').read_text(encoding='utf-8'))
        # Chỉ seed lần đầu để mở lại database không phục hồi quyền đã thu hồi.
        self.db.execute('BEGIN IMMEDIATE')
        try:
            if not self.db.execute('SELECT 1 FROM Roles LIMIT 1').fetchone():
                self.db.executemany('INSERT INTO Roles VALUES (?, ?)', ROLES.items())
                self.db.executemany('INSERT INTO Permissions VALUES (?)', [(p,) for p in PERMISSIONS])
                for role_id, permissions in ROLE_PERMISSIONS.items():
                    self.db.executemany('INSERT INTO RolePermissions VALUES (?, ?)',
                                        [(role_id, permission) for permission in permissions])
            self.db.commit()
        except Exception:
            self.db.rollback()
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def bootstrap_admin(self, email, password, full_name):
        """Thiết lập ban đầu qua mã quản trị cục bộ, chỉ chạy khi Users rỗng."""
        email = normalize_email(email)
        name = validate_name(full_name)
        validate_password(password, password)
        hashed = hash_password(password)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            if self.db.execute('SELECT COUNT(*) FROM Users').fetchone()[0]:
                raise ValidationError('Chỉ khởi tạo Admin khi chưa có tài khoản.')
            cursor = self.db.execute('INSERT INTO Users(role_id, username, password_hash, full_name) VALUES (1, ?, ?, ?)',
                                     (email, hashed, name))
            self.db.commit()
            return cursor.lastrowid
        except Exception:
            self.db.rollback()
            raise

    def register(self, full_name, email, password, confirmation, **submitted_fields):
        """Các trường bổ sung của biểu mẫu không tham gia quyết định vai trò."""
        name = validate_name(full_name)
        email = normalize_email(email)
        validate_password(password, confirmation)
        return self._insert_user(name, email, hash_password(password), 3)

    def _insert_user(self, name, email, hashed, role_id):
        try:
            cursor = self.db.execute('INSERT INTO Users(role_id, username, password_hash, full_name) VALUES (?, ?, ?, ?)',
                                     (role_id, email, hashed, name))
            return cursor.lastrowid
        except sqlite3.IntegrityError as error:
            raise ValidationError('Email đã tồn tại hoặc vai trò không hợp lệ.') from error

    def login(self, email, password):
        try:
            email = normalize_email(email)
        except ValidationError as error:
            raise AuthenticationError('Thông tin đăng nhập không hợp lệ.') from error
        user = self.db.execute('SELECT * FROM Users WHERE username = ?', (email,)).fetchone()
        if user is None or not user['is_active'] or not verify_password(password, user['password_hash']):
            raise AuthenticationError('Thông tin đăng nhập không hợp lệ.')
        token = secrets.token_urlsafe(32)
        self.db.execute('INSERT INTO Sessions VALUES (?, ?)', (token, user['id_user']))
        return token

    def logout(self, token):
        self.db.execute('DELETE FROM Sessions WHERE token = ?', (token,))

    def _current_user(self, token):
        user = self.db.execute('SELECT u.* FROM Users u JOIN Sessions s ON s.user_id = u.id_user WHERE s.token = ?',
                               (token,)).fetchone()
        if user is None or not user['is_active']:
            raise AuthenticationError('Phiên không hợp lệ hoặc tài khoản đã bị khóa.')
        return user

    def permissions(self, token):
        user = self._current_user(token)
        rows = self.db.execute('SELECT permission_code FROM RolePermissions WHERE role_id = ?', (user['role_id'],))
        return frozenset(row[0] for row in rows)

    def require(self, token, permission):
        user = self._current_user(token)
        allowed = self.db.execute('SELECT 1 FROM RolePermissions WHERE role_id = ? AND permission_code = ?',
                                  (user['role_id'], permission)).fetchone()
        if allowed is None:
            raise AuthorizationError('Tài khoản không có quyền thực hiện thao tác.')
        return user['id_user']

    def list_users(self, token, search=''):
        self.require(token, 'user.view')
        if not isinstance(search, str):
            raise ValidationError('Từ khóa tìm kiếm không hợp lệ.')
        # instr tìm theo chuỗi con, ký tự % và _ không được hiểu thành wildcard.
        rows = self.db.execute('SELECT id_user, username, full_name, role_id, is_active FROM Users WHERE instr(username, ?) > 0 ORDER BY id_user',
                               (search.strip().lower(),))
        return [dict(row) for row in rows]

    def create_user(self, token, full_name, email, password, role_id):
        self.require(token, 'user.create')
        if type(role_id) is not int or role_id not in ROLES:
            raise ValidationError('Vai trò không tồn tại.')
        name = validate_name(full_name)
        email = normalize_email(email)
        validate_password(password, password)
        return self._insert_user(name, email, hash_password(password), role_id)

    def update_user(self, token, user_id, full_name):
        self.require(token, 'user.update')
        name = validate_name(full_name)
        cursor = self.db.execute('UPDATE Users SET full_name = ? WHERE id_user = ?', (name, user_id))
        if cursor.rowcount != 1:
            raise ValidationError('Không tìm thấy tài khoản.')

    def change_access(self, token, user_id, *, role_id=None, is_active=None):
        """Kiểm tra quyền, giữ Admin cuối cùng và ghi dữ liệu trong một giao dịch."""
        if role_id is None and is_active is None:
            raise ValidationError('Cần chọn vai trò hoặc trạng thái.')
        if role_id is not None and (type(role_id) is not int or role_id not in ROLES):
            raise ValidationError('Vai trò không tồn tại.')
        if is_active is not None and type(is_active) is not bool:
            raise ValidationError('Trạng thái phải là True hoặc False.')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            if role_id is not None:
                self.require(token, 'user.assign_role')
            if is_active is not None:
                self.require(token, 'user.lock')
            user = self.db.execute('SELECT * FROM Users WHERE id_user = ?', (user_id,)).fetchone()
            if user is None:
                raise ValidationError('Không tìm thấy tài khoản.')
            new_role = user['role_id'] if role_id is None else role_id
            active = bool(user['is_active']) if is_active is None else is_active
            if user['role_id'] == 1 and user['is_active'] and (new_role != 1 or not active):
                count = self.db.execute('SELECT COUNT(*) FROM Users WHERE role_id = 1 AND is_active = 1').fetchone()[0]
                if count <= 1:
                    raise ValidationError('Phải còn ít nhất một Admin hoạt động.')
            self.db.execute('UPDATE Users SET role_id = ?, is_active = ? WHERE id_user = ?', (new_role, active, user_id))
            if not active:
                self.db.execute('DELETE FROM Sessions WHERE user_id = ?', (user_id,))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def get_profile(self, token, owner_id=None):
        current = self.require(token, 'profile.view.own')
        if owner_id is not None and owner_id != current:
            raise AuthorizationError('Chỉ được xem hồ sơ của mình.')
        row = self.db.execute('SELECT id_user, username, full_name FROM Users WHERE id_user = ?', (current,)).fetchone()
        return dict(row)

    def update_profile(self, token, full_name, owner_id=None, **fields):
        current = self.require(token, 'profile.update.own')
        if owner_id is not None and owner_id != current:
            raise AuthorizationError('Chỉ được cập nhật hồ sơ của mình.')
        if fields:
            raise ValidationError('Chức năng này chỉ cho phép sửa họ tên.')
        self.db.execute('UPDATE Users SET full_name = ? WHERE id_user = ?', (validate_name(full_name), current))

    def contracts(self, token, owner_id=None):
        current = self.require(token, 'contract.view.own')
        if owner_id is not None and owner_id != current:
            raise AuthorizationError('Chỉ được xem hợp đồng của mình.')
        rows = self.db.execute('SELECT id_contract, customer_id, description FROM Contracts WHERE customer_id = ? ORDER BY id_contract', (current,))
        return [dict(row) for row in rows]

    def create_contract(self, token, customer_id, description):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            self.require(token, 'contract.manage')
            customer = self.db.execute('SELECT role_id FROM Users WHERE id_user = ?', (customer_id,)).fetchone()
            if customer is None or customer['role_id'] != 3:
                raise ValidationError('Hợp đồng phải liên kết với tài khoản Customer.')
            if not isinstance(description, str) or not description.strip():
                raise ValidationError('Cần nhập mô tả hợp đồng.')
            cursor = self.db.execute('INSERT INTO Contracts(customer_id, description) VALUES (?, ?)', (customer_id, description.strip()))
            self.db.commit()
            return cursor.lastrowid
        except Exception:
            self.db.rollback()
            raise

    def reports(self, token, owner_id=None, *, all_store=False):
        if all_store:
            self.require(token, 'report.all')
            rows = self.db.execute('SELECT * FROM WorkReports ORDER BY id_report')
        else:
            current = self.require(token, 'report.own')
            if owner_id is not None and owner_id != current:
                raise AuthorizationError('Chỉ được xem báo cáo cá nhân của mình.')
            rows = self.db.execute('SELECT * FROM WorkReports WHERE user_id = ? ORDER BY id_report', (current,))
        return [dict(row) for row in rows]

    def vehicle_catalog(self, token):
        self.require(token, 'vehicle.catalog.view')
        return [dict(row) for row in self.db.execute('SELECT id_vehicle, model FROM Vehicles ORDER BY id_vehicle')]

    def list_vehicles(self, token):
        self.require(token, 'vehicle.view')
        return [dict(row) for row in self.db.execute('SELECT id_vehicle, model FROM Vehicles ORDER BY id_vehicle')]

    def list_customers(self, token):
        self.require(token, 'customer.view')
        rows = self.db.execute('SELECT id_user, username, full_name, is_active FROM Users WHERE role_id = 3 ORDER BY id_user')
        return [dict(row) for row in rows]
