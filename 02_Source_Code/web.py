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

from vr1 import VR1Service, AuthenticationError, AuthorizationError, ValidationError, ROLES

DATA_FILE = Path(__file__).with_name('data').joinpath('vr1.sqlite3')
CSRF_SECRET = secrets.token_bytes(32)


def clean(value):
    return escape(str(value), quote=True)


def field(name, label, kind='text', value='', required=True):
    required_attr = ' required' if required else ''
    return f'<label>{clean(label)}<input name="{clean(name)}" type="{kind}" value="{clean(value)}"{required_attr}></label>'


NAV = (
    ('', 'Tổng quan', '/', 'grid'), ('user.view', 'Tài khoản', '/users', 'users'),
    ('user.view', 'Ma trận quyền', '/matrix', 'shield'),
    ('customer.view', 'Khách hàng', '/customers', 'users'),
    ('vehicle.view', 'Xe', '/vehicles', 'car'),
    ('vehicle.catalog.view', 'Danh mục xe', '/catalog', 'car'),
    ('profile.view.own', 'Hồ sơ của tôi', '/profile', 'user'),
    ('contract.view.own', 'Hợp đồng của tôi', '/contracts', 'file'),
    ('contract.manage', 'Lập hợp đồng', '/contract-new', 'file'),
    ('report.own', 'Báo cáo cá nhân', '/reports', 'chart'),
    ('report.all', 'Báo cáo cửa hàng', '/reports-all', 'chart'),
)
ICONS = {
    'grid': '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
    'users': '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    'shield': '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
    'car': '<path d="M5 17h14l1-6-2-5H6l-2 5 1 6zM5 17v2m14-2v2M4 11h16M7 14h.01M17 14h.01"/>',
    'user': '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    'file': '<path d="M6 2h8l4 4v16H6zM14 2v4h4M9 12h6M9 16h6"/>',
    'chart': '<path d="M4 20V10m6 10V4m6 16v-8m4 8H2"/>',
    'logout': '<path d="M10 17l5-5-5-5m5 5H3m9-9h7a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-7"/>',
}


def icon(name):
    return f'<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>'


CSS = '''
:root{font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#17243b;background:#f3f6fa;font-size:15px}
*{box-sizing:border-box}body{margin:0}a{color:#1858a8;text-decoration:none}a:hover{text-decoration:underline}
.icon{width:19px;height:19px;flex:none}.layout{display:grid;grid-template-columns:252px minmax(0,1fr);min-height:100vh}
.sidebar{background:#10233e;color:#d6e2f2;padding:26px 16px;display:flex;flex-direction:column;gap:28px}
.brand{display:flex;align-items:center;gap:12px;padding:0 12px;color:#fff;text-decoration:none;font-size:19px;font-weight:750;letter-spacing:-.02em}
.brand-mark{display:grid;place-items:center;background:#3678db;color:white;border-radius:11px;width:37px;height:37px;font-size:19px;font-weight:800}
.brand small{display:block;color:#9eb3cf;font-size:11px;font-weight:500;letter-spacing:.07em;text-transform:uppercase;margin-top:2px}
.nav-label{color:#7891af;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.11em;padding:0 13px;margin:0 0 8px}
.nav{display:grid;gap:4px}.nav a{display:flex;align-items:center;gap:12px;color:#c6d5e8;padding:11px 13px;border-radius:10px;font-weight:550}
.nav a:hover,.nav a.active{background:#223c60;color:#fff;text-decoration:none}.nav a.active{box-shadow:inset 3px 0 #61a3ff}
.side-foot{margin-top:auto;border-top:1px solid #2a4160;padding:18px 12px 0;color:#a9bdd6;font-size:12px;line-height:1.5}
.workspace{min-width:0}.topbar{height:72px;background:#fff;border-bottom:1px solid #e1e7ef;display:flex;align-items:center;justify-content:space-between;padding:0 34px;gap:16px}
.topbar .context{font-size:13px;color:#63748b}.topbar .identity{display:flex;align-items:center;gap:12px;color:#34445c;font-size:13px}
.badge{display:inline-flex;align-items:center;background:#e8f0ff;color:#2159a9;border-radius:999px;padding:5px 10px;font-weight:700;font-size:12px;white-space:nowrap}
.badge.staff{background:#e7f6f4;color:#15756d}.badge.customer{background:#f1eafa;color:#6740a6}.badge.locked{background:#fce9ea;color:#b33849}
.content{max-width:1240px;margin:auto;padding:34px}.eyebrow{color:#5478aa;font-size:12px;letter-spacing:.1em;text-transform:uppercase;font-weight:750;margin:0 0 7px}
h1{font-size:29px;letter-spacing:-.035em;line-height:1.2;margin:0 0 8px}h2{font-size:18px;margin:0 0 16px;letter-spacing:-.015em}p{line-height:1.6}.lede{color:#64748b;margin:0 0 26px}
.panel{background:white;border:1px solid #e0e7f0;border-radius:15px;padding:24px;margin:0 0 20px;box-shadow:0 5px 20px rgba(17,43,77,.035)}
.panel-head{display:flex;justify-content:space-between;align-items:center;gap:14px;margin-bottom:16px}.panel-head h2{margin:0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(235px,1fr));gap:16px}.tile{display:flex;gap:13px;align-items:flex-start;background:#fff;border:1px solid #dfe7f1;border-radius:13px;padding:20px;color:#1b2b44;min-height:104px}
.tile:hover{border-color:#9cbbe6;box-shadow:0 8px 20px rgba(24,69,120,.08);text-decoration:none}.tile .tile-icon{background:#ecf3ff;color:#2b67b6;border-radius:10px;padding:10px;display:grid;place-items:center}
.tile strong,.tile span{display:block}.tile span{color:#6f7f94;font-size:13px;margin-top:5px;line-height:1.45}
.muted{color:#718198}.empty{padding:28px;text-align:center;color:#718198;background:#f8fafc;border:1px dashed #d5e0eb;border-radius:10px}
.form-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(205px,1fr));gap:14px;align-items:end}label{display:block;font-size:13px;font-weight:650;color:#34445d}
input,select{display:block;width:100%;height:43px;border:1px solid #cbd7e5;border-radius:9px;padding:0 12px;margin-top:7px;background:#fff;color:#17243b;font:inherit;outline:none}
input:focus,select:focus{border-color:#3678db;box-shadow:0 0 0 3px #dceafd}button,.button{border:0;border-radius:9px;background:#245fae;color:#fff;padding:11px 17px;font:inherit;font-weight:650;cursor:pointer;display:inline-flex;justify-content:center;align-items:center;min-height:43px}
button:hover,.button:hover{background:#174c92;color:#fff;text-decoration:none}.button.secondary{background:#eef3fa;color:#23466f}.button.secondary:hover{background:#dfeaf7}
.table-wrap{overflow-x:auto;border:1px solid #e2e8f0;border-radius:11px}table{width:100%;border-collapse:collapse;min-width:550px}th,td{text-align:left;padding:13px 15px;border-bottom:1px solid #e9eef4;font-size:13px;vertical-align:middle}th{background:#f7f9fc;color:#52647a;font-size:11px;text-transform:uppercase;letter-spacing:.065em}tr:last-child td{border-bottom:0}tbody tr:hover{background:#fafcff}
.status{display:inline-flex;gap:6px;align-items:center;font-size:12px;font-weight:650}.status:before{content:"";width:7px;height:7px;background:#27a07a;border-radius:50%}.status.off{color:#a34d57}.status.off:before{background:#d4717d}
.notice{padding:15px 17px;border-radius:10px;background:#eef5ff;border:1px solid #cfe0f8;color:#254b7d;margin-bottom:20px}.notice.error{background:#fff0f1;border-color:#f5c9cf;color:#9b2434}
.split{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}.auth{min-height:100vh;display:grid;grid-template-columns:minmax(320px,45%) 1fr;background:#fff}
.auth-visual{background:linear-gradient(155deg,#0d2340,#1d477a);color:white;padding:52px;display:flex;flex-direction:column;justify-content:space-between}
.auth-visual h2{font-size:36px;line-height:1.18;max-width:520px;letter-spacing:-.04em}.auth-visual p{max-width:480px;color:#c4d5eb}
.auth-main{display:grid;place-items:center;padding:35px}.auth-card{width:min(100%,430px)}.auth-card h1{font-size:31px}.auth-card .panel{padding:26px;margin-top:26px}.auth-card label{margin-bottom:16px}.auth-card button{width:100%;margin-top:8px}
.error-hero{max-width:650px;margin:8vh auto;text-align:center;padding:40px}.error-code{font-size:72px;color:#d4e0ef;font-weight:800;letter-spacing:-.07em}.error-hero p{color:#667892}
@media(max-width:900px){.layout{grid-template-columns:minmax(0,1fr)}.sidebar{min-width:0;overflow:hidden;padding:15px;gap:12px}.nav{display:flex;overflow-x:auto}.nav a{white-space:nowrap}.nav-label,.side-foot{display:none}.topbar{padding:0 20px}.content{padding:24px 18px}.auth{grid-template-columns:1fr}.auth-visual{padding:24px;gap:16px}.auth-visual h2{font-size:22px;margin:0}.auth-visual p{display:none}}
@media(max-width:600px){.topbar .context,.topbar .identity .email{display:none}.split{grid-template-columns:1fr}.content{padding:20px 14px}h1{font-size:25px}.panel{padding:17px}.auth-main{padding:25px 17px}.auth-visual{padding:18px}.nav a{font-size:13px}}
'''


def page(title, body, links='', role='', email=''):
    brand = '<a class="brand" href="/"><span class="brand-mark">A</span><span>AutoFleet<small>VR1 · Nhóm 13</small></span></a>'
    if role:
        shell = (f'<div class="layout"><aside class="sidebar">{brand}<div><p class="nav-label">Điều hướng</p><nav class="nav">{links}</nav></div>'
                 f'<div class="side-foot">Quyền truy cập được kiểm tra ở máy chủ trong mỗi thao tác.</div></aside>'
                 f'<div class="workspace"><header class="topbar"><span class="context">Phân hệ quản lý tài khoản &amp; phân quyền</span>'
                 f'<span class="identity"><span class="email">{clean(email)}</span><span class="badge {clean(role.lower())}">{clean(role)}</span></span></header>'
                 f'<main class="content"><p class="eyebrow">AutoFleet / VR1</p><h1>{clean(title)}</h1><p class="lede">Quản lý truy cập theo vai trò trong hệ thống cho thuê xe.</p>{body}</main></div></div>')
    else:
        shell = (f'<div class="auth"><aside class="auth-visual">{brand}<div><p class="eyebrow">Quản trị quyền truy cập</p><h2>Đúng người. Đúng quyền. Đúng dữ liệu.</h2><p>AutoFleet VR1 quản lý tài khoản và quyền truy cập cho Admin, Staff và Customer.</p></div><p>Nhóm 13 · Công nghệ phần mềm</p></aside>'
                 f'<main class="auth-main"><div class="auth-card"><p class="eyebrow">AutoFleet / VR1</p><h1>{clean(title)}</h1><p class="muted">Bảo vệ tài khoản và dữ liệu theo vai trò.</p>{body}</div></main></div>')
    return f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{clean(title)} | AutoFleet VR1</title><style>{CSS}</style></head><body>{shell}</body></html>'


def data_table(headers, rows):
    if not rows:
        return '<div class="empty">Chưa có dữ liệu để hiển thị.</div>'
    head = ''.join(f'<th scope="col">{clean(item)}</th>' for item in headers)
    body = ''.join('<tr>' + ''.join(f'<td>{cell}</td>' for cell in row) + '</tr>' for row in rows)
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def make_handler(database):
    class Handler(BaseHTTPRequestHandler):
        def send_page(self, title, body, status=200, token=None, cookie=None):
            notice = parse_qs(urlparse(self.path).query).get('notice', [''])[0]
            messages = {'registered': 'Tạo tài khoản thành công. Hãy đăng nhập.',
                        'profile': 'Đã lưu hồ sơ.', 'created': 'Đã tạo tài khoản.',
                        'updated': 'Đã cập nhật họ tên.', 'access': 'Đã cập nhật quyền hoặc trạng thái.',
                        'contract': 'Đã lập hợp đồng minh họa.'}
            if notice in messages:
                body = f'<div class="notice" role="status">{messages[notice]}</div>' + body
            role, email, links = '', '', ''
            if token:
                with VR1Service(database) as viewer:
                    try:
                        user = viewer._current_user(token)
                        role, email = ROLES[user['role_id']], user['username']
                        allowed = viewer.permissions(token)
                        for permission, label, url, symbol in NAV:
                            if not permission or permission in allowed:
                                active = ' active' if url == urlparse(self.path).path else ''
                                links += f'<a class="{active}" href="{url}">{icon(symbol)}{clean(label)}</a>'
                        links += f'<a href="/logout">{icon("logout")}Đăng xuất</a>'
                    except AuthenticationError:
                        pass
            data = page(title, body, links, role, email).encode('utf-8')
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
                        body = (f'<form class="panel" method="post" action="/login">{field("email","Email","email")}'
                                f'{field("password","Mật khẩu","password")}<button>Đăng nhập</button></form>'
                                '<p>Chưa có tài khoản? <a href="/register">Đăng ký Customer</a></p>')
                        return self.send_page('Đăng nhập', body)
                    if path == '/register':
                        body = (f'<form class="panel" method="post" action="/register">{field("full_name","Họ tên")}'
                                f'{field("email","Email","email")}{field("password","Mật khẩu từ 8 ký tự","password")}'
                                f'{field("confirmation","Nhập lại mật khẩu","password")}<button>Tạo tài khoản Customer</button></form>'
                                '<p>Đã có tài khoản? <a href="/login">Đăng nhập</a></p>')
                        return self.send_page('Đăng ký', body)
                    if not token:
                        return self.redirect('/login')
                    permissions = app.permissions(token)
                    if path == '/logout':
                        body = f'<section class="panel"><p>Đăng xuất sẽ thu hồi phiên truy cập hiện tại.</p><form method="post" action="/logout">{self.hidden(token)}<button>Đăng xuất</button></form></section>'
                        return self.send_page('Đăng xuất', body, token=token)
                    if path == '/':
                        cards = ''.join(f'<a class="tile" href="{url}"><span class="tile-icon">{icon(symbol)}</span><span><strong>{clean(label)}</strong><span>Truy cập chức năng được cấp</span></span></a>'
                                        for permission, label, url, symbol in NAV if permission and permission in permissions)
                        role = ROLES[app._current_user(token)['role_id']]
                        body = (f'<div class="notice">Bạn đang đăng nhập với vai trò <strong>{clean(role)}</strong>. Các mục bên dưới chỉ hiển thị khi vai trò có quyền; máy chủ kiểm tra lại quyền cho từng yêu cầu.</div>'
                                f'<section class="panel"><div class="panel-head"><h2>Chức năng được cấp</h2><span class="badge {clean(role.lower())}">{clean(role)}</span></div><div class="grid">{cards}</div></section>')
                        return self.send_page('Tổng quan phân quyền', body, token=token)
                    if path == '/users':
                        query = parse_qs(parsed.query)
                        search = query.get('search', [''])[0]
                        role_filter = query.get('role', [''])[0]
                        users = app.list_users(token, search)
                        if role_filter in ('1', '2', '3'):
                            users = [user for user in users if user['role_id'] == int(role_filter)]
                        options = '<option value="">Tất cả vai trò</option>' + ''.join(
                            f'<option value="{rid}"{" selected" if role_filter == str(rid) else ""}>{name}</option>'
                            for rid, name in ROLES.items())
                        rows = [(str(u['id_user']), clean(u['username']), clean(u['full_name']),
                                 f'<span class="badge {ROLES[u["role_id"]].lower()}">{ROLES[u["role_id"]]}</span>',
                                 '<span class="status">Hoạt động</span>' if u['is_active'] else '<span class="status off">Khóa</span>') for u in users]
                        body = (f'<section class="panel"><div class="panel-head"><h2>Danh sách tài khoản</h2><a href="/matrix">Xem ma trận quyền</a></div>'
                                f'<form class="form-grid" method="get" action="/users">{field("search","Tìm theo email",value=search,required=False)}'
                                f'<label>Vai trò<select name="role">{options}</select></label><button>Lọc tài khoản</button></form>'
                                f'<p class="muted">Hiển thị {len(users)} tài khoản phù hợp.</p>{data_table(("ID","Email","Họ tên","Vai trò","Trạng thái"), rows)}</section>')
                        body += (f'<div class="split"><section class="panel"><h2>Tạo tài khoản</h2><form method="post" action="/user-new">{self.hidden(token)}'
                                 f'{field("full_name","Họ tên")}{field("email","Email","email")}{field("password","Mật khẩu","password")}'
                                 '<label>Vai trò<select name="role_id"><option value="2">Staff</option><option value="3">Customer</option><option value="1">Admin</option></select></label><button>Tạo tài khoản</button></form></section>'
                                 f'<section class="panel"><h2>Sửa họ tên</h2><form method="post" action="/user-update">{self.hidden(token)}'
                                 f'{field("user_id","ID tài khoản","number")}{field("full_name","Họ tên mới")}<button>Lưu thay đổi</button></form></section></div>')
                        body += (f'<section class="panel"><h2>Thay đổi quyền truy cập</h2><p class="muted">Nhập ID ở bảng trên. Khi khóa, mọi phiên của tài khoản bị thu hồi.</p>'
                                 f'<form class="form-grid" method="post" action="/access">{self.hidden(token)}{field("user_id","ID tài khoản","number")}'
                                 '<label>Vai trò<select name="role_id"><option value="">Giữ nguyên</option><option value="1">Admin</option><option value="2">Staff</option><option value="3">Customer</option></select></label>'
                                 '<label>Trạng thái<select name="is_active"><option value="">Giữ nguyên</option><option value="1">Hoạt động</option><option value="0">Khóa</option></select></label>'
                                 '<button>Cập nhật quyền</button></form></section>')
                        return self.send_page('Quản lý tài khoản', body, token=token)
                    if path == '/matrix':
                        app.require(token, 'user.view')
                        labels = (('user.view','Xem tài khoản'),('user.create','Tạo tài khoản'),('user.assign_role','Gán vai trò'),
                                  ('user.lock','Khóa/mở khóa'),('customer.view','Xem khách hàng'),('vehicle.view','Xem xe'),
                                  ('contract.manage','Lập hợp đồng'),('report.own','Báo cáo cá nhân'),('report.all','Báo cáo cửa hàng'),
                                  ('vehicle.catalog.view','Danh mục xe'),('profile.view.own','Hồ sơ của mình'),('contract.view.own','Hợp đồng của mình'))
                        grants = {(row['role_id'], row['permission_code']) for row in app.db.execute('SELECT role_id, permission_code FROM RolePermissions')}
                        rows = [(clean(label),) + tuple('<span class="status">Có quyền</span>' if (rid, code) in grants else '<span class="muted">Không có quyền</span>' for rid in ROLES) for code, label in labels]
                        body = '<div class="notice">Ma trận đọc trực tiếp từ quyền trong cơ sở dữ liệu. Các quyền thuộc phân hệ khác chưa có thao tác tương ứng trong bản VR1.</div>'
                        body += f'<section class="panel"><h2>Ai được làm gì?</h2>{data_table(("Chức năng","Admin","Staff","Customer"), rows)}</section>'
                        return self.send_page('Ma trận quyền', body, token=token)
                    if path in ('/customers', '/vehicles', '/catalog'):
                        rows = app.list_customers(token) if path == '/customers' else app.list_vehicles(token) if path == '/vehicles' else app.vehicle_catalog(token)
                        if path == '/customers':
                            shown = [(str(u['id_user']), clean(u['full_name']), clean(u['username']), 'Hoạt động' if u['is_active'] else 'Khóa') for u in rows]
                            table = data_table(('ID','Họ tên','Email','Trạng thái'), shown)
                        else:
                            table = data_table(('ID xe','Mẫu xe'), [(str(u['id_vehicle']), clean(u['model'])) for u in rows])
                        title = {'/customers':'Khách hàng','/vehicles':'Xe','/catalog':'Danh mục xe'}[path]
                        body = f'<div class="notice">Dữ liệu này dùng để minh họa phạm vi truy cập trong phân hệ VR1.</div><section class="panel"><h2>{title}</h2>{table}</section>'
                        return self.send_page(title, body, token=token)
                    if path == '/profile':
                        profile = app.get_profile(token)
                        body = (f'<section class="panel"><h2>Thông tin tài khoản</h2><p><strong>Email:</strong> {clean(profile["username"])}</p>'
                                f'<form method="post" action="/profile">{self.hidden(token)}{field("full_name","Họ tên",value=profile["full_name"])}<button>Lưu hồ sơ</button></form></section>')
                        return self.send_page('Hồ sơ của tôi', body, token=token)
                    if path == '/contracts':
                        contracts = app.contracts(token)
                        body = '<section class="panel"><h2>Hợp đồng gắn với tài khoản</h2>' + data_table(('Mã hợp đồng','Mô tả'), [(str(c['id_contract']),clean(c['description'])) for c in contracts]) + '</section>'
                        return self.send_page('Hợp đồng của tôi', body, token=token)
                    if path == '/contract-new':
                        app.require(token, 'contract.manage')
                        body = (f'<section class="panel"><h2>Lập hợp đồng minh họa</h2><p class="muted">Dùng ID Customer trong danh sách khách hàng. Chức năng này chỉ minh họa quyền lập hợp đồng.</p>'
                                f'<form method="post" action="/contract-new">{self.hidden(token)}{field("customer_id","ID tài khoản Customer","number")}'
                                f'{field("description","Mô tả hợp đồng")}<button>Lập hợp đồng</button></form></section>')
                        return self.send_page('Lập hợp đồng', body, token=token)
                    if path in ('/reports','/reports-all'):
                        reports = app.reports(token, all_store=path == '/reports-all')
                        title = 'Báo cáo cửa hàng' if path == '/reports-all' else 'Báo cáo cá nhân'
                        body = f'<section class="panel"><h2>{title}</h2>{data_table(("Mã báo cáo","Nội dung"), [(str(r["id_report"]),clean(r["content"])) for r in reports])}</section>'
                        return self.send_page(title, body, token=token)
                    return self.send_page('Không tìm thấy', '<section class="panel">Đường dẫn không tồn tại.</section>', 404, token)
                except (AuthenticationError, AuthorizationError) as error:
                    body = (f'<section class="panel error-hero"><div class="error-code">403</div><h2>Không có quyền truy cập</h2>'
                            f'<p>{clean(error)}</p><a class="button secondary" href="/">Về trang tổng quan</a></section>')
                    return self.send_page('Không có quyền', body, 403, token)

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
                    return self.redirect('/login?notice=registered')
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
                    return self.redirect('/profile?notice=profile')
                if path == '/user-new':
                    app.create_user(token, form.get('full_name'), form.get('email'), form.get('password'), int(form.get('role_id', '0')))
                    return self.redirect('/users?notice=created')
                if path == '/user-update':
                    app.update_user(token, int(form.get('user_id', '0')), form.get('full_name'))
                    return self.redirect('/users?notice=updated')
                if path == '/access':
                    role = form.get('role_id')
                    active = form.get('is_active')
                    app.change_access(token, int(form.get('user_id', '0')), role_id=int(role) if role else None, is_active=active == '1' if active else None)
                    return self.redirect('/users?notice=access')
                if path == '/contract-new':
                    app.create_contract(token, int(form.get('customer_id', '0')), form.get('description'))
                    return self.redirect('/contract-new?notice=contract')
                return self.send_page('Không tìm thấy', '<p>Đường dẫn không tồn tại.</p>', 404, token)
            except AuthorizationError as error:
                body = (f'<section class="panel error-hero"><div class="error-code">403</div><h2>Không có quyền truy cập</h2>'
                        f'<p>{clean(error)}</p><a class="button secondary" href="/">Về trang tổng quan</a></section>')
                return self.send_page('Không có quyền', body, 403, token)
            except (ValidationError, ValueError, TypeError, UnicodeError, AuthenticationError) as error:
                return self.send_page('Không thể thực hiện', f'<div class="notice error" role="alert">{clean(error)}</div><a class="button secondary" href="/">Về trang tổng quan</a>', 400, token)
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
