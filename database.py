
import sqlite3
from contextlib import contextmanager
from datetime import datetime

DB_NAME = "customers.db"


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def get_connection():
    conn = sqlite3.connect(
        DB_NAME, timeout=30, check_same_thread=False
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            status TEXT DEFAULT 'New',
            assigned_to TEXT,
            voice_status TEXT DEFAULT 'Not Started',
            call_outcome TEXT,
            journey_status TEXT DEFAULT 'Active',
            last_contact_at TEXT,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS events (
            event_id TEXT PRIMARY KEY,
            customer_id INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            payload TEXT,
            status TEXT DEFAULT 'Pending',
            scheduled_at TEXT NOT NULL,
            created_at TEXT NOT NULL,
            attempts INTEGER DEFAULT 0,
            error TEXT,
            idempotency_key TEXT UNIQUE,
            FOREIGN KEY(customer_id) REFERENCES customers(id)
        );

        CREATE TABLE IF NOT EXISTS interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            interaction_type TEXT NOT NULL,
            details TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(customer_id) REFERENCES customers(id)
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor TEXT,
            action TEXT NOT NULL,
            details TEXT,
            created_at TEXT NOT NULL
        );
        """)


def add_customer(name, email, phone):
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO customers
            (name, email, phone, created_at, last_contact_at)
            VALUES (?, ?, ?, ?, ?)
        """, (name, email, phone, now(), now()))
        return cursor.lastrowid


def get_customers():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM customers ORDER BY id DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def get_customer(customer_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM customers WHERE id = ?",
            (customer_id,)
        ).fetchone()
        return dict(row) if row else None


def update_customer(customer_id, **fields):
    allowed = {
        "status", "assigned_to", "voice_status",
        "call_outcome", "journey_status", "last_contact_at"
    }
    fields = {
        key: value for key, value in fields.items()
        if key in allowed
    }
    if not fields:
        return

    assignments = ", ".join(
        f"{key} = ?" for key in fields
    )
    values = list(fields.values()) + [customer_id]

    with get_connection() as conn:
        conn.execute(
            f"UPDATE customers SET {assignments} WHERE id = ?",
            values
        )


def add_interaction(customer_id, interaction_type, details):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO interactions
            (customer_id, interaction_type, details, created_at)
            VALUES (?, ?, ?, ?)
        """, (customer_id, interaction_type, details, now()))

        conn.execute("""
            UPDATE customers
            SET last_contact_at = ?
            WHERE id = ?
        """, (now(), customer_id))


def get_timeline(customer_id):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT interaction_type, details, created_at
            FROM interactions
            WHERE customer_id = ?
            ORDER BY id DESC
        """, (customer_id,)).fetchall()
        return [dict(row) for row in rows]


def add_audit(actor, action, details=""):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO audit_logs
            (actor, action, details, created_at)
            VALUES (?, ?, ?, ?)
        """, (actor, action, details, now()))


def get_audit_logs():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM audit_logs
            ORDER BY id DESC LIMIT 500
        """).fetchall()
        return [dict(row) for row in rows]


def get_stats():
    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM customers"
        ).fetchone()[0]

        interested = conn.execute("""
            SELECT COUNT(*) FROM customers
            WHERE call_outcome = 'Interested'
        """).fetchone()[0]

        active = conn.execute("""
            SELECT COUNT(*) FROM customers
            WHERE journey_status = 'Active'
        """).fetchone()[0]

        return {
            "total": total,
            "interested": interested,
            "active": active
        }


def get_inactive_customers(hours=24):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM customers
            WHERE journey_status = 'Active'
            AND last_contact_at <= datetime('now', ?)
        """, (f"-{int(hours)} hours",)).fetchall()
        return [dict(row) for row in rows]
