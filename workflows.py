
import re

SALES_TEAM = [
    "Sales Representative 1",
    "Sales Representative 2",
    "Sales Representative 3"
]

ASSIGNMENT_RULE = "round_robin"


def validate_lead(name, email, phone):
    errors = []

    if not name or len(name.strip()) < 2:
        errors.append("Enter a valid customer name.")

    email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    if not email or not re.match(email_pattern, email):
        errors.append("Enter a valid email address.")

    digits = re.sub(r"\D", "", phone or "")
    if len(digits) < 10 or len(digits) > 15:
        errors.append("Phone number must contain 10 to 15 digits.")

    return errors


def assign_sales_rep(customer_id, rule=None):
    rule = rule or ASSIGNMENT_RULE

    if rule == "round_robin":
        return SALES_TEAM[(customer_id - 1) % len(SALES_TEAM)]

    if rule == "priority":
        return SALES_TEAM[0]

    return "Unassigned"


def simulate_voice_outcome(customer_id):
    outcomes = [
        "Interested",
        "No Answer",
        "Not Interested"
    ]
    return outcomes[(customer_id - 1) % len(outcomes)]


def determine_next_action(outcome):
    if outcome == "Interested":
        return "SEND_WHATSAPP"

    if outcome == "No Answer":
        return "REMINDER"

    if outcome == "Not Interested":
        return "REACTIVATION"

    return "MANUAL_REVIEW"
