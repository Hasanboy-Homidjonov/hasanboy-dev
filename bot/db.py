"""
SQLite Database Layer for Hasanboy | Dev Official Portfolio Bot
Handles Users, Granular Admins, Orders/Proposals (unread/pending/done), and Logs.
"""
import os
import sqlite3
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

DB_PATH = Path(os.getenv("DB_PATH", str(Path(__file__).resolve().parent / "portfolio_bot.db")))
UZ_TZ = timezone(timedelta(hours=5))


def now_uz() -> str:
    return datetime.now(UZ_TZ).strftime("%Y-%m-%d %H:%M")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                full_name TEXT NOT NULL DEFAULT '',
                username TEXT DEFAULT '',
                phone TEXT DEFAULT '',
                email TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                last_active TEXT NOT NULL,
                is_blocked INTEGER NOT NULL DEFAULT 0,
                blocked_at TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS admins (
                user_id INTEGER PRIMARY KEY,
                full_name TEXT DEFAULT '',
                username TEXT DEFAULT '',
                added_by INTEGER NOT NULL,
                added_at TEXT NOT NULL,
                can_view_orders INTEGER NOT NULL DEFAULT 1,
                can_mark_done INTEGER NOT NULL DEFAULT 1,
                can_reply INTEGER NOT NULL DEFAULT 1,
                can_broadcast INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                user_name TEXT NOT NULL DEFAULT '',
                username TEXT DEFAULT '',
                category TEXT NOT NULL DEFAULT 'Taklif',
                message TEXT NOT NULL,
                contact_type TEXT NOT NULL DEFAULT 'telegram',
                contact_value TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'unread',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                handled_by INTEGER DEFAULT NULL,
                admin_reply TEXT DEFAULT ''
            );
            """
        )
        # Safe migration for existing databases
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
        if "is_blocked" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN is_blocked INTEGER NOT NULL DEFAULT 0")
        if "blocked_at" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN blocked_at TEXT DEFAULT ''")


# ---------------- USERS ----------------

def upsert_user(user_id: int, full_name: str, username: Optional[str]) -> None:
    """Har bir Telegram user_id bazada qat'iy 1 marta saqlanadi (100 marta kirsa ham 1 ta unikal foydalanuvchi)."""
    ts = now_uz()
    uname = (username or "").lstrip("@")
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO users (user_id, full_name, username, created_at, last_active, is_blocked, blocked_at)
            VALUES (?, ?, ?, ?, ?, 0, '')
            ON CONFLICT(user_id) DO UPDATE SET
                full_name = excluded.full_name,
                username = excluded.username,
                last_active = excluded.last_active,
                is_blocked = 0,
                blocked_at = ''
            """,
            (user_id, full_name or "Foydalanuvchi", uname, ts, ts),
        )


def set_user_blocked(user_id: int, blocked: bool, full_name: str = "", username: Optional[str] = None) -> None:
    """Foydalanuvchi botni bloklaganda yoki blokdan chiqarganda real vaqtda saqlaydi."""
    ts = now_uz()
    uname = (username or "").lstrip("@")
    flag = 1 if blocked else 0
    b_at = ts if blocked else ""
    with get_conn() as conn:
        existing = conn.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if existing:
            if full_name:
                conn.execute(
                    "UPDATE users SET is_blocked = ?, blocked_at = ?, full_name = ?, username = ? WHERE user_id = ?",
                    (flag, b_at, full_name, uname, user_id),
                )
            else:
                conn.execute(
                    "UPDATE users SET is_blocked = ?, blocked_at = ? WHERE user_id = ?",
                    (flag, b_at, user_id),
                )
        else:
            conn.execute(
                """
                INSERT INTO users (user_id, full_name, username, created_at, last_active, is_blocked, blocked_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, full_name or f"ID {user_id}", uname, ts, ts, flag, b_at),
            )


def update_user_contact(user_id: int, contact_type: str, contact_value: str) -> None:
    with get_conn() as conn:
        if contact_type == "phone":
            conn.execute("UPDATE users SET phone = ? WHERE user_id = ?", (contact_value, user_id))
        elif contact_type == "email":
            conn.execute("UPDATE users SET email = ? WHERE user_id = ?", (contact_value, user_id))


def get_all_users() -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute("SELECT * FROM users ORDER BY last_active DESC").fetchall()


def get_users_by_filter(mode: str = "all") -> list[sqlite3.Row]:
    with get_conn() as conn:
        if mode == "blocked":
            return conn.execute(
                "SELECT * FROM users WHERE is_blocked = 1 ORDER BY blocked_at DESC, last_active DESC"
            ).fetchall()
        if mode == "active":
            return conn.execute(
                "SELECT * FROM users WHERE is_blocked = 0 ORDER BY last_active DESC"
            ).fetchall()
        return conn.execute("SELECT * FROM users ORDER BY last_active DESC").fetchall()


def find_user(query: str) -> Optional[sqlite3.Row]:
    q = query.strip().lstrip("@")
    with get_conn() as conn:
        if q.isdigit():
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (int(q),)).fetchone()
            if row:
                return row
        return conn.execute(
            "SELECT * FROM users WHERE LOWER(username) = LOWER(?) OR LOWER(full_name) LIKE LOWER(?) LIMIT 1",
            (q, f"%{q}%"),
        ).fetchone()


def get_user(user_id: int) -> Optional[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()


# ---------------- ADMINS & PERMISSIONS ----------------

VALID_PERMS = ("can_view_orders", "can_mark_done", "can_reply", "can_broadcast")


def get_admin(user_id: int) -> Optional[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute("SELECT * FROM admins WHERE user_id = ?", (user_id,)).fetchone()


def list_admins() -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute("SELECT * FROM admins ORDER BY added_at DESC").fetchall()


def add_admin(user_id: int, full_name: str, username: str, added_by: int) -> None:
    ts = now_uz()
    uname = (username or "").lstrip("@")
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO admins (user_id, full_name, username, added_by, added_at, can_view_orders, can_mark_done, can_reply, can_broadcast)
            VALUES (?, ?, ?, ?, ?, 1, 1, 1, 0)
            ON CONFLICT(user_id) DO UPDATE SET
                full_name = excluded.full_name,
                username = excluded.username
            """,
            (user_id, full_name or f"Admin {user_id}", uname, added_by, ts),
        )


def remove_admin(user_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM admins WHERE user_id = ?", (user_id,))
        return cur.rowcount > 0


def toggle_admin_perm(user_id: int, perm: str) -> Optional[int]:
    if perm not in VALID_PERMS:
        return None
    with get_conn() as conn:
        row = conn.execute(f"SELECT {perm} FROM admins WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            return None
        new_val = 0 if row[perm] else 1
        conn.execute(f"UPDATE admins SET {perm} = ? WHERE user_id = ?", (new_val, user_id))
        return new_val


def restrict_all_perms(user_id: int) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE admins SET can_view_orders = 0, can_mark_done = 0, can_reply = 0, can_broadcast = 0 WHERE user_id = ?",
            (user_id,),
        )


def grant_all_perms(user_id: int) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE admins SET can_view_orders = 1, can_mark_done = 1, can_reply = 1, can_broadcast = 1 WHERE user_id = ?",
            (user_id,),
        )


# ---------------- ORDERS / PROPOSALS ----------------

def create_order(
    user_id: int,
    user_name: str,
    username: str,
    category: str,
    message: str,
    contact_type: str,
    contact_value: str,
) -> int:
    ts = now_uz()
    uname = (username or "").lstrip("@")
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO orders (user_id, user_name, username, category, message, contact_type, contact_value, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'unread', ?, ?)
            """,
            (user_id, user_name, uname, category, message, contact_type, contact_value, ts, ts),
        )
        return int(cur.lastrowid)


def get_order(order_id: int) -> Optional[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()


def get_orders_by_filter(mode: str, limit: int = 20) -> list[sqlite3.Row]:
    """
    mode:
      'unread'  -> only status = 'unread'
      'active'  -> status IN ('unread', 'pending') (qilinmagan barchasi; 'done' chiqmaydi!)
      'done'    -> status = 'done' (bajarilganlar arxivi)
    """
    with get_conn() as conn:
        if mode == "unread":
            return conn.execute(
                "SELECT * FROM orders WHERE status = 'unread' ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        if mode == "done":
            return conn.execute(
                "SELECT * FROM orders WHERE status = 'done' ORDER BY updated_at DESC, id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        # default: active (unread + pending, excludes done!)
        return conn.execute(
            "SELECT * FROM orders WHERE status != 'done' ORDER BY CASE status WHEN 'unread' THEN 0 ELSE 1 END, id DESC LIMIT ?",
            (limit,),
        ).fetchall()


CATEGORY_BUCKETS = (
    ("web", "🌐", "Veb-sayt"),
    ("bot", "🤖", "Telegram bot"),
    ("app", "📱", "Ilova / CRM"),
    ("ads", "📢", "Reklama"),
    ("collab", "🤝", "Hamkorlik"),
    ("other", "💬", "Boshqa / Aloqa"),
)


def classify_category(cat_text: str) -> str:
    low = (cat_text or "").lower()
    if "bot" in low:
        return "bot"
    if "veb-sayt" in low or "sayt" in low or "landing" in low or "portfolio" in low:
        return "web"
    if "ilova" in low or "crm" in low or "full-stack" in low or "react" in low or "next.js" in low or "backend" in low:
        return "app"
    if "reklama" in low:
        return "ads"
    if "hamkorlik" in low or "ish taklifi" in low:
        return "collab"
    return "other"


def get_category_counts(only_active: bool = True) -> dict[str, int]:
    counts = {code: 0 for code, _, _ in CATEGORY_BUCKETS}
    with get_conn() as conn:
        if only_active:
            rows = conn.execute("SELECT category FROM orders WHERE status != 'done'").fetchall()
        else:
            rows = conn.execute("SELECT category FROM orders").fetchall()
    for r in rows:
        bucket = classify_category(r["category"])
        counts[bucket] = counts.get(bucket, 0) + 1
    return counts


def get_orders_by_category(bucket_code: str, include_done: bool = False, limit: int = 20) -> list[sqlite3.Row]:
    with get_conn() as conn:
        if include_done:
            rows = conn.execute(
                "SELECT * FROM orders WHERE status = 'done' ORDER BY updated_at DESC, id DESC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM orders WHERE status != 'done' ORDER BY CASE status WHEN 'unread' THEN 0 ELSE 1 END, id DESC"
            ).fetchall()
    matched = [r for r in rows if classify_category(r["category"]) == bucket_code]
    return matched[:limit]


def get_user_orders(user_id: int, limit: int = 10) -> list[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()


def set_order_status(order_id: int, status: str, handled_by: int) -> bool:
    ts = now_uz()
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE orders SET status = ?, updated_at = ?, handled_by = ? WHERE id = ?",
            (status, ts, handled_by, order_id),
        )
        return cur.rowcount > 0


def save_order_reply(order_id: int, reply_text: str, handled_by: int) -> None:
    ts = now_uz()
    with get_conn() as conn:
        row = conn.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
        next_status = "pending" if (row and row["status"] == "unread") else (row["status"] if row else "pending")
        conn.execute(
            "UPDATE orders SET admin_reply = ?, status = ?, updated_at = ?, handled_by = ? WHERE id = ?",
            (reply_text, next_status, ts, handled_by, order_id),
        )


def get_stats() -> dict:
    with get_conn() as conn:
        total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        blocked_users = conn.execute("SELECT COUNT(*) FROM users WHERE is_blocked = 1").fetchone()[0]
        active_users = total_users - blocked_users
        unread = conn.execute("SELECT COUNT(*) FROM orders WHERE status = 'unread'").fetchone()[0]
        pending = conn.execute("SELECT COUNT(*) FROM orders WHERE status = 'pending'").fetchone()[0]
        done = conn.execute("SELECT COUNT(*) FROM orders WHERE status = 'done'").fetchone()[0]
        admins_count = conn.execute("SELECT COUNT(*) FROM admins").fetchone()[0]
        return {
            "users": total_users,
            "active_users": active_users,
            "blocked_users": blocked_users,
            "unread": unread,
            "pending": pending,
            "active": unread + pending,
            "done": done,
            "total_orders": unread + pending + done,
            "admins": admins_count,
        }
