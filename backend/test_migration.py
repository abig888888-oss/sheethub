"""Database migration test — verifies the minutes -> pages rename.

Creates a legacy-schema database, runs the migration, and checks that:
  * columns were renamed
  * all values survived
  * the migration is idempotent (running twice is safe)

Run: python test_migration.py
"""
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

PASS = 0
FAIL = 0


def check(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  ✅ {name}")
    else:
        FAIL += 1
        print(f"  ❌ {name}  {detail}")


def build_legacy_db(path):
    """Create a database with the pre-migration (minutes) schema + sample rows."""
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at INTEGER NOT NULL,
            minutes REAL DEFAULT 0,
            minutes_used REAL DEFAULT 0
        );
        CREATE TABLE usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            ip TEXT,
            day TEXT,
            runs INTEGER DEFAULT 0,
            minutes INTEGER DEFAULT 0,
            UNIQUE (user_id, day)
        );
        CREATE TABLE purchases (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            product TEXT NOT NULL,
            minutes REAL NOT NULL,
            created_at INTEGER NOT NULL,
            status TEXT DEFAULT 'pending'
        );
        INSERT INTO users VALUES ('u1','a@test.local','hash',100, 600.0, 25.5);
        INSERT INTO usage VALUES (1,'u1','1.2.3.4','2026-11-01', 3, 25.5);
        INSERT INTO purchases VALUES ('p1','u1','starter', 600.0, 100, 'paid');
        """
    )
    conn.commit()
    conn.close()


def cols_of(path, table):
    conn = sqlite3.connect(path)
    names = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    conn.close()
    return names


print("=" * 60)
print("【迁移测试】minutes -> pages")

tmpdir = tempfile.mkdtemp()
db_path = os.path.join(tmpdir, "test.db")
build_legacy_db(db_path)

print()
print("【A】迁移前")
check("users 有 minutes 列", "minutes" in cols_of(db_path, "users"))
check("users 没有 pages 列", "pages" not in cols_of(db_path, "users"))
check("usage 有 minutes 列", "minutes" in cols_of(db_path, "usage"))
check("purchases 有 minutes 列", "minutes" in cols_of(db_path, "purchases"))

# Point auth at the legacy DB and let it migrate.
import auth
auth.DB_PATH = db_path
auth.init_db()
auth._migrate_minutes_to_pages()

print()
print("【B】迁移后")
cu = cols_of(db_path, "users")
cug = cols_of(db_path, "usage")
cp = cols_of(db_path, "purchases")

check("users.minutes 已重命名为 pages", "pages" in cu and "minutes" not in cu, f"got {cu}")
check("users.minutes_used 已重命名为 pages_used", "pages_used" in cu and "minutes_used" not in cu, f"got {cu}")
check("usage.minutes 已重命名为 pages", "pages" in cug and "minutes" not in cug, f"got {cug}")
check("purchases.minutes 已重命名为 pages", "pages" in cp and "minutes" not in cp, f"got {cp}")

print()
print("【C】数据完整性")
conn = sqlite3.connect(db_path)
row = conn.execute("SELECT pages, pages_used FROM users WHERE id='u1'").fetchone()
check(f"users.pages == 600.0 (got {row[0]})", abs(row[0] - 600.0) < 0.01)
check(f"users.pages_used == 25.5 (got {row[1]})", abs(row[1] - 25.5) < 0.01)

row = conn.execute("SELECT runs, pages FROM usage WHERE user_id='u1'").fetchone()
check(f"usage.pages == 25.5 (got {row[1]})", abs(row[1] - 25.5) < 0.01)

row = conn.execute("SELECT pages, status FROM purchases WHERE id='p1'").fetchone()
check(f"purchases.pages == 600.0 (got {row[0]})", abs(row[0] - 600.0) < 0.01)
check(f"purchases.status == 'paid' (got {row[1]})", row[1] == "paid")
conn.close()

print()
print("【D】幂等性（再跑一次不应该出错）")
try:
    auth._migrate_minutes_to_pages()
    auth._migrate_minutes_to_pages()
    check("重复迁移不抛异常", True)
except Exception as e:
    check("重复迁移不抛异常", False, str(e))

conn = sqlite3.connect(db_path)
row = conn.execute("SELECT pages FROM users WHERE id='u1'").fetchone()
check(f"重复迁移后数据未损坏 (got {row[0]})", abs(row[0] - 600.0) < 0.01)
conn.close()

print()
print("【E】全新数据库（无旧表）也能正常初始化")
tmpdir2 = tempfile.mkdtemp()
fresh_path = os.path.join(tmpdir2, "fresh.db")
auth.DB_PATH = fresh_path
try:
    auth.init_db()
    auth._migrate_minutes_to_pages()
    cu2 = cols_of(fresh_path, "users")
    check("新库 users 直接有 pages 列", "pages" in cu2 and "minutes" not in cu2, f"got {cu2}")
    check("新库 usage 直接有 pages 列", "pages" in cols_of(fresh_path, "usage"))
except Exception as e:
    check("新库初始化", False, str(e))

print()
print("=" * 60)
print(f"结果: {PASS} 通过 / {FAIL} 失败")
if FAIL:
    sys.exit(1)
print("✅ 全部通过")
