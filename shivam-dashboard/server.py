"""
Shivam Solar — dashboard server.

Serves index.html and stores the full dashboard state (branding, sites,
readings) in a small SQLite database so the data survives reloads and is
shared across browsers. It also hosts the login/user accounts used by the
admin panel and the customer "My data" view: passwords are stored only as
PBKDF2 hashes and sessions are bearer tokens kept in the same database.

Run:  python server.py      ->  http://localhost:8001
"""

import hashlib
import json
import os
import re
import secrets
import sqlite3
import threading
import time
import webbrowser

from flask import Flask, jsonify, request, send_from_directory

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE, "data")
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "dashboard.db")
MAX_PAYLOAD = 8 * 1024 * 1024  # photo uploads are stored as data URLs

DISTRICTS = ["Jaipur", "Jodhpur", "Udaipur", "Kota", "Ajmer", "Bikaner", "Alwar", "Bhilwara"]
ROLES = ["Administrator", "Customer", "Field engineer", "Sub user"]
USER_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,31}$")
ACCENT_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

app = Flask(__name__, static_folder=BASE, static_url_path="")


def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120000)
    return salt.hex() + "$" + digest.hex()


def verify_password(stored, password):
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 120000
        )
        return secrets.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def seed_users(conn):
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count:
        return
    now = time.time()
    demo = [
        ("admin", "Shivam Rai", "Administrator", DISTRICTS, ""),
        ("customer", "Priya Nair", "Customer", ["Jaipur", "Ajmer"], "#3ddc97"),
        ("engineer", "Neha Verma", "Field engineer", ["Jaipur", "Jodhpur"], ""),
        ("subuser", "Amit Kumar", "Sub user", ["Jaipur"], ""),
    ]
    for user_id, name, role, districts, accent in demo:
        conn.execute(
            """
            INSERT INTO users (user_id, name, role, districts, password_hash, status, created_at, accent)
            VALUES (?, ?, ?, ?, ?, 'active', ?, ?)
            """,
            (user_id, name, role, json.dumps(districts), hash_password("grid123"), now, accent),
        )


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS dashboard_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            payload TEXT NOT NULL,
            updated REAL NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            role TEXT NOT NULL,
            districts TEXT NOT NULL DEFAULT '[]',
            password_hash TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            created_at REAL NOT NULL,
            accent TEXT NOT NULL DEFAULT ''
        )
        """
    )
    cols = [r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
    if "accent" not in cols:
        conn.execute("ALTER TABLE users ADD COLUMN accent TEXT NOT NULL DEFAULT ''")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS shares (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at REAL NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            created_at REAL NOT NULL
        )
        """
    )
    seed_users(conn)
    conn.execute("UPDATE users SET accent = '#3ddc97' WHERE user_id = 'customer' AND accent = ''")
    return conn


def parse_districts(value):
    if not isinstance(value, list):
        return []
    return [d for d in DISTRICTS if d in value]


def parse_accent(value):
    v = str(value or "").strip()
    return v if ACCENT_RE.match(v) else ""


def current_user():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header[7:].strip()
    if not token:
        return None
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.user_id, u.name, u.role, u.districts, u.status, u.accent
            FROM sessions s JOIN users u ON u.id = s.user_id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
    if not row or row[5] != "active":
        return None
    return {
        "id": row[0],
        "userId": row[1],
        "name": row[2],
        "role": row[3],
        "districts": json.loads(row[4] or "[]"),
        "status": row[5],
        "accent": row[6] or "",
    }


def admin_guard():
    user = current_user()
    if not user:
        return None, (jsonify({"error": "Sign in required"}), 401)
    if user["role"] != "Administrator":
        return None, (jsonify({"error": "Administrator access only"}), 403)
    return user, None


def user_json(row):
    return {
        "id": row[0],
        "userId": row[1],
        "name": row[2],
        "role": row[3],
        "districts": json.loads(row[4] or "[]"),
        "status": row[5],
        "createdAt": row[6],
        "accent": row[7] or "",
    }


@app.get("/")
def index():
    return send_from_directory(BASE, "index.html")


@app.get("/login")
def login_page():
    return send_from_directory(os.path.join(BASE, "login"), "index.html")


@app.get("/api/state")
def read_state():
    with get_db() as conn:
        row = conn.execute(
            "SELECT payload, updated FROM dashboard_state WHERE id = 1"
        ).fetchone()
    if not row:
        return jsonify({"state": None, "updated": None})
    try:
        state = json.loads(row[0])
    except json.JSONDecodeError:
        state = None
    return jsonify({"state": state, "updated": row[1]})


@app.put("/api/state")
def write_state():
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or "state" not in body:
        return jsonify({"error": "send {\"state\": {...}}"}), 400

    payload = json.dumps(body["state"], separators=(",", ":"), ensure_ascii=False)
    if len(payload.encode("utf-8")) > MAX_PAYLOAD:
        return jsonify({"error": "payload too large"}), 413

    now = time.time()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO dashboard_state (id, payload, updated)
            VALUES (1, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                payload = excluded.payload,
                updated = excluded.updated
            """,
            (payload, now),
        )
    return jsonify({"ok": True, "updated": now})


@app.get("/api/health")
def health():
    return jsonify({"ok": True, "db": DB_PATH})


@app.post("/api/auth/login")
def auth_login():
    body = request.get_json(silent=True) or {}
    user_id = str(body.get("userId") or "").strip().lower()
    password = str(body.get("password") or "")
    if not user_id or not password:
        return jsonify({"error": "User ID and password required"}), 400

    with get_db() as conn:
        row = conn.execute(
            """
            SELECT id, user_id, name, role, districts, password_hash, status, accent
            FROM users WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()
        if not row or not verify_password(row[5], password):
            return jsonify({"error": "Wrong user ID or password"}), 401
        if row[6] != "active":
            return jsonify({"error": "This account is disabled"}), 403
        token = secrets.token_hex(24)
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)",
            (token, row[0], time.time()),
        )
        user = {
            "userId": row[1],
            "name": row[2],
            "role": row[3],
            "districts": json.loads(row[4] or "[]"),
            "accent": row[7] or "",
        }
    return jsonify({"token": token, "user": user})


@app.get("/api/auth/me")
def auth_me():
    user = current_user()
    if not user:
        return jsonify({"error": "Not signed in"}), 401
    return jsonify({"user": {k: user[k] for k in ("userId", "name", "role", "districts", "accent")}})


@app.post("/api/auth/logout")
def auth_logout():
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        token = header[7:].strip()
        with get_db() as conn:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    return jsonify({"ok": True})


@app.get("/api/users")
def list_users():
    _user, err = admin_guard()
    if err:
        return err
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT id, user_id, name, role, districts, status, created_at, accent
            FROM users ORDER BY id
            """
        ).fetchall()
    return jsonify({"users": [user_json(r) for r in rows]})


@app.post("/api/users")
def create_user():
    _user, err = admin_guard()
    if err:
        return err
    body = request.get_json(silent=True) or {}
    user_id = str(body.get("userId") or "").strip().lower()
    name = str(body.get("name") or "").strip()
    password = str(body.get("password") or "")
    role = body.get("role")
    status = body.get("status") or "active"
    districts = parse_districts(body.get("districts"))
    accent = parse_accent(body.get("accent"))

    if not USER_ID_RE.match(user_id):
        return jsonify({"error": "User ID must be 3-32 characters: a-z, 0-9, dot, dash or underscore"}), 400
    if not name:
        return jsonify({"error": "Name is required"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400
    if role not in ROLES:
        return jsonify({"error": "Unknown role"}), 400
    if status not in ("active", "disabled"):
        return jsonify({"error": "Unknown status"}), 400

    try:
        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO users (user_id, name, role, districts, password_hash, status, created_at, accent)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, name, role, json.dumps(districts), hash_password(password), status, time.time(), accent),
            )
    except sqlite3.IntegrityError:
        return jsonify({"error": "That user ID already exists"}), 409
    return jsonify({"ok": True})


@app.put("/api/users/<int:uid>")
def update_user(uid):
    admin, err = admin_guard()
    if err:
        return err
    body = request.get_json(silent=True) or {}
    with get_db() as conn:
        row = conn.execute(
            "SELECT user_id, name, role, districts, status, accent FROM users WHERE id = ?",
            (uid,),
        ).fetchone()
        if not row:
            return jsonify({"error": "Account not found"}), 404

        name = str(body.get("name") or row[1]).strip()
        role = body.get("role") or row[2]
        status = body.get("status") or row[4]
        districts = parse_districts(body.get("districts")) if "districts" in body else json.loads(row[3] or "[]")
        accent = parse_accent(body.get("accent")) if "accent" in body else (row[5] or "")
        password = str(body.get("password") or "")

        if not name:
            return jsonify({"error": "Name is required"}), 400
        if role not in ROLES:
            return jsonify({"error": "Unknown role"}), 400
        if status not in ("active", "disabled"):
            return jsonify({"error": "Unknown status"}), 400
        if password and len(password) < 6:
            return jsonify({"error": "Password must be at least 6 characters"}), 400
        if uid == admin["id"] and status != "active":
            return jsonify({"error": "You cannot disable your own account"}), 400
        if row[2] == "Administrator" and (role != "Administrator" or status != "active"):
            remaining = conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'Administrator' AND status = 'active' AND id != ?",
                (uid,),
            ).fetchone()[0]
            if remaining == 0:
                return jsonify({"error": "Keep at least one active administrator"}), 400

        conn.execute(
            "UPDATE users SET name = ?, role = ?, districts = ?, status = ?, accent = ? WHERE id = ?",
            (name, role, json.dumps(districts), status, accent, uid),
        )
        if password:
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(password), uid))
        if status != "active":
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (uid,))
    return jsonify({"ok": True})


@app.delete("/api/users/<int:uid>")
def delete_user(uid):
    admin, err = admin_guard()
    if err:
        return err
    if uid == admin["id"]:
        return jsonify({"error": "You cannot delete your own account"}), 400
    with get_db() as conn:
        row = conn.execute("SELECT role, status FROM users WHERE id = ?", (uid,)).fetchone()
        if not row:
            return jsonify({"error": "Account not found"}), 404
        if row[0] == "Administrator" and row[1] == "active":
            remaining = conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'Administrator' AND status = 'active' AND id != ?",
                (uid,),
            ).fetchone()[0]
            if remaining == 0:
                return jsonify({"error": "Keep at least one active administrator"}), 400
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (uid,))
        conn.execute("DELETE FROM shares WHERE user_id = ?", (uid,))
        conn.execute("DELETE FROM users WHERE id = ?", (uid,))
    return jsonify({"ok": True})


def share_state_payload(token):
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.user_id, u.name, u.role, u.districts, u.status, u.accent
            FROM shares s JOIN users u ON u.id = s.user_id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
        if not row or row[5] != "active":
            return None
        districts = json.loads(row[4] or "[]")
        state_row = conn.execute(
            "SELECT payload, updated FROM dashboard_state WHERE id = 1"
        ).fetchone()
    ops = {}
    updated = None
    if state_row:
        updated = state_row[1]
        try:
            ops = (json.loads(state_row[0]) or {}).get("ops") or {}
        except json.JSONDecodeError:
            ops = {}

    poles = [p for p in (ops.get("poles") or []) if p.get("district") in districts]
    faults = [f for f in (ops.get("faults") or []) if f.get("district") in districts]
    open_faults = sorted(
        [f for f in faults if f.get("status") == "open"],
        key=lambda f: f.get("reportedAt") or 0,
        reverse=True,
    )
    per_district = []
    for d in districts:
        group = [p for p in poles if p.get("district") == d]
        per_district.append({
            "district": d,
            "poles": len(group),
            "online": len([p for p in group if p.get("status") == "healthy"]),
            "faulty": len([p for p in group if p.get("status") == "fault"]),
            "offline": len([p for p in group if p.get("status") in ("offline", "unplugged")]),
            "openFaults": len([f for f in open_faults if f.get("district") == d]),
        })

    return {
        "ok": True,
        "user": {"name": row[2], "role": row[3], "districts": districts, "accent": row[6] or ""},
        "generatedAt": time.time(),
        "updated": updated,
        "summary": {
            "poles": len(poles),
            "online": len([p for p in poles if p.get("status") == "healthy"]),
            "faulty": len([p for p in poles if p.get("status") == "fault"]),
            "offline": len([p for p in poles if p.get("status") in ("offline", "unplugged")]),
            "openFaults": len(open_faults),
            "districts": per_district,
        },
        "poles": [
            {
                "id": p.get("id"),
                "pole": p.get("pole"),
                "district": p.get("district"),
                "ward": p.get("ward"),
                "controllerId": p.get("controllerId"),
                "load": p.get("load"),
                "status": p.get("status"),
                "lastSeen": p.get("lastSeen"),
            }
            for p in poles[:400]
        ],
        "faults": [
            {
                "id": f.get("id"),
                "type": f.get("type"),
                "pole": f.get("pole"),
                "district": f.get("district"),
                "reportedAt": f.get("reportedAt"),
                "status": f.get("status"),
            }
            for f in open_faults[:20]
        ],
    }


@app.post("/api/share")
def create_share():
    user = current_user()
    if not user:
        return jsonify({"error": "Sign in required"}), 401
    token = secrets.token_urlsafe(18)
    with get_db() as conn:
        conn.execute("DELETE FROM shares WHERE user_id = ?", (user["id"],))
        conn.execute(
            "INSERT INTO shares (token, user_id, created_at) VALUES (?, ?, ?)",
            (token, user["id"], time.time()),
        )
    return jsonify({"ok": True, "token": token, "path": "/#/share/" + token})


@app.delete("/api/share")
def revoke_share():
    user = current_user()
    if not user:
        return jsonify({"error": "Sign in required"}), 401
    with get_db() as conn:
        conn.execute("DELETE FROM shares WHERE user_id = ?", (user["id"],))
    return jsonify({"ok": True})


@app.get("/api/share/<token>")
def read_share(token):
    data = share_state_payload(token)
    if not data:
        return jsonify({"error": "This share link is not active"}), 404
    return jsonify(data)


if __name__ == "__main__":
    # Separate project -> separate port so it can run beside the original.
    port = int(os.environ.get("PORT", "8001"))
    url = "http://localhost:%d/login" % port
    print("Shivam Solar dashboard -> %s" % url)
    # Open the browser only after the server has had a moment to bind.
    threading.Timer(2.0, lambda: webbrowser.open(url)).start()
    app.run(host="0.0.0.0", port=port, debug=False)
