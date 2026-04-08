import streamlit as st
import requests
from datetime import datetime
import pandas as pd
import plotly.express as px

# ---------------- CONFIG ----------------
st.set_page_config(page_title="ALERTEX", page_icon="💳", layout="wide", initial_sidebar_state="expanded")

BACKEND_URL = "http://127.0.0.1:5000"

# ---------------- SESSION ----------------
if "page" not in st.session_state:
    st.session_state.page = "login"
if "token" not in st.session_state:
    st.session_state.token = None
if "username" not in st.session_state:
    st.session_state.username = None
if "email" not in st.session_state:
    st.session_state.email = None
if "activity_log" not in st.session_state:
    st.session_state.activity_log = []
if "backend_status" not in st.session_state:
    st.session_state.backend_status = "Unknown"
if "backend_metrics" not in st.session_state:
    st.session_state.backend_metrics = {}
if "backend_history" not in st.session_state:
    st.session_state.backend_history = []


def log_activity(kind, title, details):
    st.session_state.activity_log.insert(0, {
        "time": datetime.now().strftime("%H:%M:%S"),
        "kind": kind,
        "title": title,
        "details": details,
    })
    st.session_state.activity_log = st.session_state.activity_log[:8]

# ---------------- CSS ----------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;700&display=swap');

:root {
    --bg: #06111f;
    --panel: rgba(10, 18, 34, 0.82);
    --panel-2: rgba(18, 30, 54, 0.85);
    --line: rgba(148, 163, 184, 0.18);
    --text: #e2e8f0;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --accent-2: #22c55e;
    --warn: #f59e0b;
    --danger: #ef4444;
}

.stApp {
    background:
        radial-gradient(circle at top left, rgba(56, 189, 248, 0.20), transparent 28%),
        radial-gradient(circle at bottom right, rgba(34, 197, 94, 0.12), transparent 24%),
        linear-gradient(145deg, #020617 0%, #07111f 48%, #0b1726 100%);
    color: var(--text);
    font-family: 'Inter', sans-serif;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(6, 17, 31, 0.95), rgba(7, 13, 23, 0.98));
    border-right: 1px solid var(--line);
}

h1, h2, h3 {
    font-family: 'Space Grotesk', sans-serif;
    letter-spacing: -0.03em;
}

h1 {
    color: #f8fafc;
    margin-bottom: 0.25rem;
}

p, label, .stMarkdown, .stTextInput, .stNumberInput {
    color: var(--text);
}

.hero-card, .glass-card {
    background: linear-gradient(180deg, rgba(15, 23, 42, 0.85), rgba(7, 13, 23, 0.82));
    border: 1px solid var(--line);
    border-radius: 22px;
    box-shadow: 0 24px 70px rgba(2, 6, 23, 0.34);
    backdrop-filter: blur(14px);
}

.hero-card {
    padding: 1.5rem;
}

.feature-card {
    background: linear-gradient(180deg, rgba(15, 23, 42, 0.70), rgba(15, 23, 42, 0.50));
    border: 1px solid var(--line);
    border-radius: 18px;
    padding: 1rem 1.1rem;
    height: 100%;
}

.metric-label {
    color: var(--muted);
    font-size: 0.82rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
}

.metric-value {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 2rem;
    font-weight: 700;
    color: #f8fafc;
    line-height: 1;
}

.metric-subtle {
    color: var(--muted);
    font-size: 0.88rem;
}

.stButton>button {
    background: linear-gradient(135deg, #38bdf8 0%, #2563eb 55%, #0ea5e9 100%);
    color: white;
    border: 0;
    border-radius: 14px;
    height: 3.1em;
    width: 100%;
    font-weight: 700;
    box-shadow: 0 10px 30px rgba(37, 99, 235, 0.24);
}

.stButton>button:hover {
    transform: translateY(-1px);
    box-shadow: 0 14px 34px rgba(37, 99, 235, 0.30);
}

.stTextInput input, .stNumberInput input {
    background: rgba(15, 23, 42, 0.90) !important;
    color: #f8fafc !important;
    border: 1px solid var(--line) !important;
    border-radius: 12px !important;
}

.stRadio > div {
    gap: 0.75rem;
}

.status-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.35rem 0.7rem;
    border-radius: 999px;
    border: 1px solid var(--line);
    font-size: 0.82rem;
    color: #e2e8f0;
    background: rgba(15, 23, 42, 0.70);
}

.status-online { color: #86efac; }
.status-offline { color: #fca5a5; }

.section-heading {
    margin-top: 0.25rem;
    margin-bottom: 0.9rem;
}

.small-note {
    color: var(--muted);
    font-size: 0.92rem;
}
</style>
""", unsafe_allow_html=True)

# ---------------- API FUNCTION ----------------
def call_api(endpoint, data):
    try:
        headers = {}
        if st.session_state.token:
            headers["Authorization"] = st.session_state.token

        res = requests.post(
            f"{BACKEND_URL}/{endpoint}",
            json=data,
            headers=headers,
            timeout=5
        )
        return res.json()
    except:
        return {"error": "Backend not running"}


def get_api(endpoint, params=None):
    try:
        headers = {}
        if st.session_state.token:
            headers["Authorization"] = st.session_state.token

        res = requests.get(
            f"{BACKEND_URL}/{endpoint}",
            params=params,
            headers=headers,
            timeout=5,
        )
        return res.json()
    except:
        return {"error": "Backend not running"}


def backend_ping():
    try:
        res = requests.get(f"{BACKEND_URL}/", timeout=4)
        payload = res.json()
        st.session_state.backend_status = payload.get("status", "Unknown")
        st.session_state.backend_metrics = payload.get("metrics", {})
    except:
        st.session_state.backend_status = "Offline"


def severity_for_risk(risk):
    if risk < 30:
        return "Low", "status-online"
    if risk < 70:
        return "Medium", ""
    return "High", "status-offline"


def refresh_remote_data():
    if not st.session_state.token:
        return

    metrics = get_api("metrics")
    if "error" not in metrics:
        st.session_state.backend_metrics = metrics

    history_payload = get_api("history", {"limit": 50})
    if "error" not in history_payload:
        st.session_state.backend_history = history_payload.get("history", [])


backend_ping()
refresh_remote_data()

# ---------------- LOGIN ----------------
if st.session_state.page == "login":
    left, right = st.columns([1.15, 0.85], gap="large")

    with left:
        st.markdown("<div class='hero-card'>", unsafe_allow_html=True)
        st.markdown("## ALERTEX")
        st.markdown("### Smart banking intelligence with fraud insight, customer value tracking, and tailored product recommendations.")
        st.markdown("<p class='small-note'>A sharper interface, quick sample actions, and a live activity trail make it easier to demo and use.</p>", unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        c1.markdown("<div class='feature-card'><div class='metric-label'>Fraud checks</div><div class='metric-value'>1-tap</div><div class='metric-subtle'>Fast risk scans with explanations</div></div>", unsafe_allow_html=True)
        c2.markdown("<div class='feature-card'><div class='metric-label'>CLV model</div><div class='metric-value'>Live</div><div class='metric-subtle'>Estimate customer lifetime value</div></div>", unsafe_allow_html=True)
        c3.markdown("<div class='feature-card'><div class='metric-label'>Recommendations</div><div class='metric-value'>Smart</div><div class='metric-subtle'>Match products to user profile</div></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("<div class='hero-card'>", unsafe_allow_html=True)
        st.markdown("### Secure Login")
        st.markdown(f"<span class='status-pill'><span class='{'status-online' if st.session_state.backend_status == 'running' else 'status-offline'}'>●</span> Backend: {st.session_state.backend_status}</span>", unsafe_allow_html=True)

        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")

        if submitted:
            res = call_api("login", {
                "username": username,
                "password": password
            })

            if "token" in res:
                st.session_state.token = res["token"]
                st.session_state.username = res.get("username")
                st.session_state.email = res.get("email")
                st.session_state.page = "dashboard"
                log_activity("Auth", "Login successful", f"User {username} signed in")
                refresh_remote_data()
                st.rerun()
            else:
                st.error(res.get("message", "Login failed"))

        if st.button("Create Account"):
            st.session_state.page = "signup"
            st.rerun()

        st.markdown("<p class='small-note'>Use the registration page to create a demo account, then explore the dashboard modules.</p>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

# ---------------- SIGNUP ----------------
elif st.session_state.page == "signup":
    left, right = st.columns([0.92, 1.08], gap="large")

    with left:
        st.markdown("<div class='hero-card'>", unsafe_allow_html=True)
        st.markdown("### Create Account")
        st.markdown("Register a demo user, then use the dashboard to test fraud, value, and recommendation flows.")

        with st.form("signup_form"):
            email = st.text_input("Email")
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Register")

        if submitted:
            res = call_api("signup", {
                "email": email,
                "username": username,
                "password": password
            })

            if "message" in res:
                st.success(res["message"])
                log_activity("Auth", "Account created", f"User {username} registered")
                st.session_state.username = username
                st.session_state.email = email
            else:
                st.error("Registration failed")

        if st.button("Back to Login"):
            st.session_state.page = "login"
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("<div class='hero-card'>", unsafe_allow_html=True)
        st.markdown("### What You Get")
        feature_rows = [
            ("Fraud Detection", "Risk score, rationale, and email alert trigger for suspicious activity."),
            ("Customer Value", "Estimate lifetime value based on income and transaction patterns."),
            ("Recommendations", "Generate product suggestions from simple profile inputs."),
            ("Activity Log", "Track the latest actions during the current session."),
        ]
        for title, description in feature_rows:
            st.markdown(f"<div class='feature-card' style='margin-bottom:0.85rem;'><div class='metric-label'>{title}</div><div class='small-note'>{description}</div></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

# ---------------- DASHBOARD ----------------
elif st.session_state.page == "dashboard":

    st.sidebar.markdown("## ALERTEX")
    st.sidebar.markdown(f"<span class='status-pill'><span class='{'status-online' if st.session_state.backend_status == 'running' else 'status-offline'}'>●</span> Backend: {st.session_state.backend_status}</span>", unsafe_allow_html=True)
    st.sidebar.caption("Secure banking intelligence workspace")

    if st.sidebar.button("Logout"):
        st.session_state.token = None
        st.session_state.username = None
        st.session_state.email = None
        st.session_state.backend_history = []
        st.session_state.page = "login"
        st.rerun()

    menu = st.sidebar.radio("Select Module", ["Overview", "Fraud Detection", "CLV", "Recommendation", "Insights", "Activity Log"])

    st.title("💳 ALERTEX Smart Banking System")
    st.caption("A compact demo dashboard for fraud insight, customer value tracking, and product recommendations.")

    refresh_remote_data()

    top_left, top_mid, top_right = st.columns(3)
    top_left.markdown(f"<div class='feature-card'><div class='metric-label'>Session State</div><div class='metric-value'>{st.session_state.username or 'Active'}</div><div class='metric-subtle'>Current login remains in memory</div></div>", unsafe_allow_html=True)
    top_mid.markdown(f"<div class='feature-card'><div class='metric-label'>Remote Events</div><div class='metric-value'>{st.session_state.backend_metrics.get('total_events', 0)}</div><div class='metric-subtle'>Stored in SQLite for later review</div></div>", unsafe_allow_html=True)
    top_right.markdown(f"<div class='feature-card'><div class='metric-label'>Backend Status</div><div class='metric-value'>{st.session_state.backend_status}</div><div class='metric-subtle'>API connection check from the app</div></div>", unsafe_allow_html=True)

    metric_a, metric_b, metric_c, metric_d = st.columns(4)
    metric_a.metric("Users", st.session_state.backend_metrics.get("total_users", 0))
    metric_b.metric("Fraud Scans", st.session_state.backend_metrics.get("fraud_scans", 0))
    metric_c.metric("CLV Runs", st.session_state.backend_metrics.get("clv_requests", 0))
    metric_d.metric("Recommendations", st.session_state.backend_metrics.get("recommendation_requests", 0))

    if menu == "Overview":
        st.markdown("<div class='hero-card'>", unsafe_allow_html=True)
        st.markdown("### Command Center")
        st.markdown("Choose a module from the sidebar, then use the quick presets to explore the workflow faster.")
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            st.markdown("<div class='feature-card'><div class='metric-label'>Fraud Scan</div><div class='small-note'>Detect suspicious transactions with reasons and severity.</div></div>", unsafe_allow_html=True)
        with col_b:
            st.markdown("<div class='feature-card'><div class='metric-label'>CLV Estimate</div><div class='small-note'>Project customer value from simple financial inputs.</div></div>", unsafe_allow_html=True)
        with col_c:
            st.markdown("<div class='feature-card'><div class='metric-label'>Recommendation Engine</div><div class='small-note'>Suggest a banking product from profile details.</div></div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("### Snapshot Analytics")
        history_df = pd.DataFrame(st.session_state.backend_history)
        if not history_df.empty:
            history_df["created_at"] = pd.to_datetime(history_df["created_at"], errors="coerce")
            history_df["day"] = history_df["created_at"].dt.date
            history_df["label"] = history_df["action"].map({
                "fraud": "Fraud",
                "clv": "CLV",
                "recommend": "Recommendation",
            }).fillna(history_df["action"])

            chart_left, chart_right = st.columns(2)
            with chart_left:
                daily = history_df.groupby(["day", "label"]).size().reset_index(name="count")
                fig = px.bar(
                    daily,
                    x="day",
                    y="count",
                    color="label",
                    barmode="stack",
                    title="Activity by Day",
                    color_discrete_sequence=["#38bdf8", "#22c55e", "#f59e0b"],
                )
                fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", legend_title_text="Module")
                st.plotly_chart(fig, use_container_width=True)

            with chart_right:
                severity_frame = history_df[history_df["action"] == "fraud"].copy()
                if not severity_frame.empty:
                    severity_frame["band"] = severity_frame["risk_score"].apply(
                        lambda value: "High" if value and value >= 70 else "Medium" if value and value >= 30 else "Low"
                    )
                    pie = severity_frame.groupby("band").size().reset_index(name="count")
                    fig2 = px.pie(
                        pie,
                        names="band",
                        values="count",
                        hole=0.55,
                        title="Fraud Risk Split",
                        color_discrete_map={"Low": "#22c55e", "Medium": "#f59e0b", "High": "#ef4444"},
                    )
                    fig2.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", legend_title_text="Severity")
                    st.plotly_chart(fig2, use_container_width=True)
                else:
                    st.info("Run at least one fraud analysis to generate the risk split chart.")
        else:
            st.info("No remote activity yet. Log in and run a few modules to populate charts.")

    elif menu == "Fraud Detection":
        st.markdown("### Fraud Detection")
        st.markdown("Use the sample buttons for faster demos, or enter custom values for a manual scan.")

        sample_col_1, sample_col_2, sample_col_3 = st.columns(3)
        if sample_col_1.button("Low-risk sample"):
            st.session_state.fraud_amount = 1200.0
            st.session_state.fraud_old_balance = 5000.0
            st.session_state.fraud_new_balance = 4200.0
        if sample_col_2.button("Medium-risk sample"):
            st.session_state.fraud_amount = 8500.0
            st.session_state.fraud_old_balance = 12000.0
            st.session_state.fraud_new_balance = 2500.0
        if sample_col_3.button("High-risk sample"):
            st.session_state.fraud_amount = 18000.0
            st.session_state.fraud_old_balance = 22000.0
            st.session_state.fraud_new_balance = 1000.0

        fraud_left, fraud_right = st.columns([1, 1.05], gap="large")
        with fraud_left:
            amount = st.number_input("Amount", min_value=0.0, value=st.session_state.get("fraud_amount", 0.0), key="fraud_amount_input")
            oldbalanceOrg = st.number_input("Old Balance", min_value=0.0, value=st.session_state.get("fraud_old_balance", 0.0), key="fraud_old_balance_input")
            newbalanceOrig = st.number_input("New Balance", min_value=0.0, value=st.session_state.get("fraud_new_balance", 0.0), key="fraud_new_balance_input")
            analyze = st.button("Analyze Transaction")

        if analyze:
            res = call_api("predict", {
                "amount": amount,
                "oldbalanceOrg": oldbalanceOrg,
                "newbalanceOrig": newbalanceOrig
            })

            if "error" in res:
                st.error(res["error"])
            elif "message" in res:
                st.error(res["message"])
            else:
                risk = float(res.get("risk_score", 0))
                reasons = res.get("reasons", [])
                severity, severity_class = severity_for_risk(risk)
                alert_sent = res.get("alert_sent", False)

                log_activity("Fraud", f"{severity} risk scan", f"Amount {amount:.2f} | Risk {risk:.2f}%")
                refresh_remote_data()

                with fraud_right:
                    st.markdown("<div class='feature-card'>", unsafe_allow_html=True)
                    st.markdown("#### Risk Summary")
                    st.progress(min(max(risk / 100, 0), 1))
                    st.markdown(f"<span class='status-pill {severity_class}'>{severity} Risk • {risk:.2f}%</span>", unsafe_allow_html=True)
                    st.markdown(f"<p class='small-note'>Transaction amount: {amount:.2f}</p>", unsafe_allow_html=True)
                    st.markdown(f"<p class='small-note'>Balance drop: {oldbalanceOrg - newbalanceOrig:.2f}</p>", unsafe_allow_html=True)
                    st.markdown(f"<p class='small-note'>Alert sent: {'Yes' if alert_sent else 'No'}</p>", unsafe_allow_html=True)
                    st.markdown("#### Explanation")
                    for reason in reasons:
                        st.write(f"• {reason}")
                    st.markdown("</div>", unsafe_allow_html=True)

        with fraud_right:
            st.markdown("<div class='feature-card'>", unsafe_allow_html=True)
            st.markdown("#### Quick Insight")
            st.markdown("<p class='small-note'>Higher transfer sizes and sudden balance drops push the score upward. This demo uses a lightweight rule set to keep the example easy to understand.</p>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

    elif menu == "CLV":
        st.markdown("### Customer Lifetime Value")
        clv_left, clv_right = st.columns([1, 0.9], gap="large")
        with clv_left:
            income = st.number_input("Income", min_value=0.0, value=50000.0)
            transactions = st.number_input("Transactions", min_value=0, value=12)
            if st.button("Predict CLV"):
                res = call_api("clv", {
                    "income": income,
                    "transactions": transactions
                })

                if "error" in res:
                    st.error(res["error"])
                else:
                    clv_value = res.get("clv", 0)
                    log_activity("CLV", "Prediction generated", f"Income {income:.2f} -> CLV {clv_value}")
                    refresh_remote_data()
                    st.success(f"💰 CLV: {clv_value}")

        with clv_right:
            st.markdown("<div class='feature-card'>", unsafe_allow_html=True)
            st.markdown("#### Why it matters")
            st.markdown("<p class='small-note'>CLV helps prioritize retention efforts and tailor premium offers to customers with stronger revenue potential.</p>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

    elif menu == "Recommendation":
        st.markdown("### Product Recommendation")
        rec_left, rec_right = st.columns([1, 0.9], gap="large")
        with rec_left:
            age = st.number_input("Age", min_value=18, value=28)
            salary = st.number_input("Salary", min_value=0.0, value=62000.0)
            if st.button("Recommend"):
                res = call_api("recommend", {
                    "age": age,
                    "salary": salary
                })

                if "error" in res:
                    st.error(res["error"])
                else:
                    product = res.get("product")
                    log_activity("Recommend", "Product suggested", f"Age {age} | Salary {salary:.2f} -> {product}")
                    refresh_remote_data()
                    st.success(f"📌 {product}")

        with rec_right:
            st.markdown("<div class='feature-card'>", unsafe_allow_html=True)
            st.markdown("#### Suggestion logic")
            st.markdown("<p class='small-note'>Younger users get a student-style option, high earners get a premium card, and everyone else gets a safer savings-focused recommendation.</p>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

    elif menu == "Insights":
        st.markdown("### Business Insights")
        insight_left, insight_right = st.columns([1.05, 0.95], gap="large")
        with insight_left:
            history_df = pd.DataFrame(st.session_state.backend_history)
            if not history_df.empty:
                history_df["created_at"] = pd.to_datetime(history_df["created_at"], errors="coerce")
                history_df["hour"] = history_df["created_at"].dt.hour
                history_df["module"] = history_df["action"].map({
                    "fraud": "Fraud",
                    "clv": "CLV",
                    "recommend": "Recommendation",
                }).fillna(history_df["action"])

                hourly = history_df.groupby("hour").size().reset_index(name="count")
                fig = px.line(hourly, x="hour", y="count", markers=True, title="Activity by Hour", line_shape="spline")
                fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                st.plotly_chart(fig, use_container_width=True)

                module_mix = history_df.groupby("module").size().reset_index(name="count")
                fig2 = px.bar(module_mix, x="module", y="count", color="module", title="Module Usage Mix", color_discrete_sequence=["#38bdf8", "#22c55e", "#f59e0b"])
                fig2.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=False)
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("The insights page becomes useful once you generate some backend activity.")

        with insight_right:
            metrics = st.session_state.backend_metrics
            st.markdown("<div class='hero-card'>", unsafe_allow_html=True)
            st.markdown("#### Key Findings")
            st.markdown(f"<div class='feature-card' style='margin-bottom:0.85rem;'><div class='metric-label'>High Risk Alerts</div><div class='metric-value'>{metrics.get('high_risk_alerts', 0)}</div><div class='metric-subtle'>Fraud scans crossing the alert threshold</div></div>", unsafe_allow_html=True)
            st.markdown(f"<div class='feature-card' style='margin-bottom:0.85rem;'><div class='metric-label'>Recent Week Activity</div><div class='metric-value'>{metrics.get('recent_days', 0)}</div><div class='metric-subtle'>Tracked in the last 7 days</div></div>", unsafe_allow_html=True)
            st.markdown("<div class='feature-card'><div class='metric-label'>Project Value</div><div class='small-note'>This version adds persistence, analytics, and a cleaner UI so it reads like a complete banking intelligence prototype.</div></div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

    elif menu == "Activity Log":
        st.markdown("### Recent Activity")
        if st.button("Clear History"):
            st.session_state.activity_log = []
            st.rerun()

        session_df = pd.DataFrame(st.session_state.activity_log)
        remote_df = pd.DataFrame(st.session_state.backend_history)

        if not session_df.empty:
            st.markdown("#### Session Log")
            st.dataframe(session_df, use_container_width=True, hide_index=True)

        if not remote_df.empty:
            st.markdown("#### Saved Backend History")
            display_df = remote_df[["created_at", "action", "title", "details", "risk_score"]].copy()
            st.dataframe(display_df, use_container_width=True, hide_index=True)

        if session_df.empty and remote_df.empty:
            st.info("No activity captured yet. Run a fraud scan, CLV estimate, or recommendation to populate this view.")

    st.markdown("---")
    st.markdown("© 2026 ALERTEX")