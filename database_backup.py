
import sqlite3
import json
from contextlib import contextmanager
from datetime import datetime

DB_NAME = "customers.db"


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def get_connection():
    conn = sqlite3.connect(
        DB_NAME,
        timeout=30,
        check_same_thread=False
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")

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
            email TEXT UNIQUE,
            phone TEXT,
            source TEXT DEFAULT 'Website',
            status TEXT DEFAULT 'New',
            assigned_to TEXT,
            created_at TEXT
        );

        CREATE TABLE IF NOT EXISTS journeys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER UNIQUE,
            status TEXT DEFAULT 'Active',
            current_step TEXT DEFAULT 'Lead Created',
            voice_status TEXT DEFAULT 'Not Started',
            whatsapp_status TEXT DEFAULT 'Not Started',
            outcome TEXT DEFAULT 'Pending',
            updated_at TEXT,
            FOREIGN KEY(customer_id) REFERENCES customers(id)
        );

        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id TEXT UNIQUE,
            customer_id INTEGER,
            event_type TEXT,
            payload TEXT,
            status TEXT DEFAULT 'Pending',
            attempts INTEGER DEFAULT 0,
            scheduled_at TEXT,
            created_at TEXT,
            processed_at TEXT,
            error TEXT,
            FOREIGN KEY(customer_id) REFERENCES customers(id)
        );

        CREATE TABLE IF NOT EXISTS interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
            channel TEXT,
            action TEXT,
            details TEXT,
            status TEXT,
            created_at TEXT,
            FOREIGN KEY(customer_id) REFERENCES customers(id)
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor TEXT,
            action TEXT,
            details TEXT,
            created_at TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_events_status
        ON events(status, scheduled_at);

        CREATE INDEX IF NOT EXISTS idx_interactions_customer
        ON interactions(customer_id);
        """)


def add_customer(name, email, phone, source="Website"):
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO customers
            (name, email, phone, source, status, created_at)
            VALUES (?, ?, ?, ?, 'New', ?)
        """, (name, email or None, phone, source, now()))

        customer_id = cursor.lastrowid

        conn.execute("""
            INSERT INTO journeys
            (customer_id, status, current_step, updated_at)
            VALUES (?, 'Active', 'Lead Created', ?)
        """, (customer_id, now()))

        return customer_id


def get_customers():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT c.*, j.status AS journey_status,
                   j.current_step, j.voice_status,
                   j.whatsapp_status, j.outcome
            FROM customers c
            LEFT JOIN journeys j ON c.id = j.customer_id
            ORDER BY c.id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_customer(customer_id):
    with get_connection() as conn:
        row = conn.execute("""
            SELECT c.*, j.status AS journey_status,
                   j.current_step, j.voice_status,
                   j.whatsapp_status, j.outcome
            FROM customers c
            LEFT JOIN journeys j ON c.id = j.customer_id
            WHERE c.id = ?
        """, (customer_id,)).fetchone()

        return dict(row) if row else None


def update_customer(customer_id, **fields):
    allowed = {"status", "assigned_to"}
    updates = {k: v for k, v in fields.items() if k in allowed}

    if not updates:
        return

    query = ", ".join(f"{key} = ?" for key in updates)

    with get_connection() as conn:
        conn.execute(
            f"UPDATE customers SET {query} WHERE id = ?",
            list(updates.values()) + [customer_id]
        )


def update_journey(customer_id, **fields):
    allowed = {
        "status", "current_step", "voice_status",
        "whatsapp_status", "outcome"
    }

    updates = {
        k: v for k, v in fields.items()
        if k in allowed
    }

    if not updates:
        return

    updates["updated_at"] = now()
    query = ", ".join(f"{key} = ?" for key in updates)

    with get_connection() as conn:
        conn.execute(
            f"UPDATE journeys SET {query} WHERE customer_id = ?",
            list(updates.values()) + [customer_id]
        )


def get_timeline(customer_id):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM interactions
            WHERE customer_id = ?
            ORDER BY id DESC
        """, (customer_id,)).fetchall()

        return [dict(row) for row in rows]


def log_interaction(customer_id, channel, action,
                    details="", status="Completed"):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO interactions
            (customer_id, channel, action, details, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            customer_id, channel, action,
            details, status, now()
        ))


def audit(actor, action, details=""):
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
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_events():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM events
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def get_stats():
    with get_connection() as conn:
        customers = conn.execute(
            "SELECT COUNT(*) FROM customers"
        ).fetchone()[0]

        active = conn.execute(
            "SELECT COUNT(*) FROM journeys WHERE status='Active'"
        ).fetchone()[0]

        completed = conn.execute(
            "SELECT COUNT(*) FROM journeys WHERE status='Completed'"
        ).fetchone()[0]

        failed = conn.execute(
            "SELECT COUNT(*) FROM events WHERE status='Failed'"
        ).fetchone()[0]

        pending = conn.execute(
            "SELECT COUNT(*) FROM events WHERE status='Pending'"
        ).fetchone()[0]

        return {
            "customers": customers,
            "active": active,
            "completed": completed,
            "failed": failed,
            "pending": pending
        }
