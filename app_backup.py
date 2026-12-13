
import streamlit as st
import pandas as pd
import plotly.express as px

import database as db
import engine
import events

from workflows import get_default_workflow
from load_test import run_load_test


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Customer Journey Platform",
    page_icon="🌸",
    layout="wide",
    initial_sidebar_state="expanded"
)

db.init_db()


# =========================================================
# CSS
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --pink: #C43D73;
    --light-pink: #FFF1F5;
    --sidebar-pink: #F5D3E0;
    --dark: #302430;
    --muted: #725F6C;
}

.stApp {
    background: #FFF1F5;
    color: #302430;
    font-family: 'Inter', sans-serif;
}

[data-testid="stSidebar"] {
    background: #F5D3E0;
}

[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #302430;
}

/* Current user card */
.current-user-box {
    background: #302430 !important;
    padding: 16px;
    border-radius: 12px;
    margin: 12px 0;
}

.current-user-box * {
    color: #FFFFFF !important;
}

.current-user-title {
    color: #F7B7D0 !important;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
}

.current-user-name {
    color: #FFFFFF !important;
    font-size: 17px;
    font-weight: 800;
    margin-top: 7px;
}

.current-user-role {
    color: #F7DCE8 !important;
    font-size: 12px;
    margin-top: 4px;
}

/* Main headings */
h1, h2, h3, h4, p, label, li {
    color: #302430;
}

/* Buttons */
.stButton > button,
.stDownloadButton > button {
    background: #C43D73 !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
}

.stButton > button *,
.stDownloadButton > button * {
    color: #FFFFFF !important;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #A92F62 !important;
}

/* Inputs */
.stTextInput input,
.stTextArea textarea,
.stNumberInput input,
.stDateInput input {
    background: #FFFFFF !important;
    color: #302430 !important;
    border: 1px solid #E7B8CC !important;
}

/* Selectbox */
.stSelectbox div[data-baseweb="select"] > div {
    background: #FFFFFF !important;
    color: #302430 !important;
}

.stSelectbox div[data-baseweb="select"] * {
    color: #302430 !important;
}

/* Dropdown */
div[data-baseweb="popover"],
div[data-baseweb="menu"],
ul[role="listbox"] {
    background: #FFFFFF !important;
}

div[data-baseweb="popover"] *,
div[data-baseweb="menu"] *,
ul[role="listbox"] * {
    color: #302430 !important;
}

/* Tabs */
.stTabs [data-baseweb="tab"] {
    background: #F8DCE7;
    color: #302430 !important;
    border-radius: 8px;
}

.stTabs [aria-selected="true"] {
    background: #C43D73 !important;
    color: #FFFFFF !important;
}

.stTabs [aria-selected="true"] * {
    color: #FFFFFF !important;
}

/* Metrics */
.metric-card {
    background: #FFFFFF;
    padding: 20px;
    border-radius: 14px;
    border: 1px solid #F0C9D9;
    min-height: 105px;
}

.metric-label {
    color: #725F6C !important;
    font-size: 13px;
    font-weight: 600;
}

.metric-value {
    color: #302430 !important;
    font-size: 25px;
    font-weight: 800;
    margin-top: 8px;
}

/* Cards */
.section-card {
    background: #FFFFFF;
    border: 1px solid #F0C9D9;
    padding: 18px;
    border-radius: 14px;
    margin-bottom: 15px;
}

/* Dataframe */
[data-testid="stDataFrame"] {
    background: #FFFFFF;
}

/* Expander */
[data-testid="stExpander"] {
    background: #FFFFFF;
    border: 1px solid #F0C9D9;
    border-radius: 10px;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary * {
    color: #302430 !important;
}

/* File uploader */
[data-testid="stFileUploader"] {
    background: #FFFFFF;
    border-radius: 10px;
    padding: 10px;
}

[data-testid="stFileUploader"] * {
    color: #302430 !important;
}

/* Header */
.page-header {
    background: linear-gradient(120deg, #F7D4E2, #FFFFFF);
    padding: 24px;
    border-radius: 16px;
    border: 1px solid #F0C9D9;
    margin-bottom: 22px;
}

.page-header h1 {
    color: #302430 !important;
}

.page-header p {
    color: #725F6C !important;
}

.stCaption {
    color: #725F6C !important;
}

hr {
    border-color: #EBC5D5;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def page_header(title, subtitle):
    st.markdown(f"""
    <div class="page-header">
        <h1>{title}</h1>
        <p>{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


def show_metric(label, value):
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
    </div>
    """, unsafe_allow_html=True)


def to_dataframe(rows):
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame([dict(row) for row in rows])


def safe_dict(row):
    if row is None:
        return {}
    return dict(row)


def customer_options():
    customers = db.get_customers()
    options = {}

    for customer in customers:
        customer = dict(customer)
        label = f"{customer.get('name', 'Customer')} - ID {customer.get('id')}"
        options[label] = customer.get("id")

    return options


def show_customer_table(customers):
    df = to_dataframe(customers)

    if df.empty:
        st.info("No customers available.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)


# =========================================================
# ROLE PERMISSIONS
# =========================================================

ROLE_PAGES = {
    "Admin": [
        "Overview",
        "Lead Management",
        "Workflow Engine",
        "Customer Timeline",
        "Event Monitor",
        "Audit Logs",
        "Load Testing"
    ],
    "Manager": [
        "Overview",
        "Lead Management",
        "Workflow Engine",
        "Customer Timeline",
        "Event Monitor"
    ],
    "User": [
        "Overview",
        "Customer Timeline"
    ]
}

ROLE_DETAILS = {
    "Admin": "Full system access",
    "Manager": "Customer and workflow management",
    "User": "View customer information"
}


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.markdown("""
    <div style="text-align:center; padding:15px 5px;">
        <div style="font-size:35px;">🌸</div>
        <h2 style="color:#302430;">JourneyFlow</h2>
        <p style="color:#725F6C;">Customer Journey Platform</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Current User")

    user_role = st.selectbox(
        "Select User Role",
        ["Admin", "Manager", "User"],
        key="current_user_role"
    )

    st.markdown(f"""
    <div class="current-user-box">
        <div class="current-user-title">CURRENT USER</div>
        <div class="current-user-name">{user_role}</div>
        <div class="current-user-role">{ROLE_DETAILS[user_role]}</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    allowed_pages = ROLE_PAGES[user_role]

    selected_page = st.radio(
        "NAVIGATION",
        allowed_pages
    )

    st.markdown("---")
    st.caption("Customer Journey Orchestration")


# =========================================================
# OVERVIEW
# =========================================================

if selected_page == "Overview":

    page_header(
        "Customer Journey Overview",
        "Monitor customers, journeys and workflow activities."
    )

    customers = db.get_customers()
    stats = safe_dict(db.get_stats())

    total_customers = len(customers)
    active = stats.get("active_journeys", 0)
    completed = stats.get("completed_journeys", 0)
    failed = stats.get("failed_events", 0)

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        show_metric("TOTAL CUSTOMERS", total_customers)

    with c2:
        show_metric("ACTIVE JOURNEYS", active)

    with c3:
        show_metric("COMPLETED JOURNEYS", completed)

    with c4:
        show_metric("FAILED EVENTS", failed)

    st.write("")

    left, right = st.columns([1.2, 1])

    with left:

        st.subheader("Customer Overview")

        customer_df = to_dataframe(customers)

        if not customer_df.empty and "status" in customer_df.columns:

            chart_data = (
                customer_df["status"]
                .fillna("Unknown")
                .value_counts()
                .reset_index()
            )

            chart_data.columns = ["Status", "Count"]

            fig = px.pie(
                chart_data,
                names="Status",
                values="Count",
                hole=0.55
            )

            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="#302430"
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No customer data available.")

    with right:

        st.subheader("Quick Actions")

        if user_role in ["Admin", "Manager"]:

            if st.button("Process Due Events", use_container_width=True):
                try:
                    result = engine.process_pending()
                    st.success(f"Processing result: {result}")
                except Exception as e:
                    st.error(str(e))

        if st.button("Refresh Dashboard", use_container_width=True):
            st.rerun()

        st.markdown("""
        <div class="section-card">
            <h4 style="color:#302430;">Platform Features</h4>
            <p style="color:#725F6C;">✓ Event-driven workflow processing</p>
            <p style="color:#725F6C;">✓ Automated sales assignment</p>
            <p style="color:#725F6C;">✓ Voice and WhatsApp simulation</p>
            <p style="color:#725F6C;">✓ Customer interaction timeline</p>
            <p style="color:#725F6C;">✓ Event monitoring</p>
        </div>
        """, unsafe_allow_html=True)

    st.subheader("Recent Customers")
    show_customer_table(customers[-10:] if customers else [])


# =========================================================
# LEAD MANAGEMENT
# =========================================================

elif selected_page == "Lead Management":

    page_header(
        "Lead Management",
        "Create and import customer leads."
    )

    tab1, tab2 = st.tabs(["Add New Lead", "Import CSV"])

    with tab1:

        st.subheader("Create Customer")

        with st.form("add_customer_form"):

            name = st.text_input("Customer Name")
            email = st.text_input("Email Address")
            phone = st.text_input("Phone Number")

            source = st.selectbox(
                "Lead Source",
                ["Website", "Facebook", "Instagram", "Google", "Referral", "Other"]
            )

            submitted = st.form_submit_button(
                "Create Lead",
                use_container_width=True
            )

            if submitted:

                if not name.strip() or not email.strip():
                    st.error("Customer name and email are required.")

                else:
                    try:
                        customer_id = db.add_customer(
                            name.strip(),
                            email.strip(),
                            phone.strip(),
                            source
                        )

                        engine.publish_lead(customer_id)

                        st.success(
                            f"Lead created successfully. ID: {customer_id}"
                        )

                    except Exception as e:
                        st.error(f"Error: {e}")

    with tab2:

        st.subheader("Import Customers")

        uploaded_file = st.file_uploader(
            "Upload CSV file",
            type=["csv"]
        )

        if uploaded_file:

            try:
                csv_df = pd.read_csv(uploaded_file)

                st.dataframe(
                    csv_df.head(),
                    use_container_width=True
                )

                if st.button("Import CSV Customers"):

                    imported = 0

                    for _, row in csv_df.iterrows():

                        customer_name = str(row.get("name", "")).strip()
                        customer_email = str(row.get("email", "")).strip()

                        if not customer_name or not customer_email:
                            continue

                        try:
                            customer_id = db.add_customer(
                                customer_name,
                                customer_email,
                                str(row.get("phone", "")),
                                str(row.get("source", "CSV Import"))
                            )

                            engine.publish_lead(customer_id)
                            imported += 1

                        except Exception:
                            continue

                    st.success(f"{imported} customers imported.")

            except Exception as e:
                st.error(f"CSV error: {e}")

    st.divider()

    st.subheader("All Customers")
    show_customer_table(db.get_customers())


# =========================================================
# WORKFLOW ENGINE
# =========================================================

elif selected_page == "Workflow Engine":

    page_header(
        "Workflow Orchestration Engine",
        "Manage customer journeys and communication events."
    )

    options = customer_options()

    if not options:
        st.warning("No customers available. Add a lead first.")

    else:

        selected_label = st.selectbox(
            "Select Customer",
            list(options.keys())
        )

        customer_id = options[selected_label]
        customer = safe_dict(db.get_customer(customer_id))

        st.subheader("Customer Details")

        c1, c2, c3 = st.columns(3)

        with c1:
            show_metric("CUSTOMER", customer.get("name", "Unknown"))

        with c2:
            show_metric("STATUS", customer.get("status", "Unknown"))

        with c3:
            show_metric("ASSIGNEE", customer.get("assigned_to", "Not Assigned"))

        st.divider()

        if user_role in ["Admin", "Manager"]:

            st.subheader("Journey Controls")

            col1, col2, col3 = st.columns(3)

            with col1:
                if st.button("Pause Journey", use_container_width=True):
                    try:
                        engine.change_journey_status(
                            customer_id, "Paused", user_role
                        )
                        st.success("Journey paused.")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))

            with col2:
                if st.button("Resume Journey", use_container_width=True):
                    try:
                        engine.change_journey_status(
                            customer_id, "Active", user_role
                        )
                        st.success("Journey resumed.")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))

            with col3:
                if user_role == "Admin":

                    if st.button("Cancel Journey", use_container_width=True):
                        try:
                            engine.change_journey_status(
                                customer_id, "Cancelled", user_role
                            )
                            st.warning("Journey cancelled.")
                            st.rerun()
                        except Exception as e:
                            st.error(str(e))

            st.divider()

            st.subheader("Simulate Voice Call Outcome")

            voice_outcome = st.selectbox(
                "Voice Call Result",
                ["Interested", "Not Interested", "No Answer"]
            )

            if st.button("Submit Voice Outcome"):
                try:
                    engine.publish_voice_outcome(
                        customer_id,
                        voice_outcome
                    )
                    st.success("Voice outcome event created.")
                except Exception as e:
                    st.error(str(e))

            st.divider()

            st.subheader("Simulate WhatsApp Reply")

            whatsapp_message = st.text_area(
                "Customer WhatsApp Message",
                placeholder="Enter customer reply..."
            )

            if st.button("Submit WhatsApp Reply"):

                if whatsapp_message.strip():

                    try:
                        engine.publish_whatsapp_reply(
                            customer_id,
                            whatsapp_message.strip()
                        )
                        st.success("WhatsApp reply event created.")
                    except Exception as e:
                        st.error(str(e))

                else:
                    st.warning("Enter a message.")

            st.divider()

            if st.button("Process Pending Events", use_container_width=True):

                try:
                    result = engine.process_pending()
                    st.success(f"Processing result: {result}")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

        st.subheader("Default Workflow Configuration")
        st.json(get_default_workflow())


# =========================================================
# CUSTOMER TIMELINE
# =========================================================

elif selected_page == "Customer Timeline":

    page_header(
        "Customer Interaction Timeline",
        "View customer interaction history."
    )

    options = customer_options()

    if not options:
        st.info("No customers found.")

    else:

        selected_label = st.selectbox(
            "Select Customer",
            list(options.keys())
        )

        customer_id = options[selected_label]
        customer = safe_dict(db.get_customer(customer_id))

        st.subheader("Customer Information")

        c1, c2, c3 = st.columns(3)

        with c1:
            show_metric("NAME", customer.get("name", "Unknown"))

        with c2:
            show_metric("EMAIL", customer.get("email", "Unknown"))

        with c3:
            show_metric("STATUS", customer.get("status", "Unknown"))

        st.divider()

        st.subheader("Interaction History")

        timeline = db.get_timeline(customer_id)
        timeline_df = to_dataframe(timeline)

        if timeline_df.empty:
            st.info("No interactions recorded.")

        else:
            st.dataframe(
                timeline_df,
                use_container_width=True,
                hide_index=True
            )


# =========================================================
# EVENT MONITOR
# =========================================================

elif selected_page == "Event Monitor":

    page_header(
        "Event Monitoring",
        "Monitor pending, completed and failed events."
    )

    tab1, tab2 = st.tabs(["All Events", "Failed Events"])

    with tab1:

        st.subheader("Event Queue")

        try:
            all_events = db.get_events()
            events_df = to_dataframe(all_events)

            if events_df.empty:
                st.info("No events available.")

            else:
                st.dataframe(
                    events_df,
                    use_container_width=True,
                    hide_index=True
                )

            if st.button("Process Due Events"):
                result = engine.process_pending()
                st.success(f"Result: {result}")
                st.rerun()

        except Exception as e:
            st.error(str(e))

    with tab2:

        st.subheader("Failed Events")

        try:
            failed_events = events.get_failed_events()
            failed_df = to_dataframe(failed_events)

            if failed_df.empty:
                st.success("No failed events.")

            else:
                st.dataframe(
                    failed_df,
                    use_container_width=True,
                    hide_index=True
                )

                if st.button("Retry Failed Events"):
                    result = engine.retry_failed_events()
                    st.success(f"Retry result: {result}")
                    st.rerun()

        except Exception as e:
            st.error(str(e))


# =========================================================
# AUDIT LOGS
# =========================================================

elif selected_page == "Audit Logs":

    page_header(
        "Audit Logs",
        "Track administrative actions and system activities."
    )

    try:
        audit_logs = db.get_audit_logs()
        audit_df = to_dataframe(audit_logs)

        if audit_df.empty:
            st.info("No audit records available.")

        else:
            st.dataframe(
                audit_df,
                use_container_width=True,
                hide_index=True
            )

            csv_data = audit_df.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download Audit Logs",
                data=csv_data,
                file_name="customer_journey_audit_logs.csv",
                mime="text/csv"
            )

    except Exception as e:
        st.error(str(e))


# =========================================================
# LOAD TESTING
# =========================================================

elif selected_page == "Load Testing":

    page_header(
        "Load Testing",
        "Simulate customer lead processing."
    )

    lead_count = st.slider(
        "Number of simulated leads",
        min_value=10,
        max_value=1000,
        value=100,
        step=10
    )

    st.markdown(f"""
    <div class="section-card">
        <h4 style="color:#302430;">Test Configuration</h4>
        <p style="color:#725F6C;">Simulated leads: {lead_count}</p>
        <p style="color:#725F6C;">Storage: SQLite</p>
        <p style="color:#725F6C;">Event processing: Local event engine</p>
    </div>
    """, unsafe_allow_html=True)

    if st.button("Run Load Test", use_container_width=True):

        with st.spinner("Running load test..."):

            try:
                result = run_load_test(lead_count)

                st.success("Load test completed.")

                if isinstance(result, dict):

                    result_df = pd.DataFrame(
                        list(result.items()),
                        columns=["Metric", "Result"]
                    )

                    st.dataframe(
                        result_df,
                        use_container_width=True,
                        hide_index=True
                    )

                    csv_data = result_df.to_csv(index=False).encode("utf-8")

                    st.download_button(
                        "Download Load Test Report",
                        data=csv_data,
                        file_name="load_test_report.csv",
                        mime="text/csv"
                    )

                else:
                    st.write(result)

            except Exception as e:
                st.error(f"Load test failed: {e}")


# =========================================================
# FOOTER
# =========================================================

st.markdown("---")

st.markdown("""
<div style="text-align:center; padding:10px;">
    <p style="color:#725F6C; font-size:12px;">
        Intelligent Customer Journey Orchestration Platform
        | Python | Streamlit | SQLite
    </p>
</div>
""", unsafe_allow_html=True)
