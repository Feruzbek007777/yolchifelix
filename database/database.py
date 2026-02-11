# database/database.py
import sqlite3
from contextlib import contextmanager
from datetime import datetime


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init()

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _ensure_columns(self, conn):
        c = conn.cursor()
        c.execute("PRAGMA table_info(users)")
        cols = {row["name"] for row in c.fetchall()}

        if "tg_name" not in cols:
            c.execute("ALTER TABLE users ADD COLUMN tg_name TEXT DEFAULT NULL")
        if "tg_username" not in cols:
            c.execute("ALTER TABLE users ADD COLUMN tg_username TEXT DEFAULT NULL")

    def _init(self):
        with self.connect() as conn:
            c = conn.cursor()

            c.execute("""CREATE TABLE IF NOT EXISTS users(
                tg_id INTEGER PRIMARY KEY,
                tg_name TEXT DEFAULT NULL,
                tg_username TEXT DEFAULT NULL,
                role TEXT DEFAULT NULL,         -- 'passenger' | 'driver' | NULL
                created_at TEXT NOT NULL,
                last_start TEXT NOT NULL
            )""")

            c.execute("""CREATE TABLE IF NOT EXISTS user_state(
                tg_id INTEGER PRIMARY KEY,
                state TEXT,
                data TEXT,
                updated_at TEXT NOT NULL
            )""")

            c.execute("""CREATE TABLE IF NOT EXISTS drivers(
                tg_id INTEGER PRIMARY KEY,
                code TEXT UNIQUE NOT NULL,      -- H1, H2...
                phone TEXT NOT NULL,
                name TEXT,
                car_model TEXT,
                car_plate TEXT,
                offers_count INTEGER NOT NULL DEFAULT 0,
                accepted_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )""")

            c.execute("""CREATE TABLE IF NOT EXISTS requests(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,             -- 'taxi' | 'mail'
                tg_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                direction TEXT NOT NULL,        -- 'toshkent_namangan' | 'namangan_toshkent'
                from_region TEXT NOT NULL,      -- 'Toshkent' or 'Namangan'
                from_district TEXT NOT NULL,
                to_region TEXT NOT NULL,
                to_district TEXT NOT NULL,
                passengers_count INTEGER,       -- taxi uchun
                mail_note TEXT,                 -- mail uchun
                phone TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'new',   -- new|closed
                created_at TEXT NOT NULL
            )""")

            c.execute("""CREATE TABLE IF NOT EXISTS offers(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id INTEGER NOT NULL,
                driver_tg_id INTEGER NOT NULL,
                price INTEGER NOT NULL,
                depart_time TEXT,
                status TEXT NOT NULL DEFAULT 'pending', -- pending|accepted|rejected
                created_at TEXT NOT NULL
            )""")

            c.execute("""CREATE TABLE IF NOT EXISTS admin_state(
                admin_tg_id INTEGER PRIMARY KEY,
                state TEXT,
                data TEXT,
                updated_at TEXT NOT NULL
            )""")

            # ✅ eski DB bo'lsa ham users ga column qo'shib qo'yamiz
            self._ensure_columns(conn)
            conn.commit()

    # ---- Users ----
    def touch_user(self, tg_id: int, tg_name: str | None = None, tg_username: str | None = None):
        now = datetime.utcnow().isoformat()
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT tg_id FROM users WHERE tg_id=?", (tg_id,))
            row = c.fetchone()
            if row:
                c.execute("""
                    UPDATE users
                    SET last_start=?,
                        tg_name=COALESCE(?, tg_name),
                        tg_username=COALESCE(?, tg_username)
                    WHERE tg_id=?
                """, (now, tg_name, tg_username, tg_id))
            else:
                c.execute("""
                    INSERT INTO users(tg_id, tg_name, tg_username, role, created_at, last_start)
                    VALUES(?,?,?,?,?,?)
                """, (tg_id, tg_name, tg_username, None, now, now))

    def get_user_role(self, tg_id: int):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT role FROM users WHERE tg_id=?", (tg_id,))
            r = c.fetchone()
            return r["role"] if r else None

    def set_user_role_if_empty(self, tg_id: int, role: str):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT role FROM users WHERE tg_id=?", (tg_id,))
            r = c.fetchone()
            if not r:
                now = datetime.utcnow().isoformat()
                c.execute("""
                    INSERT INTO users(tg_id, tg_name, tg_username, role, created_at, last_start)
                    VALUES(?,?,?,?,?,?)
                """, (tg_id, None, None, role, now, now))
                return True
            if r["role"] is None:
                c.execute("UPDATE users SET role=? WHERE tg_id=?", (role, tg_id))
                return True
            return False

    # ---- User FSM state ----
    def set_state(self, tg_id: int, state: str | None, data: dict | None = None):
        now = datetime.utcnow().isoformat()
        payload = None if data is None else __import__("json").dumps(data, ensure_ascii=False)
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("""
                INSERT INTO user_state(tg_id,state,data,updated_at) VALUES(?,?,?,?)
                ON CONFLICT(tg_id) DO UPDATE SET
                    state=excluded.state,
                    data=excluded.data,
                    updated_at=excluded.updated_at
            """, (tg_id, state, payload, now))

    def get_state(self, tg_id: int):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT state, data FROM user_state WHERE tg_id=?", (tg_id,))
            r = c.fetchone()
            if not r:
                return None, {}
            data = {}
            if r["data"]:
                data = __import__("json").loads(r["data"])
            return r["state"], data

    def clear_state(self, tg_id: int):
        self.set_state(tg_id, None, {})

    # ---- Drivers ----
    def get_driver(self, tg_id: int):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT * FROM drivers WHERE tg_id=?", (tg_id,))
            return c.fetchone()

    def next_driver_code(self):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT COUNT(*) AS cnt FROM drivers")
            cnt = c.fetchone()["cnt"]
            return f"H{cnt + 1}"

    def create_driver(self, tg_id: int, phone: str):
        now = datetime.utcnow().isoformat()
        code = self.next_driver_code()
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("INSERT INTO drivers(tg_id, code, phone, created_at) VALUES(?,?,?,?)",
                      (tg_id, code, phone, now))
        return code

    def increment_driver_offer(self, driver_tg_id: int, accepted: bool = False):
        with self.connect() as conn:
            c = conn.cursor()
            if accepted:
                c.execute("""
                    UPDATE drivers
                    SET offers_count = offers_count + 1,
                        accepted_count = accepted_count + 1
                    WHERE tg_id=?
                """, (driver_tg_id,))
            else:
                c.execute("UPDATE drivers SET offers_count = offers_count + 1 WHERE tg_id=?",
                          (driver_tg_id,))

    def update_driver_field(self, tg_id: int, field: str, value: str | None):
        if field not in {"name", "car_model", "car_plate"}:
            raise ValueError("Invalid field")
        with self.connect() as conn:
            c = conn.cursor()
            c.execute(f"UPDATE drivers SET {field}=? WHERE tg_id=?", (value, tg_id))

    def find_driver_by_code(self, code: str):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT * FROM drivers WHERE code=?", (code,))
            return c.fetchone()

    # ---- Requests ----
    def create_request(self, payload: dict) -> int:
        now = datetime.utcnow().isoformat()
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("""INSERT INTO requests(
                type,tg_id,user_name,direction,from_region,from_district,to_region,to_district,
                passengers_count,mail_note,phone,status,created_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (
                          payload["type"], payload["tg_id"], payload["user_name"], payload["direction"],
                          payload["from_region"], payload["from_district"], payload["to_region"], payload["to_district"],
                          payload.get("passengers_count"), payload.get("mail_note"), payload["phone"], "new", now
                      ))
            return c.lastrowid

    def get_request(self, request_id: int):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT * FROM requests WHERE id=?", (request_id,))
            return c.fetchone()

    def close_request(self, request_id: int):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("UPDATE requests SET status='closed' WHERE id=?", (request_id,))

    # ---- Offers ----
    def create_offer(self, request_id: int, driver_tg_id: int, price: int, depart_time: str | None):
        now = datetime.utcnow().isoformat()
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("""
                INSERT INTO offers(request_id,driver_tg_id,price,depart_time,status,created_at)
                VALUES(?,?,?,?,?,?)
            """, (request_id, driver_tg_id, price, depart_time, "pending", now))
            return c.lastrowid

    def get_offer(self, offer_id: int):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT * FROM offers WHERE id=?", (offer_id,))
            return c.fetchone()

    def set_offer_status(self, offer_id: int, status: str):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("UPDATE offers SET status=? WHERE id=?", (status, offer_id))

    # ---- Excel export ----
    def export_users(self):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("""
                SELECT
                    u.tg_name,
                    u.tg_username,
                    u.role,
                    u.tg_id,
                    d.code AS driver_code,
                    u.created_at
                FROM users u
                LEFT JOIN drivers d ON d.tg_id = u.tg_id
                ORDER BY u.created_at DESC
            """)
            return c.fetchall()

    # ---- Stats ----
    def stats(self):
        from datetime import timedelta
        today = datetime.utcnow().date()
        week_ago = today - timedelta(days=7)
        today_s = today.isoformat()
        week_s = week_ago.isoformat()
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT COUNT(*) AS c FROM requests WHERE date(created_at)=date(?) AND type='taxi'", (today_s,))
            taxi_today = c.fetchone()["c"]
            c.execute("SELECT COUNT(*) AS c FROM requests WHERE date(created_at)=date(?) AND type='mail'", (today_s,))
            mail_today = c.fetchone()["c"]

            c.execute("SELECT COUNT(*) AS c FROM offers WHERE date(created_at)=date(?) AND status='pending'", (today_s,))
            offers_pending_today = c.fetchone()["c"]
            c.execute("SELECT COUNT(*) AS c FROM offers WHERE date(created_at)=date(?) AND status='accepted'", (today_s,))
            offers_accepted_today = c.fetchone()["c"]

            c.execute("SELECT COUNT(*) AS c FROM users WHERE date(last_start)=date(?)", (today_s,))
            active_today = c.fetchone()["c"]

            c.execute("SELECT COUNT(*) AS c FROM users WHERE date(created_at) >= date(?)", (week_s,))
            started_week = c.fetchone()["c"]

            c.execute("SELECT COUNT(*) AS c FROM users")
            users_total = c.fetchone()["c"]
            c.execute("SELECT COUNT(*) AS c FROM drivers")
            drivers_total = c.fetchone()["c"]
            c.execute("SELECT COUNT(*) AS c FROM users WHERE role='passenger'")
            passengers_total = c.fetchone()["c"]

        return {
            "taxi_today": taxi_today,
            "mail_today": mail_today,
            "offers_pending_today": offers_pending_today,
            "offers_accepted_today": offers_accepted_today,
            "active_today": active_today,
            "started_week": started_week,
            "users_total": users_total,
            "drivers_total": drivers_total,
            "passengers_total": passengers_total
        }

    # ---- Admin state ----
    def set_admin_state(self, admin_id: int, state: str | None, data: dict | None = None):
        now = datetime.utcnow().isoformat()
        payload = None if data is None else __import__("json").dumps(data, ensure_ascii=False)
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("""
                INSERT INTO admin_state(admin_tg_id,state,data,updated_at) VALUES(?,?,?,?)
                ON CONFLICT(admin_tg_id) DO UPDATE SET
                    state=excluded.state,
                    data=excluded.data,
                    updated_at=excluded.updated_at
            """, (admin_id, state, payload, now))

    def get_admin_state(self, admin_id: int):
        with self.connect() as conn:
            c = conn.cursor()
            c.execute("SELECT state,data FROM admin_state WHERE admin_tg_id=?", (admin_id,))
            r = c.fetchone()
            if not r:
                return None, {}
            data = {}
            if r["data"]:
                data = __import__("json").loads(r["data"])
            return r["state"], data
