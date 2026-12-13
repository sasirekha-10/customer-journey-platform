
import json

import database as db
import events
from workflows import (
    assign_sales_rep,
    simulate_voice_outcome,
    determine_next_action
)


def publish_lead(customer_id):
    return events.create_event(
        customer_id,
        "LEAD_CREATED",
        {"source": "Website"},
        idempotency_key=f"lead-created-{customer_id}"
    )


def publish_voice_outcome(customer_id, outcome):
    return events.create_event(
        customer_id,
        "VOICE_OUTCOME",
        {"outcome": outcome},
        idempotency_key=f"manual-outcome-{customer_id}-{outcome}"
    )


def publish_whatsapp_reply(customer_id, reply):
    return events.create_event(
        customer_id,
        "WHATSAPP_REPLY",
        {"reply": reply},
        idempotency_key=f"whatsapp-reply-{customer_id}-{reply}"
    )


def process_one(event):
    event_id = event["event_id"]

    if not events.mark_processing(event_id):
        return False

    customer_id = event["customer_id"]

    try:
        customer = db.get_customer(customer_id)
        if not customer:
            raise ValueError("Customer not found")

        if customer["journey_status"] in ("Paused", "Cancelled"):
            events.update_event(event_id, "Pending")
            return False

        payload = json.loads(event.get("payload") or "{}")
        event_type = event["event_type"]

        if event_type == "LEAD_CREATED":
            handle_new_lead(customer)

        elif event_type == "VOICE_CALL":
            handle_voice_call(customer)

        elif event_type == "VOICE_OUTCOME":
            handle_voice_outcome(
                customer,
                payload.get("outcome", "No Answer")
            )

        elif event_type == "SEND_WHATSAPP":
            handle_send_whatsapp(customer)

        elif event_type == "WHATSAPP_REPLY":
            handle_whatsapp_reply(
                customer,
                payload.get("reply", "Received")
            )

        elif event_type == "REMINDER":
            handle_reminder(customer)

        elif event_type == "REACTIVATION":
            handle_reactivation(customer)

        else:
            raise ValueError(f"Unknown event: {event_type}")

        events.update_event(event_id, "Completed")
        db.add_audit(
            "System",
            "EVENT_COMPLETED",
            f"{event_type} for customer {customer_id}"
        )
        return True

    except Exception as exc:
        events.update_event(event_id, "Failed", str(exc))
        db.add_audit(
            "System",
            "EVENT_FAILED",
            f"{event_id}: {exc}"
        )
        return False


def handle_new_lead(customer):
    customer_id = customer["id"]

    representative = assign_sales_rep(customer_id)

    db.update_customer(
        customer_id,
        assigned_to=representative,
        status="Assigned",
        voice_status="Scheduled"
    )

    db.add_interaction(
        customer_id,
        "Lead Assigned",
        f"Assigned to {representative}"
    )

    events.create_event(
        customer_id,
        "VOICE_CALL",
        {"mode": "simulated"},
        delay_seconds=1,
        idempotency_key=f"voice-call-{customer_id}"
    )


def handle_voice_call(customer):
    customer_id = customer["id"]

    db.update_customer(
        customer_id,
        voice_status="Completed"
    )

    outcome = simulate_voice_outcome(customer_id)

    db.add_interaction(
        customer_id,
        "AI Voice Call",
        f"Simulated call completed. Outcome: {outcome}"
    )

    events.create_event(
        customer_id,
        "VOICE_OUTCOME",
        {"outcome": outcome},
        idempotency_key=f"voice-outcome-{customer_id}"
    )


def handle_voice_outcome(customer, outcome):
    customer_id = customer["id"]

    db.update_customer(
        customer_id,
        call_outcome=outcome,
        status=outcome
    )

    db.add_interaction(
        customer_id,
        "Call Outcome",
        f"Call outcome analysed as: {outcome}"
    )

    next_action = determine_next_action(outcome)

    if next_action == "SEND_WHATSAPP":
        events.create_event(
            customer_id,
            "SEND_WHATSAPP",
            {"message_type": "Interested follow-up"},
            delay_seconds=1,
            idempotency_key=f"whatsapp-{customer_id}"
        )

    elif next_action == "REMINDER":
        events.create_event(
            customer_id,
            "REMINDER",
            {"reason": "No answer"},
            delay_seconds=10,
            idempotency_key=f"reminder-{customer_id}"
        )

    elif next_action == "REACTIVATION":
        events.create_event(
            customer_id,
            "REACTIVATION",
            {"reason": "Not interested"},
            delay_seconds=30,
            idempotency_key=f"reactivation-{customer_id}"
        )


def handle_send_whatsapp(customer):
    customer_id = customer["id"]

    db.add_interaction(
        customer_id,
        "WhatsApp Follow-up",
        "Simulated WhatsApp message sent to customer."
    )

    events.create_event(
        customer_id,
        "REMINDER",
        {"reason": "Follow-up reminder"},
        delay_seconds=60,
        idempotency_key=f"followup-reminder-{customer_id}"
    )


def handle_whatsapp_reply(customer, reply):
    customer_id = customer["id"]

    db.add_interaction(
        customer_id,
        "WhatsApp Reply",
        f"Customer replied: {reply}"
    )

    db.update_customer(
        customer_id,
        status="Responded"
    )


def handle_reminder(customer):
    db.add_interaction(
        customer["id"],
        "Reminder",
        "Scheduled customer follow-up reminder triggered."
    )


def handle_reactivation(customer):
    db.add_interaction(
        customer["id"],
        "Reactivation",
        "Simulated reactivation workflow initiated."
    )


def process_pending(limit=100):
    due_events = events.get_due_events(limit)
    processed = 0

    for event in due_events:
        if process_one(event):
            processed += 1

    return {
        "found": len(due_events),
        "processed": processed
    }


def detect_inactive_customers(hours=24):
    customers = db.get_inactive_customers(hours)
    scheduled = 0

    for customer in customers:
        event_id = events.create_event(
            customer["id"],
            "REACTIVATION",
            {"reason": f"Inactive for {hours} hours"},
            idempotency_key=f"inactive-reactivation-{customer['id']}"
        )
        scheduled += 1

    return scheduled


def change_journey_status(customer_id, status, actor="Admin"):
    if status not in ("Active", "Paused", "Cancelled"):
        raise ValueError("Invalid journey status")

    db.update_customer(
        customer_id,
        journey_status=status
    )

    db.add_audit(
        actor,
        "JOURNEY_STATUS_CHANGED",
        f"Customer {customer_id}: {status}"
    )


def retry_failed_events():
    failed = events.get_failed_events()

    for event in failed:
        events.retry_event(event["event_id"])

    return len(failed)
