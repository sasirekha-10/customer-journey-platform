
import uuid
import json
from datetime import datetime, timedelta

from database import get_connection


def create_event(customer_id, event_type, payload=None,
                 delay_seconds=0, event_id=None):

    event_id = event_id or str(uuid.uuid4())

    scheduled_at = (
        datetime.now() + timedelta(seconds=delay_seconds)
    ).strftime("%Y-%m-%d %H:%M:%S")

    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT OR IGNORE INTO events
            (event_id, customer_id, event_type, payload,
             status, attempts, scheduled_at, created_at)
            VALUES (?, ?, ?, ?, 'Pending', 0, ?, ?)
        """, (
            event_id,
            customer_id,
            event_type,
            json.dumps(payload or {}),
            scheduled_at,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        return cursor.rowcount == 1


def get_due_events(limit=100):
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM events
            WHERE status = 'Pending'
            AND scheduled_at <= ?
            ORDER BY id ASC
            LIMIT ?
        """, (current_time, limit)).fetchall()

        return [dict(row) for row in rows]


def get_failed_events():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM events
            WHERE status = 'Failed'
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]


def update_event(event_id, status, error=None):
    with get_connection() as conn:
        conn.execute("""
            UPDATE events
            SET status = ?, error = ?,
                processed_at = ?
            WHERE event_id = ?
        """, (
            status,
            error,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            event_id
        ))


def mark_processing(event_id):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE events
            SET status = 'Processing',
                attempts = attempts + 1
            WHERE event_id = ? AND status = 'Pending'
        """, (event_id,))

        return cursor.rowcount == 1


def retry_event(event_id):
    with get_connection() as conn:
        conn.execute("""
            UPDATE events
            SET status = 'Pending',
                error = NULL,
                processed_at = NULL,
                scheduled_at = ?
            WHERE event_id = ? AND status = 'Failed'
        """, (
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            event_id
        ))
