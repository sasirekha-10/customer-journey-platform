
# Intelligent Customer Journey Orchestration Platform

## Project Overview
An event-driven customer journey management platform built using Python, Streamlit and SQLite.

## Main Features
- Lead capture and validation
- Round-robin sales assignment
- Simulated AI voice calling
- Call outcome analysis
- Simulated WhatsApp follow-ups
- Scheduled reminders
- Interested lead routing
- Inactive customer reactivation
- Customer interaction timeline
- Persistent event queue
- Failed event retry
- Audit logging
- 1,000-lead local load test

## Technologies
- Python
- Streamlit
- SQLite
- Pandas
- Plotly

## Installation

```bash
pip install -r requirements.txt
```

## Run Application

```bash
streamlit run app.py
```

## Demo Login

Admin: admin / admin123

Manager: manager / manager123

User: user / user123

## Important Limitations
- Voice calls and WhatsApp messages are simulated.
- No external AI voice or WhatsApp provider is connected.
- Events are stored in SQLite.
- Scheduled events require the user to process due events in the dashboard.
- This is a prototype, not a production distributed system.
- Demo login credentials are hardcoded and are not secure production authentication.
- Local load testing does not represent distributed production capacity.
