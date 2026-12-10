-- SQLite dùng cho bài kiểm thử Python. Các bảng RBAC bám theo thiết kế VR1.
CREATE TABLE IF NOT EXISTS Roles (
    id_role INTEGER PRIMARY KEY,
    role_name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS Users (
    id_user INTEGER PRIMARY KEY AUTOINCREMENT,
    role_id INTEGER NOT NULL REFERENCES Roles(id_role) ON DELETE RESTRICT,
    username TEXT NOT NULL UNIQUE CHECK(length(username) BETWEEN 1 AND 64),
    password_hash TEXT NOT NULL,
    full_name TEXT NOT NULL CHECK(length(trim(full_name)) BETWEEN 1 AND 120),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1))
);
CREATE TABLE IF NOT EXISTS Permissions (permission_code TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS RolePermissions (
    role_id INTEGER NOT NULL REFERENCES Roles(id_role) ON DELETE RESTRICT,
    permission_code TEXT NOT NULL REFERENCES Permissions(permission_code) ON DELETE RESTRICT,
    PRIMARY KEY(role_id, permission_code)
);
CREATE TABLE IF NOT EXISTS Sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES Users(id_user) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS Contracts (
    id_contract INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL REFERENCES Users(id_user) ON DELETE RESTRICT,
    description TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS WorkReports (
    id_report INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES Users(id_user) ON DELETE RESTRICT,
    content TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS Vehicles (
    id_vehicle INTEGER PRIMARY KEY AUTOINCREMENT,
    model TEXT NOT NULL
);
