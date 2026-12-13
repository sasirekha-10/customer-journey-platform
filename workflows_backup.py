
SALES_TEAM = [
    "Sales Executive 1",
    "Sales Executive 2",
    "Sales Executive 3"
]


def assign_sales(customer_id):
    return SALES_TEAM[(customer_id - 1) % len(SALES_TEAM)]


def determine_workflow(outcome):
    """
    Rule-based workflow branching.
    """

    outcome = outcome.lower().strip()

    if outcome in ["interested", "positive"]:
        return {
            "branch": "Interested",
            "next_action": "SEND_WHATSAPP",
            "assign_sales": True
        }

    elif outcome in ["not interested", "negative"]:
        return {
            "branch": "Not Interested",
            "next_action": "REACTIVATION",
            "assign_sales": False
        }

    elif outcome in ["no answer", "unreachable"]:
        return {
            "branch": "No Answer",
            "next_action": "SCHEDULE_REMINDER",
            "assign_sales": False
        }

    return {
        "branch": "Unknown",
        "next_action": "MANUAL_REVIEW",
        "assign_sales": False
    }


def get_default_workflow():
    return {
        "name": "Website Lead Journey",
        "steps": [
            "Lead Capture",
            "Lead Validation",
            "Sales Assignment",
            "Voice Call",
            "Outcome Analysis",
            "WhatsApp Follow-up",
            "Reminder",
            "Sales Conversion"
        ]
    }
