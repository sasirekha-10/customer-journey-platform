
import json
import uuid
from datetime import datetime, timedelta

from database import get_connection, now


def create_event(
    customer_id,
    event_type,
    payload=None,
    delay_seconds=0,
    idempotency_key=None
):
    event_id = str(uuid.uuid4())
    scheduled_at = (
        datetime.now() + timedelta(seconds=delay_seconds)
    ).strftime("%Y-%m-%d %H:%M:%S")

    if idempotency_key is None:
        idempotency_key = event_id

    with get_connection() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO events
            (event_id, customer_id, event_type, payload,
             status, scheduled_at, created_at, idempotency_key)
            VALUES (?, ?, ?, ?, 'Pending', ?, ?, ?)
        """, (
            event_id,
            customer_id,
            event_type,
            json.dumps(payload or {}),
            scheduled_at,
            now(),
            idempotency_key
        ))

        row = conn.execute("""
            SELECT event_id FROM events
            WHERE idempotency_key = ?
        """, (idempotency_key,)).fetchone()

        return row["event_id"] if row else event_id


def get_due_events(limit=100):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM events
            WHERE status = 'Pending'
            AND scheduled_at <= ?
            ORDER BY scheduled_at ASC
            LIMIT ?
        """, (now(), limit)).fetchall()

        return [dict(row) for row in rows]


def get_events():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM events ORDER BY created_at DESC
        """).fetchall()
        return [dict(row) for row in rows]


def get_failed_events():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM events
            WHERE status = 'Failed'
            ORDER BY created_at DESC
        """).fetchall()
        return [dict(row) for row in rows]


def mark_processing(event_id):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE events
            SET status = 'Processing', attempts = attempts + 1
            WHERE event_id = ? AND status = 'Pending'
        """, (event_id,))
        return cursor.rowcount == 1


def update_event(event_id, status, error=None):
    with get_connection() as conn:
        conn.execute("""
            UPDATE events
            SET status = ?, error = ?
            WHERE event_id = ?
        """, (status, error, event_id))


def retry_event(event_id):
    with get_connection() as conn:
        conn.execute("""
            UPDATE events
            SET status = 'Pending', error = NULL,
                scheduled_at = ?
            WHERE event_id = ? AND status = 'Failed'
        """, (now(), event_id))
