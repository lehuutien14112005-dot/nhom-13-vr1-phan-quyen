"""Kiểm thử luồng HTTP và kiểm soát quyền của giao diện cục bộ."""
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlencode
import re
import unittest

from vr1 import VR1Service, hash_password
from web import make_handler


class WebTests(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.database = str(Path(self.folder.name) / 'web.sqlite3')
        with VR1Service(self.database) as app:
            password_hash = hash_password('Password1')
            for role, email in ((1, 'admin@example.com'), (2, 'staff@example.com'), (3, 'customer@example.com')):
                app.db.execute('INSERT INTO Users(role_id, username, password_hash, full_name) VALUES (?, ?, ?, ?)',
                               (role, email, password_hash, email))
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(self.database))
        self.worker = Thread(target=self.server.serve_forever, daemon=True)
        self.worker.start()
        self.addCleanup(self.stop_server)

    def stop_server(self):
        self.server.shutdown()
        self.worker.join()
        self.server.server_close()

    def request(self, method, path, data=None, cookie=None):
        connection = HTTPConnection('127.0.0.1', self.server.server_port)
        headers = {'Content-Type': 'application/x-www-form-urlencoded'}
        if cookie:
            headers['Cookie'] = cookie
        connection.request(method, path, urlencode(data or {}) if data is not None else None, headers)
        response = connection.getresponse()
        result = response.status, dict(response.getheaders()), response.read().decode('utf-8')
        connection.close()
        return result

    def login(self, role):
        status, headers, _ = self.request('POST', '/login', {'email': f'{role}@example.com', 'password': 'Password1'})
        self.assertEqual(status, 303)
        return headers['Set-Cookie'].split(';', 1)[0]

    def test_customer_registration_and_escaping(self):
        status, _, _ = self.request('POST', '/register', {
            'full_name': '<script>alert(1)</script>', 'email': 'new@example.com',
            'password': 'Password1', 'confirmation': 'Password1', 'role_id': '1'})
        self.assertEqual(status, 303)
        with VR1Service(self.database) as app:
            row = app.db.execute('SELECT role_id FROM Users WHERE username = ?', ('new@example.com',)).fetchone()
            self.assertEqual(row[0], 3)
        self.assertNotIn('<script>', self.request('GET', '/users', cookie=self.login('admin'))[2])

    def test_staff_cannot_open_admin_page(self):
        status, _, body = self.request('GET', '/users', cookie=self.login('staff'))
        self.assertEqual(status, 403)
        self.assertIn('Không có quyền', body)

    def test_post_requires_csrf(self):
        cookie = self.login('admin')
        status, _, _ = self.request('POST', '/user-new', {
            'full_name': 'New', 'email': 'new@example.com', 'password': 'Password1', 'role_id': '1'}, cookie)
        self.assertEqual(status, 400)
        with VR1Service(self.database) as app:
            self.assertIsNone(app.db.execute('SELECT 1 FROM Users WHERE username = ?', ('new@example.com',)).fetchone())

    def test_admin_creation_and_customer_scope(self):
        cookie = self.login('admin')
        status, _, body = self.request('GET', '/users', cookie=cookie)
        self.assertEqual(status, 200)
        csrf = re.search(r'name="csrf" value="([a-f0-9]+)"', body).group(1)
        status, _, _ = self.request('POST', '/user-new', {
            'csrf': csrf, 'full_name': 'New Staff', 'email': 'new@example.com',
            'password': 'Password1', 'role_id': '2'}, cookie)
        self.assertEqual(status, 303)
        customer_cookie = self.login('customer')
        self.assertEqual(self.request('GET', '/profile', cookie=customer_cookie)[0], 200)
        self.assertEqual(self.request('GET', '/users', cookie=customer_cookie)[0], 403)
