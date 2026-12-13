
import json
import threading

import database as db
import events
from workflows import assign_sales, determine_workflow


LOCKS = {}
LOCKS_GUARD = threading.Lock()


def customer_lock(customer_id):
    with LOCKS_GUARD:
        if customer_id not in LOCKS:
            LOCKS[customer_id] = threading.RLock()
        return LOCKS[customer_id]


def publish_lead(customer_id):
    return events.create_event(
        customer_id,
        "LEAD_CREATED",
        {"source": "Website"}
    )


def publish_voice_outcome(customer_id, outcome):
    return events.create_event(
        customer_id,
        "VOICE_OUTCOME",
        {"outcome": outcome}
    )


def publish_whatsapp_reply(customer_id, message):
    return events.create_event(
        customer_id,
        "WHATSAPP_REPLY",
        {"message": message}
    )


def schedule_reactivation(customer_id):
    return events.create_event(
        customer_id,
        "REACTIVATION",
        {"reason": "Customer inactive"},
        delay_seconds=30
    )


def process_one(event):
    event_id = event["event_id"]
    customer_id = event["customer_id"]

    if not events.mark_processing(event_id):
        return "Already processing or handled"

    try:
        with customer_lock(customer_id):
            payload = json.loads(event["payload"] or "{}")
            event_type = event["event_type"]

            customer = db.get_customer(customer_id)

            if not customer:
                raise ValueError("Customer not found")

            journey_status = customer.get("journey_status")

            if journey_status in ["Paused", "Cancelled"]:
                events.update_event(event_id, "Pending")
                return "Journey is paused or cancelled"

            if event_type == "LEAD_CREATED":
                handle_new_lead(customer_id)

            elif event_type == "VOICE_OUTCOME":
                handle_voice_outcome(
                    customer_id,
                    payload.get("outcome", "No Answer")
                )

            elif event_type == "WHATSAPP_REPLY":
                handle_whatsapp_reply(
                    customer_id,
                    payload.get("message", "")
                )

            elif event_type == "SEND_WHATSAPP":
                handle_send_whatsapp(customer_id)

            elif event_type == "REMINDER":
                handle_reminder(customer_id)

            elif event_type == "REACTIVATION":
                handle_reactivation(customer_id)

            else:
                raise ValueError(
                    "Unknown event type: " + str(event_type)
                )

            events.update_event(event_id, "Completed")
            return "Completed"

    except Exception as exc:
        events.update_event(
            event_id,
            "Failed",
            str(exc)
        )
        return "Failed: " + str(exc)


def handle_new_lead(customer_id):
    customer = db.get_customer(customer_id)

    if not customer:
        return

    assigned = assign_sales(customer_id)

    db.update_customer(
        customer_id,
        assigned_to=assigned,
        status="Contacting"
    )

    db.update_journey(
        customer_id,
        current_step="Voice Call",
        voice_status="In Progress"
    )

    db.log_interaction(
        customer_id,
        "System",
        "Lead Captured",
        "Lead validated and assigned to " + assigned
    )

    db.log_interaction(
        customer_id,
        "Voice",
        "Call Initiated",
        "Simulated AI voice call started",
        "In Progress"
    )

    db.audit(
        "System",
        "Lead Processed",
        f"Customer {customer_id} assigned to {assigned}"
    )


def handle_voice_outcome(customer_id, outcome):
    customer = db.get_customer(customer_id)

    if not customer:
        return

    # WhatsApp reply may have already interrupted this call.
    if customer["voice_status"] != "In Progress":
        db.log_interaction(
            customer_id,
            "System",
            "Voice Outcome Ignored",
            "Call was already interrupted or completed",
            "Skipped"
        )
        return

    result = determine_workflow(outcome)

    db.update_journey(
        customer_id,
        voice_status="Completed",
        outcome=result["branch"],
        current_step=result["next_action"]
    )

    db.log_interaction(
        customer_id,
        "Voice",
        "Call Completed",
        "Outcome: " + result["branch"]
    )

    if result["assign_sales"]:
        assigned = assign_sales(customer_id)

        db.update_customer(
            customer_id,
            assigned_to=assigned,
            status="Interested"
        )

        events.create_event(
            customer_id,
            "SEND_WHATSAPP",
            {"message": "Thank you for your interest."},
            delay_seconds=5
        )

        db.log_interaction(
            customer_id,
            "System",
            "Sales Handoff",
            "Assigned to " + assigned
        )

    elif result["branch"] == "No Answer":
        events.create_event(
            customer_id,
            "REMINDER",
            {"reason": "No answer"},
            delay_seconds=10
        )

    elif result["branch"] == "Not Interested":
        db.update_customer(
            customer_id,
            status="Not Interested"
        )
        schedule_reactivation(customer_id)


def handle_whatsapp_reply(customer_id, message):
    customer = db.get_customer(customer_id)

    if not customer:
        return

    # Conflict resolution:
    # WhatsApp reply takes priority over an active voice call.
    if customer["voice_status"] == "In Progress":
        db.update_journey(
            customer_id,
            voice_status="Interrupted",
            current_step="WhatsApp Reply Received"
        )

        db.log_interaction(
            customer_id,
            "Voice",
            "Call Interrupted",
            "WhatsApp reply received during voice call",
            "Interrupted"
        )

    db.update_journey(
        customer_id,
        whatsapp_status="Reply Received",
        current_step="WhatsApp Reply"
    )

    db.update_customer(
        customer_id,
        status="Responded"
    )

    db.log_interaction(
        customer_id,
        "WhatsApp",
        "Customer Reply",
        message
    )

    db.audit(
        "System",
        "Communication Conflict Resolved",
        f"Voice interrupted for customer {customer_id}"
    )


def handle_send_whatsapp(customer_id):
    db.update_journey(
        customer_id,
        whatsapp_status="Message Sent",
        current_step="WhatsApp Follow-up"
    )

    db.log_interaction(
        customer_id,
        "WhatsApp",
        "Follow-up Message Sent",
        "Simulated WhatsApp follow-up message"
    )

    events.create_event(
        customer_id,
        "REMINDER",
        {"reason": "Follow-up reminder"},
        delay_seconds=60
    )


def handle_reminder(customer_id):
    customer = db.get_customer(customer_id)

    if not customer:
        return

    if customer["journey_status"] != "Active":
        return

    db.update_journey(
        customer_id,
        current_step="Reminder Sent"
    )

    db.log_interaction(
        customer_id,
        "System",
        "Reminder",
        "Simulated reminder triggered"
    )


def handle_reactivation(customer_id):
    customer = db.get_customer(customer_id)

    if not customer:
        return

    if customer["journey_status"] != "Active":
        return

    db.log_interaction(
        customer_id,
        "System",
        "Reactivation",
        "Inactive customer reactivation workflow triggered"
    )

    db.update_journey(
        customer_id,
        current_step="Reactivation"
    )


def process_pending(limit=100):
    due = events.get_due_events(limit)

    results = []

    for event in due:
        result = process_one(event)
        results.append(result)

    return results


def change_journey_status(customer_id, status, actor="Admin"):
    if status not in ["Active", "Paused", "Cancelled"]:
        raise ValueError("Invalid journey status")

    db.update_journey(
        customer_id,
        status=status
    )

    db.audit(
        actor,
        "Journey " + status,
        f"Customer ID: {customer_id}"
    )


def retry_failed_events():
    failed = events.get_failed_events()

    for event in failed:
        events.retry_event(event["event_id"])

    return len(failed)
