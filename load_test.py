
import time
import database as db
import engine
from workflows import validate_lead


def run_load_test(lead_count=1000):
    lead_count = max(1, min(int(lead_count), 1000))

    created = 0
    failed = 0
    start = time.time()

    for i in range(lead_count):
        name = f"Test Lead {i + 1}"
        email = f"testlead_{int(time.time())}_{i}@example.com"
        phone = f"98765{str(i).zfill(5)}"

        errors = validate_lead(name, email, phone)

        if errors:
            failed += 1
            continue

        try:
            customer_id = db.add_customer(
                name, email, phone
            )
            engine.publish_lead(customer_id)
            created += 1
        except Exception:
            failed += 1

    # Process immediately due events in repeated batches.
    processed = 0
    for _ in range(5):
        result = engine.process_pending(1000)
        processed += result["processed"]

        if result["found"] == 0:
            break

    duration = time.time() - start

    return {
        "requested": lead_count,
        "created": created,
        "creation_failed": failed,
        "events_processed": processed,
        "duration_seconds": round(duration, 2),
        "leads_per_second": round(
            created / duration, 2
        ) if duration > 0 else 0
    }
