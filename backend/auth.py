"""Auth + credit accounting. JWT (HS256) + SQLite, no external services."""

import os
import time
import sqlite3
import hashlib
import hmac
import base64
import json
import secrets
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.db")
SECRET = os.getenv("APP_SECRET", "dev-secret-change-me-in-production")

# --- Naming note -------------------------------------------------------
# The legacy schema called the page counter "minutes" (inherited from the
# SubtitleHub project, where it really was minutes).  For SheetHub the unit
# has always been *pages*.  The columns were renamed to `pages` by
# `_migrate_minutes_to_pages()` below; the old names are kept only as
# aliases for backwards compatibility with existing code paths.
FREE_MINUTES = float(os.getenv("FREE_MINUTES", "0"))
FREE_DAILY_RUNS = int(os.getenv("FREE_DAILY_RUNS", "5"))
GUEST_DAILY_RUNS = int(os.getenv("GUEST_DAILY_RUNS", "5"))
# Lifetime caps (anti-brush): no daily refresh, free trial is 5 pages total
# NOTE: FREE_MINUTES must stay 0 — free trial is tracked via usage table,
# initial balance would otherwise leak extra pages into paid balance.
GUEST_LIFETIME_RUNS = int(os.getenv("GUEST_LIFETIME_RUNS", "2"))
FREE_LIFETIME_RUNS = int(os.getenv("FREE_LIFETIME_RUNS", "5"))
FREE_LIFETIME_PAGES = float(os.getenv("FREE_LIFETIME_PAGES", "5"))
GUEST_LIFETIME_PAGES = float(os.getenv("GUEST_LIFETIME_PAGES", "2"))

# --- tiny JWT (HS256), no external deps ---

def _b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64u_dec(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def make_token(user_id: str, email: str, days: int = 30) -> str:
    header = _b64u(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = _b64u(
        json.dumps({"sub": user_id, "email": email, "exp": int(time.time()) + days * 86400}).encode()
    )
    signing = f"{header}.{payload}".encode()
    sig = _b64u(hmac.new(SECRET.encode(), signing, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def verify_token(token: str):
    try:
        header, payload, sig = token.split(".")
    except ValueError:
        return None
    signing = f"{header}.{payload}".encode()
    expected = _b64u(hmac.new(SECRET.encode(), signing, hashlib.sha256).digest())
    if not hmac.compare_digest(expected, sig):
        return None
    try:
        data = json.loads(_b64u_dec(payload))
    except Exception:
        return None
    if data.get("exp", 0) < time.time():
        return None
    return data


# --- database ---

def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db():
    conn = _connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with db() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                pages REAL DEFAULT 0,
                pages_used REAL DEFAULT 0
            )"""
        )
        c.execute(
            """CREATE TABLE IF NOT EXISTS usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                ip TEXT,
                day TEXT,
                runs INTEGER DEFAULT 0,
                pages INTEGER DEFAULT 0,
                UNIQUE (user_id, day)
            )"""
        )
        c.execute(
            """CREATE TABLE IF NOT EXISTS purchases (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                product TEXT NOT NULL,
                pages REAL NOT NULL,
                created_at INTEGER NOT NULL,
                status TEXT DEFAULT 'pending'
            )"""
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_usage_user_day ON usage(user_id, day)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_usage_ip_day ON usage(ip, day)")
        c.execute(
            """CREATE TABLE IF NOT EXISTS results (
                id TEXT PRIMARY KEY,
                job_id TEXT NOT NULL,
                user_id TEXT,
                ip TEXT,
                file_name TEXT,
                quality_score REAL DEFAULT 0,
                transaction_count INTEGER DEFAULT 0,
                tables_data TEXT,
                transactions_data TEXT,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                view_count INTEGER DEFAULT 0
            )"""
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_results_created ON results(created_at)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_results_expires ON results(expires_at)")


def _migrate_minutes_to_pages() -> None:
    """
    Rename the legacy `minutes` columns to `pages`.

    The old names came from the SubtitleHub project where the unit really was
    minutes.  For SheetHub the unit has always been pages, so the schema is
    corrected here.  The migration is idempotent and preserves all existing
    values — it only renames columns.
    """
    renames = [
        ("users", "minutes", "pages"),
        ("users", "minutes_used", "pages_used"),
        ("usage", "minutes", "pages"),
        ("purchases", "minutes", "pages"),
    ]
    with db() as c:
        for table, old, new in renames:
            try:
                cols = {r["name"] for r in c.execute(f"PRAGMA table_info({table})").fetchall()}
            except sqlite3.Error:
                continue
            if not cols:
                continue
            if old in cols and new not in cols:
                try:
                    c.execute(f"ALTER TABLE {table} RENAME COLUMN {old} TO {new}")
                    print(f"[migrate] {table}.{old} -> {new}")
                except sqlite3.Error as e:
                    print(f"[migrate] {table}.{old} rename failed: {e}")


def hash_password(pw: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 120_000).hex()
    return f"{salt}${h}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        salt, _ = stored.split("$", 1)
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(pw, salt), stored)


# --- usage / credits ---

def today() -> str:
    return time.strftime("%Y-%m-%d")


def get_usage(user_id: str | None, ip: str | None) -> tuple[int, int]:
    """Return (runs_today, pages_today) for a user or an anonymous IP."""
    with db() as c:
        if user_id:
            row = c.execute(
                "SELECT runs, pages FROM usage WHERE user_id=? AND day=?",
                (user_id, today()),
            ).fetchone()
        else:
            row = c.execute(
                "SELECT runs, pages FROM usage WHERE ip=? AND day=? AND user_id IS NULL",
                (ip or "", today()),
            ).fetchone()
    if not row:
        return 0, 0
    return int(row["runs"]), int(row["pages"])


def get_lifetime_runs(user_id: str | None, ip: str | None) -> int:
    """Total runs ever (anti-brush): guests by IP, users by user_id."""
    with db() as c:
        if user_id:
            row = c.execute(
                "SELECT COALESCE(SUM(runs),0) FROM usage WHERE user_id=?",
                (user_id,),
            ).fetchone()
        else:
            row = c.execute(
                "SELECT COALESCE(SUM(runs),0) FROM usage WHERE ip=? AND user_id IS NULL",
                (ip or "",),
            ).fetchone()
    return int(row[0]) if row and row[0] else 0


def get_lifetime_pages(user_id: str | None, ip: str | None) -> float:
    """Total pages ever consumed."""
    with db() as c:
        if user_id:
            row = c.execute(
                "SELECT COALESCE(SUM(pages),0) FROM usage WHERE user_id=?",
                (user_id,),
            ).fetchone()
        else:
            row = c.execute(
                "SELECT COALESCE(SUM(pages),0) FROM usage WHERE ip=? AND user_id IS NULL",
                (ip or "",),
            ).fetchone()
    try:
        return float(row[0]) if row and row[0] else 0.0
    except (TypeError, ValueError):
        return 0.0


def has_paid_purchase(user_id: str) -> bool:
    with db() as c:
        row = c.execute(
            "SELECT COUNT(*) FROM purchases WHERE user_id=? AND status='paid'",
            (user_id,),
        ).fetchone()
    return bool(row and row[0])


def record_usage(user_id: str | None, ip: str | None, pages: float = 0.0) -> None:
    """Record a conversion. Paid balance (users.pages_used) is only touched
    for users who already paid — free trial stays in `usage` table only."""
    with db() as c:
        if user_id:
            if has_paid_purchase(user_id):
                c.execute(
                    """INSERT INTO usage (user_id, ip, day, runs, pages) VALUES (?,?,?,1,?)
                       ON CONFLICT(user_id, day) DO UPDATE SET runs=runs+1, pages=pages+excluded.pages""",
                    (user_id, ip, today(), pages),
                )
                c.execute("UPDATE users SET pages_used=pages_used+? WHERE id=?", (pages, user_id))
            else:
                # free trial: usage table only, never eat into future paid balance
                c.execute(
                    """INSERT INTO usage (user_id, ip, day, runs, pages) VALUES (?,?,?,1,?)
                       ON CONFLICT(user_id, day) DO UPDATE SET runs=runs+1, pages=pages+excluded.pages""",
                    (user_id, ip, today(), pages),
                )
        else:
            # user_id is NULL here, so it cannot be part of a unique index.
            # Update the guest row explicitly instead of relying on ON CONFLICT.
            res = c.execute(
                """UPDATE usage SET runs=runs+1, pages=pages+?
                   WHERE ip=? AND day=? AND user_id IS NULL""",
                (pages, ip or "", today()),
            )
            if res.rowcount == 0:
                c.execute(
                    "INSERT INTO usage (user_id, ip, day, runs, pages) VALUES (NULL,?,?,1,?)",
                    (ip or "", today(), pages),
                )


def user_pages(user_id: str) -> float:
    """Remaining paid page balance."""
    with db() as c:
        row = c.execute("SELECT pages, pages_used FROM users WHERE id=?", (user_id,)).fetchone()
    if not row:
        return 0.0
    return max(0.0, float(row["pages"]) - float(row["pages_used"]))


# Backwards-compatible alias (the old name used "minutes" for the same unit).
user_minutes = user_pages


def add_pages(user_id: str, pages: float) -> None:
    with db() as c:
        c.execute("UPDATE users SET pages=pages+? WHERE id=?", (pages, user_id))


# Backwards-compatible alias.
add_minutes = add_pages


def create_user(email: str, password: str) -> tuple[str | None, str | None]:
    email = email.strip().lower()
    uid = secrets.token_hex(16)
    with db() as c:
        exists = c.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
        if exists:
            return None, "Email already registered"
        c.execute(
            "INSERT INTO users (id, email, password_hash, created_at, pages, pages_used) VALUES (?,?,?,?,?,?)",
            (uid, email, hash_password(password), int(time.time()), FREE_MINUTES, 0.0),
        )
    return uid, None


def find_user(email: str):
    with db() as c:
        return c.execute("SELECT * FROM users WHERE email=?", (email.strip().lower(),)).fetchone()


def get_or_create_oauth_user(email: str, provider: str = "google"):
    """Find a user by email, or create one for OAuth sign-ins (no password)."""
    email = email.strip().lower()
    with db() as c:
        row = c.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if row:
            return dict(row)
        uid = secrets.token_hex(16)
        placeholder = f"{provider}-oauth${secrets.token_hex(32)}"
        c.execute(
            "INSERT INTO users (id, email, password_hash, created_at, pages, pages_used) VALUES (?,?,?,?,?,?)",
            (uid, email, placeholder, int(time.time()), FREE_MINUTES, 0.0),
        )
        row = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        return dict(row)


def create_purchase(user_id: str, product: str, pages: float) -> str:
    pid = secrets.token_hex(12)
    with db() as c:
        c.execute(
            "INSERT INTO purchases (id, user_id, product, pages, created_at, status) VALUES (?,?,?,?,?,'pending')",
            (pid, user_id, product, pages, int(time.time())),
        )
    return pid


def get_purchase(purchase_id: str):
    """Return a purchase row (dict) or None."""
    with db() as c:
        row = c.execute("SELECT * FROM purchases WHERE id=?", (purchase_id,)).fetchone()
    return dict(row) if row else None


def complete_purchase(purchase_id: str) -> tuple[bool, str]:
    with db() as c:
        row = c.execute("SELECT * FROM purchases WHERE id=?", (purchase_id,)).fetchone()
        if not row:
            return False, "Purchase not found"
        if row["status"] == "paid":
            return True, "already paid"
        c.execute("UPDATE purchases SET status='paid' WHERE id=?", (purchase_id,))
        c.execute("UPDATE users SET pages=pages+? WHERE id=?", (row["pages"], row["user_id"]))
    return True, "ok"


# --- Results (public shareable pages) ---

def save_result(job_id: str, tables_data: dict, transactions_data: list, quality_score: float,
                user_id: str | None = None, ip: str | None = None, file_name: str = "") -> str:
    """Save conversion result for public sharing. Returns result_id."""
    result_id = secrets.token_urlsafe(16)
    now = int(time.time())
    expires_at = now + (7 * 86400)  # 7 days TTL
    
    with db() as c:
        c.execute(
            """INSERT INTO results 
               (id, job_id, user_id, ip, file_name, quality_score, transaction_count, 
                tables_data, transactions_data, created_at, expires_at, view_count)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (result_id, job_id, user_id, ip, file_name, quality_score, len(transactions_data),
             json.dumps(tables_data), json.dumps(transactions_data), now, expires_at, 0)
        )
    return result_id


def get_result(result_id: str) -> dict | None:
    """Get public result by result_id. Increments view_count."""
    with db() as c:
        row = c.execute("SELECT * FROM results WHERE id=?", (result_id,)).fetchone()
    
    if not row:
        return None
    
    # Check expiration
    if row["expires_at"] < time.time():
        # Delete expired result
        with db() as c:
            c.execute("DELETE FROM results WHERE id=?", (result_id,))
        return None
    
    # Increment view count
    with db() as c:
        c.execute("UPDATE results SET view_count=view_count+1 WHERE id=?", (result_id,))
    
    # Return result data
    result = {
        "result_id": row["id"],
        "job_id": row["job_id"],
        "file_name": row["file_name"],
        "quality_score": row["quality_score"],
        "transaction_count": row["transaction_count"],
        "tables": json.loads(row["tables_data"] or "[]"),
        "transactions": json.loads(row["transactions_data"] or "[]"),
        "created_at": row["created_at"],
        "view_count": row["view_count"],
    }
    return result


def cleanup_expired_results():
    """Delete expired results (called periodically)."""
    now = int(time.time())
    with db() as c:
        c.execute("DELETE FROM results WHERE expires_at < ?", (now,))


init_db()
_migrate_minutes_to_pages()
