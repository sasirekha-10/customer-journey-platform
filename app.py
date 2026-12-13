
import streamlit as st
import pandas as pd
import plotly.express as px

import database as db
import engine
import events
from workflows import validate_lead, SALES_TEAM
from load_test import run_load_test


# --------------------------------------------------
# APPLICATION SETUP
# --------------------------------------------------

st.set_page_config(
    page_title="JourneyFlow | Customer Journey Platform",
    page_icon="🌸",
    layout="wide"
)

db.init_db()

USERS = {
    "admin": {"password": "admin123", "role": "Admin"},
    "manager": {"password": "manager123", "role": "Manager"},
    "user": {"password": "user123", "role": "User"}
}

ROLE_PAGES = {
    "Admin": [
        "Overview", "Lead Management", "Workflow Engine",
        "Customer Timeline", "Event Monitor",
        "Audit Logs", "Load Testing"
    ],
    "Manager": [
        "Overview", "Lead Management", "Workflow Engine",
        "Customer Timeline", "Event Monitor"
    ],
    "User": [
        "Overview", "Customer Timeline"
    ]
}


# --------------------------------------------------
# STYLING
# --------------------------------------------------

st.markdown("""
<style>
.stApp {
    background: #FFF1F5;
    color: #302430;
}
[data-testid="stSidebar"] {
    background: #F5D3E0;
}
h1, h2, h3, h4, p, label, span {
    color: #302430;
}
.stButton > button {
    background: #C43D73;
    color: white !important;
    border: none;
    border-radius: 9px;
    padding: 8px 18px;
}
.stButton > button:hover {
    background: #9F2859;
    color: white !important;
}
.current-user {
    background: #302430;
    color: white !important;
    padding: 15px;
    border-radius: 12px;
}
.current-user * {
    color: white !important;
}
.metric-card {
    background: white;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #F1C5D6;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "user_role" not in st.session_state:
    st.session_state.user_role = ""


def login_page():
    st.markdown("<br><br>", unsafe_allow_html=True)

    left, center, right = st.columns([1, 1.2, 1])

    with center:
        st.markdown(
            "<h1 style='text-align:center;color:#C43D73'>"
            "🌸 JourneyFlow</h1>",
            unsafe_allow_html=True
        )
        st.markdown(
            "<h3 style='text-align:center'>Welcome Back</h3>",
            unsafe_allow_html=True
        )
        st.write(
            "Sign in to manage your customer journey workflows."
        )

        username = st.text_input("Username")
        password = st.text_input(
            "Password", type="password"
        )

        if st.button("Login", use_container_width=True):
            user = USERS.get(username.strip().lower())

            if user and password == user["password"]:
                st.session_state.logged_in = True
                st.session_state.username = username.strip().lower()
                st.session_state.user_role = user["role"]
                st.rerun()
            else:
                st.error("Invalid username or password.")

        with st.expander("Demo login credentials"):
            st.write("Admin: admin / admin123")
            st.write("Manager: manager / manager123")
            st.write("User: user / user123")


if not st.session_state.logged_in:
    login_page()
    st.stop()


username = st.session_state.username
user_role = st.session_state.user_role


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def heading(title, description=""):
    st.title(title)
    if description:
        st.caption(description)


def show_customers(data):
    if data:
        st.dataframe(
            pd.DataFrame(data),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No customer records available.")


def customer_selector():
    customers = db.get_customers()

    if not customers:
        st.warning("Create a lead first.")
        return None

    options = {
        f"{c['id']} - {c['name']} ({c['phone']})": c["id"]
        for c in customers
    }

    selected = st.selectbox(
        "Select Customer",
        list(options.keys())
    )

    return options[selected]


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:
    st.markdown("## 🌸 JourneyFlow")

    st.markdown(
        f"""
        <div class="current-user">
            <b>Current User</b><br><br>
            {username}<br>
            Role: {user_role}
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button("Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.user_role = ""
        st.rerun()

    st.divider()

    available_pages = ROLE_PAGES[user_role]

    page = st.radio(
        "Navigation",
        available_pages
    )


# --------------------------------------------------
# OVERVIEW
# --------------------------------------------------

if page == "Overview":
    heading(
        "Customer Journey Dashboard",
        "Monitor leads, workflow execution and customer engagement."
    )

    stats = db.get_stats()
    customers = db.get_customers()
    all_events = events.get_events()

    pending = sum(
        1 for e in all_events if e["status"] == "Pending"
    )
    completed = sum(
        1 for e in all_events if e["status"] == "Completed"
    )
    failed = sum(
        1 for e in all_events if e["status"] == "Failed"
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Leads", stats["total"])
    c2.metric("Interested Leads", stats["interested"])
    c3.metric("Pending Events", pending)
    c4.metric("Failed Events", failed)

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Lead Status")
        if customers:
            status_data = (
                pd.DataFrame(customers)["status"]
                .fillna("Unknown")
                .value_counts()
                .reset_index()
            )
            status_data.columns = ["Status", "Count"]

            fig = px.pie(
                status_data,
                names="Status",
                values="Count",
                hole=0.45
            )
            st.plotly_chart(
                fig, use_container_width=True
            )
        else:
            st.info("No leads to display.")

    with right:
        st.subheader("Event Status")
        event_data = pd.DataFrame({
            "Status": ["Pending", "Completed", "Failed"],
            "Count": [pending, completed, failed]
        })

        fig = px.bar(
            event_data,
            x="Status",
            y="Count",
            color="Status"
        )
        st.plotly_chart(
            fig, use_container_width=True
        )

    st.subheader("Recent Leads")
    show_customers(customers[:10])

    if st.button("Process Due Events"):
        result = engine.process_pending(1000)
        st.success(
            f"Processed {result['processed']} events. "
            f"Due events found: {result['found']}."
        )
        st.rerun()


# --------------------------------------------------
# LEAD MANAGEMENT
# --------------------------------------------------

elif page == "Lead Management":
    heading(
        "Lead Management",
        "Capture, validate and assign new website leads."
    )

    with st.form("new_lead_form"):
        name = st.text_input("Customer Name")
        email = st.text_input("Email Address")
        phone = st.text_input("Phone Number")

        submitted = st.form_submit_button(
            "Create Lead",
            use_container_width=True
        )

        if submitted:
            errors = validate_lead(name, email, phone)

            if errors:
                for error in errors:
                    st.error(error)
            else:
                customer_id = db.add_customer(
                    name.strip(),
                    email.strip(),
                    phone.strip()
                )

                engine.publish_lead(customer_id)

                db.add_audit(
                    username,
                    "LEAD_CREATED",
                    f"Created customer {customer_id}"
                )

                st.success(
                    f"Lead created successfully. ID: {customer_id}"
                )

    st.divider()

    st.subheader("CSV Lead Import")
    st.caption(
        "CSV columns required: name, email, phone"
    )

    uploaded = st.file_uploader(
        "Upload CSV file",
        type=["csv"]
    )

    if uploaded:
        try:
            csv_data = pd.read_csv(uploaded)

            required = {"name", "email", "phone"}

            if not required.issubset(
                set(csv_data.columns.str.lower())
            ):
                st.error(
                    "CSV must contain name, email and phone columns."
                )
            else:
                csv_data.columns = [
                    col.lower() for col in csv_data.columns
                ]

                st.dataframe(
                    csv_data.head(),
                    use_container_width=True
                )

                if st.button("Import CSV Leads"):
                    success = 0
                    errors = 0

                    for _, row in csv_data.iterrows():
                        lead_errors = validate_lead(
                            str(row["name"]),
                            str(row["email"]),
                            str(row["phone"])
                        )

                        if lead_errors:
                            errors += 1
                            continue

                        customer_id = db.add_customer(
                            str(row["name"]),
                            str(row["email"]),
                            str(row["phone"])
                        )

                        engine.publish_lead(customer_id)
                        success += 1

                    db.add_audit(
                        username,
                        "CSV_IMPORT",
                        f"Imported {success}; rejected {errors}"
                    )

                    st.success(
                        f"Imported: {success} | Rejected: {errors}"
                    )

        except Exception as exc:
            st.error(f"CSV error: {exc}")

    st.divider()
    st.subheader("All Leads")
    show_customers(db.get_customers())


# --------------------------------------------------
# WORKFLOW ENGINE
# --------------------------------------------------

elif page == "Workflow Engine":
    heading(
        "Workflow Orchestration Engine",
        "Manage customer journeys and trigger workflow events."
    )

    customer_id = customer_selector()

    if customer_id:
        customer = db.get_customer(customer_id)

        st.write(
            f"**Customer:** {customer['name']}"
        )
        st.write(
            f"**Assigned Representative:** "
            f"{customer['assigned_to'] or 'Not assigned'}"
        )
        st.write(
            f"**Journey Status:** {customer['journey_status']}"
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            if st.button("Pause Journey"):
                engine.change_journey_status(
                    customer_id, "Paused", username
                )
                st.success("Journey paused.")
                st.rerun()

        with col2:
            if st.button("Resume Journey"):
                engine.change_journey_status(
                    customer_id, "Active", username
                )
                st.success("Journey resumed.")
                st.rerun()

        with col3:
            if user_role == "Admin":
                if st.button("Cancel Journey"):
                    engine.change_journey_status(
                        customer_id, "Cancelled", username
                    )
                    st.warning("Journey cancelled.")
                    st.rerun()

        st.divider()

        st.subheader("Manual Call Outcome")

        outcome = st.selectbox(
            "Select call outcome",
            ["Interested", "No Answer", "Not Interested"]
        )

        if st.button("Submit Call Outcome"):
            engine.publish_voice_outcome(
                customer_id, outcome
            )
            st.success("Call outcome event created.")

        st.subheader("WhatsApp Reply Simulation")

        reply = st.selectbox(
            "Customer reply",
            ["Interested", "Please call me", "Not now", "Stop"]
        )

        if st.button("Submit WhatsApp Reply"):
            engine.publish_whatsapp_reply(
                customer_id, reply
            )
            st.success("WhatsApp reply event created.")

    st.divider()

    if st.button("Process Pending Events"):
        result = engine.process_pending(1000)
        st.success(
            f"Found: {result['found']} | "
            f"Processed: {result['processed']}"
        )
        st.rerun()

    st.subheader("Inactive Customer Detection")

    inactive_hours = st.number_input(
        "Inactive period (hours)",
        min_value=1,
        max_value=8760,
        value=24
    )

    if st.button("Find Inactive Customers"):
        count = engine.detect_inactive_customers(
            int(inactive_hours)
        )
        st.success(
            f"{count} reactivation event(s) scheduled."
        )


# --------------------------------------------------
# CUSTOMER TIMELINE
# --------------------------------------------------

elif page == "Customer Timeline":
    heading(
        "Customer Journey Timeline",
        "View every recorded interaction for a customer."
    )

    customer_id = customer_selector()

    if customer_id:
        customer = db.get_customer(customer_id)

        st.subheader(customer["name"])

        a, b, c = st.columns(3)
        a.metric(
            "Lead Status",
            customer["status"] or "New"
        )
        b.metric(
            "Voice Status",
            customer["voice_status"] or "Not Started"
        )
        c.metric(
            "Assigned To",
            customer["assigned_to"] or "Unassigned"
        )

        st.divider()

        timeline = db.get_timeline(customer_id)

        if timeline:
            for item in timeline:
                with st.container(border=True):
                    st.markdown(
                        f"**{item['interaction_type']}**"
                    )
                    st.write(item["details"])
                    st.caption(item["created_at"])
        else:
            st.info("No interactions recorded yet.")


# --------------------------------------------------
# EVENT MONITOR
# --------------------------------------------------

elif page == "Event Monitor":
    heading(
        "Event Monitor",
        "Monitor pending, completed and failed workflow events."
    )

    all_events = events.get_events()
    show_customers(all_events)

    st.divider()

    if st.button("Process Due Events"):
        result = engine.process_pending(1000)
        st.success(
            f"Processed {result['processed']} "
            f"of {result['found']} due events."
        )
        st.rerun()

    st.subheader("Failed Events")

    failed_events = events.get_failed_events()
    show_customers(failed_events)

    if st.button("Retry All Failed Events"):
        count = engine.retry_failed_events()
        st.success(f"{count} event(s) queued for retry.")
        st.rerun()


# --------------------------------------------------
# AUDIT LOGS
# --------------------------------------------------

elif page == "Audit Logs":
    heading(
        "Audit Logs",
        "Review system and user activity."
    )

    logs = db.get_audit_logs()
    show_customers(logs)

    if logs:
        csv = pd.DataFrame(logs).to_csv(index=False)
        st.download_button(
            "Download Audit Logs CSV",
            data=csv,
            file_name="audit_logs.csv",
            mime="text/csv"
        )


# --------------------------------------------------
# LOAD TESTING
# --------------------------------------------------

elif page == "Load Testing":
    heading(
        "Load Testing",
        "Run a local simulation with up to 1,000 leads."
    )

    lead_count = st.slider(
        "Number of simulated leads",
        min_value=1,
        max_value=1000,
        value=100,
        step=50
    )

    st.warning(
        "This creates real records in your local demo database. "
        "Use a test database if you do not want test leads mixed "
        "with your existing data."
    )

    if st.button("Run Load Test"):
        with st.spinner("Creating and processing simulated leads..."):
            result = run_load_test(lead_count)

        st.success("Load test completed.")

        c1, c2, c3 = st.columns(3)
        c1.metric("Created", result["created"])
        c2.metric(
            "Events Processed",
            result["events_processed"]
        )
        c3.metric(
            "Duration (seconds)",
            result["duration_seconds"]
        )

        st.json(result)

        report = pd.DataFrame([result]).to_csv(index=False)

        st.download_button(
            "Download Load Test Report",
            data=report,
            file_name="load_test_report.csv",
            mime="text/csv"
        )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()
st.caption(
    "JourneyFlow | Intelligent Customer Journey "
    "Orchestration Platform | Prototype"
)
