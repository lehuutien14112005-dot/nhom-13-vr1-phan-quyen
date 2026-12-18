"""Giao diện web cục bộ cho phân hệ phân quyền VR1, chỉ dùng thư viện chuẩn."""
import argparse
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from html import escape
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import hashlib
import hmac
import secrets

from vr1 import VR1Service, AuthenticationError, AuthorizationError, ValidationError

DATA_FILE = Path(__file__).with_name('data').joinpath('vr1.sqlite3')
CSRF_SECRET = secrets.token_bytes(32)


def clean(value):
    return escape(str(value), quote=True)


def field(name, label, kind='text', value='', required=True):
    required_attr = ' required' if required else ''
    return f'<label>{clean(label)}<input name="{clean(name)}" type="{kind}" value="{clean(value)}"{required_attr}></label>'


def page(title, body, links=''):
    return f'''<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{clean(title)} | VR1 Nhóm 13</title><style>
*{{box-sizing:border-box}}body{{font:16px system-ui,sans-serif;margin:0;background:#f5f7fa;color:#192534}}
header{{background:#13364d;color:white;padding:16px max(20px,calc((100vw - 1000px)/2))}}header a{{color:white;margin-right:18px}}
main{{max-width:1000px;margin:34px auto;padding:0 20px}}h1{{font-size:1.8rem}}h2{{font-size:1.25rem;margin-top:30px}}
section,form.card{{background:white;border:1px solid #dbe3e8;border-radius:10px;padding:22px;margin:16px 0}}
label{{display:block;margin:12px 0;font-weight:600}}input,select{{display:block;width:100%;max-width:430px;padding:10px;margin-top:5px;border:1px solid #aebfc9;border-radius:5px;font:inherit}}
button{{background:#176a8a;color:white;border:0;padding:10px 15px;border-radius:5px;font:inherit;cursor:pointer;margin-top:8px}}
table{{width:100%;border-collapse:collapse;background:white}}th,td{{text-align:left;border-bottom:1px solid #dbe3e8;padding:10px}}.error{{color:#9b1c1c;background:#fff0f0;padding:12px}}.ok{{color:#145c31;background:#e9f7ed;padding:12px}}
.inline{{display:inline-block;margin:4px 8px 4px 0}}.inline input,.inline select{{display:inline-block;width:auto}}a{{color:#125c7a}}
</style><header><strong>VR1 · Nhóm 13</strong> &nbsp; {links}</header><main><h1>{clean(title)}</h1>{body}</main></html>'''


def make_handler(database):
    class Handler(BaseHTTPRequestHandler):
        def send_page(self, title, body, status=200, token=None, cookie=None):
            links = '<a href="/">Trang chủ</a>'
            if token:
                links += '<a href="/logout">Đăng xuất</a>'
            else:
                links += '<a href="/login">Đăng nhập</a><a href="/register">Đăng ký</a>'
            data = page(title, body, links).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'")
            if cookie is not None:
                self.send_header('Set-Cookie', cookie)
            self.end_headers()
            self.wfile.write(data)

        def redirect(self, destination, cookie=None):
            self.send_response(303)
            self.send_header('Location', destination)
            self.send_header('Cache-Control', 'no-store')
            if cookie is not None:
                self.send_header('Set-Cookie', cookie)
            self.end_headers()

        def session_token(self):
            jar = cookies.SimpleCookie()
            try:
                jar.load(self.headers.get('Cookie', ''))
            except cookies.CookieError:
                return None
            return jar['vr1_session'].value if 'vr1_session' in jar else None

        def csrf(self, token):
            return hmac.new(CSRF_SECRET, token.encode(), hashlib.sha256).hexdigest()

        def hidden(self, token):
            return f'<input type="hidden" name="csrf" value="{self.csrf(token)}">'

        def form(self):
            size = int(self.headers.get('Content-Length', '0'))
            if size < 0 or size > 16384:
                raise ValidationError('Biểu mẫu quá lớn.')
            data = parse_qs(self.rfile.read(size).decode('utf-8'), keep_blank_values=True)
            return {key: values[-1] for key, values in data.items()}

        def do_GET(self):
            parsed = urlparse(self.path)
            path = parsed.path
            token = self.session_token()
            with VR1Service(database) as app:
                try:
                    if path == '/login':
                        body = f'<form class="card" method="post" action="/login">{field("email","Email","email")}{field("password","Mật khẩu","password")}<button>Đăng nhập</button></form>'
                        return self.send_page('Đăng nhập', body)
                    if path == '/register':
                        body = f'<form class="card" method="post" action="/register">{field("full_name","Họ tên")}{field("email","Email","email")}{field("password","Mật khẩu từ 8 ký tự","password")}{field("confirmation","Nhập lại mật khẩu","password")}<button>Tạo tài khoản Customer</button></form>'
                        return self.send_page('Đăng ký khách hàng', body)
                    if not token:
                        return self.redirect('/login')
                    permissions = app.permissions(token)
                    if path == '/logout':
                        return self.send_page('Đăng xuất', f'<form class="card" method="post" action="/logout">{self.hidden(token)}<button>Đăng xuất</button></form>', token=token)
                    if path == '/':
                        items = [('user.view','Tài khoản','/users'),('customer.view','Khách hàng','/customers'),('vehicle.view','Xe','/vehicles'),('vehicle.catalog.view','Danh mục xe','/catalog'),('profile.view.own','Hồ sơ của tôi','/profile'),('contract.view.own','Hợp đồng của tôi','/contracts'),('contract.manage','Lập hợp đồng','/contract-new'),('report.own','Báo cáo cá nhân','/reports'),('report.all','Báo cáo cửa hàng','/reports-all')]
                        links = ''.join(f'<p><a href="{url}">{label}</a></p>' for permission,label,url in items if permission in permissions)
                        return self.send_page('Chức năng được phép sử dụng', f'<section>{links}</section>', token=token)
                    if path == '/users':
                        search = parse_qs(parsed.query).get('search', [''])[0]
                        users = app.list_users(token, search)
                        rows = ''.join(f'<tr><td>{u["id_user"]}</td><td>{clean(u["username"])}</td><td>{clean(u["full_name"])}</td><td>{u["role_id"]}</td><td>{"Hoạt động" if u["is_active"] else "Khóa"}</td></tr>' for u in users)
                        body = f'<form method="get" action="/users">{field("search","Tìm email",value=search,required=False)}<button>Tìm</button></form><section><table><tr><th>ID</th><th>Email</th><th>Họ tên</th><th>Vai trò</th><th>Trạng thái</th></tr>{rows}</table></section>'
                        body += f'<h2>Tạo tài khoản</h2><form class="card" method="post" action="/user-new">{self.hidden(token)}{field("full_name","Họ tên")}{field("email","Email","email")}{field("password","Mật khẩu","password")}<label>Vai trò<select name="role_id"><option value="2">Staff</option><option value="3">Customer</option><option value="1">Admin</option></select></label><button>Tạo</button></form>'
                        body += f'<h2>Sửa họ tên</h2><form class="card" method="post" action="/user-update">{self.hidden(token)}{field("user_id","ID tài khoản","number")}{field("full_name","Họ tên mới")}<button>Lưu</button></form>'
                        body += f'<h2>Đổi vai trò hoặc trạng thái</h2><form class="card" method="post" action="/access">{self.hidden(token)}{field("user_id","ID tài khoản","number")}<label>Vai trò<select name="role_id"><option value="">Giữ nguyên</option><option value="1">Admin</option><option value="2">Staff</option><option value="3">Customer</option></select></label><label>Trạng thái<select name="is_active"><option value="">Giữ nguyên</option><option value="1">Hoạt động</option><option value="0">Khóa</option></select></label><button>Cập nhật</button></form>'
                        return self.send_page('Quản lý tài khoản', body, token=token)
                    if path in ('/customers','/vehicles','/catalog'):
                        rows = app.list_customers(token) if path == '/customers' else app.list_vehicles(token) if path == '/vehicles' else app.vehicle_catalog(token)
                        body = '<section>' + ''.join('<p>' + ' · '.join(clean(v) for v in row.values()) + '</p>' for row in rows) + ('<p>Chưa có dữ liệu.</p>' if not rows else '') + '</section>'
                        return self.send_page({'/customers':'Khách hàng','/vehicles':'Xe','/catalog':'Danh mục xe'}[path], body, token=token)
                    if path == '/profile':
                        profile = app.get_profile(token)
                        body = f'<section><p>Email: {clean(profile["username"])}</p></section><form class="card" method="post" action="/profile">{self.hidden(token)}{field("full_name","Họ tên",value=profile["full_name"])}<button>Lưu</button></form>'
                        return self.send_page('Hồ sơ của tôi', body, token=token)
                    if path == '/contracts':
                        contracts = app.contracts(token)
                        body = '<section>' + ''.join(f'<p>#{c["id_contract"]} · {clean(c["description"])}</p>' for c in contracts) + ('<p>Chưa có hợp đồng.</p>' if not contracts else '') + '</section>'
                        return self.send_page('Hợp đồng của tôi', body, token=token)
                    if path == '/contract-new':
                        app.require(token, 'contract.manage')
                        body = f'<form class="card" method="post" action="/contract-new">{self.hidden(token)}{field("customer_id","ID tài khoản Customer","number")}{field("description","Mô tả hợp đồng")}<button>Lập hợp đồng</button></form>'
                        return self.send_page('Lập hợp đồng', body, token=token)
                    if path in ('/reports','/reports-all'):
                        reports = app.reports(token, all_store=path == '/reports-all')
                        body = '<section>' + ''.join(f'<p>#{r["id_report"]} · {clean(r["content"])}</p>' for r in reports) + ('<p>Chưa có báo cáo.</p>' if not reports else '') + '</section>'
                        return self.send_page('Báo cáo', body, token=token)
                    return self.send_page('Không tìm thấy', '<p>Đường dẫn không tồn tại.</p>', 404, token)
                except (AuthenticationError, AuthorizationError) as error:
                    return self.send_page('Không có quyền', f'<p class="error">{clean(error)}</p>', 403, token)

        def do_POST(self):
            path = urlparse(self.path).path
            token = self.session_token()
            app = VR1Service(database)
            try:
                origin = self.headers.get('Origin')
                if origin and origin != f'http://{self.headers.get("Host", "")}' :
                    raise AuthorizationError('Nguồn biểu mẫu không hợp lệ.')
                form = self.form()
                if path == '/register':
                    app.register(form.get('full_name'), form.get('email'), form.get('password'), form.get('confirmation'))
                    return self.redirect('/login')
                if path == '/login':
                    new_token = app.login(form.get('email'), form.get('password'))
                    return self.redirect('/', f'vr1_session={new_token}; HttpOnly; SameSite=Strict; Path=/')
                if not token or not hmac.compare_digest(form.get('csrf', ''), self.csrf(token)):
                    raise ValidationError('Biểu mẫu không hợp lệ.')
                if path == '/logout':
                    app.logout(token)
                    return self.redirect('/login', 'vr1_session=; Max-Age=0; HttpOnly; SameSite=Strict; Path=/')
                if path == '/profile':
                    app.update_profile(token, form.get('full_name'))
                    return self.redirect('/profile')
                if path == '/user-new':
                    app.create_user(token, form.get('full_name'), form.get('email'), form.get('password'), int(form.get('role_id', '0')))
                    return self.redirect('/users')
                if path == '/user-update':
                    app.update_user(token, int(form.get('user_id', '0')), form.get('full_name'))
                    return self.redirect('/users')
                if path == '/access':
                    role = form.get('role_id')
                    active = form.get('is_active')
                    app.change_access(token, int(form.get('user_id', '0')), role_id=int(role) if role else None, is_active=active == '1' if active else None)
                    return self.redirect('/users')
                if path == '/contract-new':
                    app.create_contract(token, int(form.get('customer_id', '0')), form.get('description'))
                    return self.redirect('/contract-new')
                return self.send_page('Không tìm thấy', '<p>Đường dẫn không tồn tại.</p>', 404, token)
            except AuthorizationError as error:
                return self.send_page('Không có quyền', f'<p class="error">{clean(error)}</p>', 403, token)
            except (ValidationError, ValueError, TypeError, UnicodeError, AuthenticationError) as error:
                return self.send_page('Không thể thực hiện', f'<p class="error">{clean(error)}</p><p><a href="/">Về trang chủ</a></p>', 400, token)
            finally:
                app.close()

    return Handler


def main():
    parser = argparse.ArgumentParser(description='VR1 Nhóm 13')
    parser.add_argument('--init-admin', action='store_true', help='Tạo Admin đầu tiên')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    DATA_FILE.parent.mkdir(exist_ok=True)
    if args.init_admin:
        import getpass
        with VR1Service(DATA_FILE) as app:
            app.bootstrap_admin(input('Email Admin: '), getpass.getpass('Mật khẩu: '), input('Họ tên: '))
        print('Đã tạo Admin đầu tiên.')
        return
    with VR1Service(DATA_FILE) as app:
        if not app.db.execute('SELECT 1 FROM Users LIMIT 1').fetchone():
            parser.error('Hãy chạy python3 web.py --init-admin trước khi mở giao diện.')
    server = ThreadingHTTPServer(('127.0.0.1', args.port), make_handler(DATA_FILE))
    print(f'Mở http://127.0.0.1:{args.port} trên trình duyệt. Nhấn Ctrl+C để dừng.')
    server.serve_forever()


if __name__ == '__main__':
    main()
