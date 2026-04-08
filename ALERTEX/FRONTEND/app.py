import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from datetime import datetime
import json

# ============= CONFIG =============
BACKEND_URL = "http://localhost:5000"

# ============= CSS STYLING =============
st.set_page_config(page_title="ALERTEX 2.0", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
:root {
    --primary: #6366F1;
    --secondary: #8B5CF6;
    --accent: #EC4899;
    --success: #10B981;
    --warning: #F59E0B;
    --danger: #EF4444;
    --dark-bg: #0F172A;
    --darker-bg: #020617;
    --card-bg: rgba(30, 41, 59, 0.8);
    --border-color: rgba(148, 163, 184, 0.2);
}

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    background-color: var(--dark-bg);
    color: #E2E8F0;
    font-family: 'Inter', 'Space Grotesk', sans-serif;
}

.main { background-color: var(--dark-bg) !important; }
.stApp { background-color: var(--dark-bg) !important; }

/* Hero & Card Styles */
.hero-card, .glass-card {
    background: linear-gradient(135deg, rgba(99, 102, 241, 0.1) 0%, rgba(139, 92, 246, 0.1) 100%);
    border: 1px solid var(--border-color);
    border-radius: 16px;
    padding: 24px;
    backdrop-filter: blur(10px);
    margin: 12px 0;
}

.hero-card h1 {
    font-size: 2.5rem;
    font-weight: 800;
    background: linear-gradient(135deg, #6366F1, #EC4899);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 10px 0;
}

.hero-card p { font-size: 1rem; color: #CBD5E1; margin: 8px 0; }

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%) !important;
    color: white !important;
    border: none !important;
    padding: 10px 24px !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    transition: all 0.3s ease !important;
}

.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 20px rgba(99, 102, 241, 0.3) !important;
}

/* Metrics */
.metric-card {
    background: linear-gradient(135deg, rgba(99, 102, 241, 0.15), rgba(139, 92, 246, 0.15));
    border: 1px solid var(--border-color);
    border-radius: 12px;
    padding: 16px;
    text-align: center;
}

.metric-value { font-size: 1.8rem; font-weight: 700; color: #6366F1; }
.metric-label { font-size: 0.85rem; color: #94A3B8; margin-top: 4px; }

/* Alert Messages */
.alert-success {
    background: rgba(16, 185, 129, 0.15) !important;
    border: 1px solid rgba(16, 185, 129, 0.3) !important;
    border-radius: 8px !important;
    padding: 12px !important;
    color: #6EE7B7 !important;
}

.alert-danger {
    background: rgba(239, 68, 68, 0.15) !important;
    border: 1px solid rgba(239, 68, 68, 0.3) !important;
    border-radius: 8px !important;
    padding: 12px !important;
    color: #FCA5A5 !important;
}

.alert-warning {
    background: rgba(245, 158, 11, 0.15) !important;
    border: 1px solid rgba(245, 158, 11, 0.3) !important;
    border-radius: 8px !important;
    padding: 12px !important;
    color: #FCD34D !important;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 8px; border-bottom: 1px solid var(--border-color); }
.stTabs [data-baseweb="tab"] {
    padding: 12px 24px !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 8px 8px 0 0 !important;
    color: #94A3B8 !important;
}

.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, rgba(99, 102, 241, 0.2), rgba(139, 92, 246, 0.2)) !important;
    color: #E2E8F0 !important;
}

/* Input Fields */
.stTextInput > div > div > input,
.stSelectbox [data-baseweb="select"] {
    background-color: rgba(15, 23, 42, 0.8) !important;
    border: 1px solid var(--border-color) !important;
    color: #E2E8F0 !important;
    border-radius: 8px !important;
    padding: 10px 12px !important;
}

/* Table */
.dataframe {
    background-color: rgba(30, 41, 59, 0.5) !important;
    border: 1px solid var(--border-color) !important;
    border-radius: 8px !important;
}

.row_heading { background-color: rgba(99, 102, 241, 0.1) !important; }

/* Status Badges */
.status-high { color: var(--danger); font-weight: 600; }
.status-medium { color: var(--warning); font-weight: 600; }
.status-low { color: var(--success); font-weight: 600; }
</style>
""", unsafe_allow_html=True)

# ============= SESSION STATE INIT =============
if "token" not in st.session_state:
    st.session_state.token = None
if "username" not in st.session_state:
    st.session_state.username = None
if "email" not in st.session_state:
    st.session_state.email = None
if "role" not in st.session_state:
    st.session_state.role = None
if "current_page" not in st.session_state:
    st.session_state.current_page = "dashboard"
if "backend_metrics" not in st.session_state:
    st.session_state.backend_metrics = {}
if "backend_history" not in st.session_state:
    st.session_state.backend_history = []
if "activity_log" not in st.session_state:
    st.session_state.activity_log = []

# ============= API HELPERS =============
def call_api(endpoint, data):
    try:
        headers = {"Authorization": st.session_state.token}
        response = requests.post(f"{BACKEND_URL}{endpoint}", json=data, headers=headers)
        return response.status_code, response.json()
    except Exception as e:
        return 500, {"message": str(e)}

def get_api(endpoint, params=None):
    try:
        headers = {"Authorization": st.session_state.token}
        response = requests.get(f"{BACKEND_URL}{endpoint}", headers=headers, params=params)
        return response.status_code, response.json()
    except Exception as e:
        return 500, {"message": str(e)}

def refresh_remote_data():
    status, metrics = get_api("/metrics")
    if status == 200:
        st.session_state.backend_metrics = metrics
    
    status, history_data = get_api("/history", {"limit": 50})
    if status == 200:
        st.session_state.backend_history = history_data.get("history", [])

def severity_for_risk(risk):
    if risk >= 70:
        return "🔴 High"
    elif risk >= 30:
        return "🟡 Medium"
    else:
        return "🟢 Low"

# ============= LOGIN PAGE =============
def login_page():
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("""
        <div class="hero-card">
            <h1>ALERTEX</h1>
            <p style="font-size: 1.2rem; color: #94A3B8;">Banking Intelligence Platform</p>
            <p style="margin-top: 20px;">Detect fraud, optimize customer value, and get smart recommendations—powered by AI.</p>
            <div style="margin-top: 24px;">
                <p>✅ Real-time Fraud Detection</p>
                <p>✅ Customer Lifetime Value Analysis</p>
                <p>✅ Smart Product Recommendations</p>
                <p>✅ Advanced Analytics Dashboard</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("<div class='hero-card'>", unsafe_allow_html=True)
        
        tab1, tab2 = st.tabs(["Login", "Sign Up"])
        
        with tab1:
            st.subheader("Login")
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            
            if st.button("Login", use_container_width=True):
                if not username or not password:
                    st.error("Please fill all fields")
                else:
                    status, result = call_api("/login", {"username": username, "password": password})
                    if status == 200:
                        st.session_state.token = result["token"]
                        st.session_state.username = result["username"]
                        st.session_state.email = result["email"]
                        st.session_state.role = result.get("role", "user")
                        st.success("Logged in successfully!")
                        st.rerun()
                    else:
                        st.error(result.get("message", "Login failed"))
        
        with tab2:
            st.subheader("Sign Up")
            new_username = st.text_input("New Username")
            new_email = st.text_input("Email")
            new_password = st.text_input("Password", type="password", key="signup_password")
            
            if st.button("Sign Up", use_container_width=True):
                if not new_username or not new_email or not new_password:
                    st.error("Please fill all fields")
                else:
                    status, result = call_api("/signup", {"username": new_username, "email": new_email, "password": new_password})
                    if status == 200:
                        st.success("Account created! Please log in.")
                    else:
                        st.error(result.get("message", "Signup failed"))
        
        st.markdown("</div>", unsafe_allow_html=True)

# ============= DASHBOARD PAGE =============
def dashboard_page():
    st.markdown(f"<h2 style='color: #6366F1;'>Welcome back, {st.session_state.username}!</h2>", unsafe_allow_html=True)
    
    refresh_remote_data()
    
    # Metrics Row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{st.session_state.backend_metrics.get('fraud_scans', 0)}</div>
            <div class="metric-label">Fraud Scans</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{st.session_state.backend_metrics.get('high_risk_alerts', 0)}</div>
            <div class="metric-label">High Risk</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{st.session_state.backend_metrics.get('clv_requests', 0)}</div>
            <div class="metric-label">CLV Analysis</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{st.session_state.backend_metrics.get('total_users', 0)}</div>
            <div class="metric-label">Total Users</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.divider()
    
    # Tabs
    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(
        ["🎯 Overview", "🚨 Fraud", "💰 CLV", "📦 Recommend", "📊 Insights", "📝 Activity", "⚙️ Settings"]
    )
    
    with tab1:
        overview_tab()
    with tab2:
        fraud_tab()
    with tab3:
        clv_tab()
    with tab4:
        recommendation_tab()
    with tab5:
        insights_tab()
    with tab6:
        activity_tab()
    with tab7:
        settings_tab()
    
    # Role-based Admin Section
    if st.session_state.role == "admin":
        st.divider()
        st.markdown("<h3 style='color: #EC4899;'>🔐 Admin Panel</h3>", unsafe_allow_html=True)
        admin_tab()

# ============= TAB FUNCTIONS =============
def overview_tab():
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("<h4>Activity Trend (7 days)</h4>", unsafe_allow_html=True)
        trend_data = {
            "Day": ["Day 1", "Day 2", "Day 3", "Day 4", "Day 5", "Day 6", "Day 7"],
            "Events": [2, 5, 8, 12, 10, 7, 15]
        }
        df_trend = pd.DataFrame(trend_data)
        fig = px.line(df_trend, x="Day", y="Events", markers=True, template="plotly_dark")
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("<h4>Risk Distribution</h4>", unsafe_allow_html=True)
        risk_data = {
            "Severity": ["Low", "Medium", "High"],
            "Count": [25, 12, 3]
        }
        df_risk = pd.DataFrame(risk_data)
        fig = px.pie(df_risk, names="Severity", values="Count", template="plotly_dark")
        st.plotly_chart(fig, use_container_width=True)

def fraud_tab():
    st.markdown("<h4>🚨 Fraud Detection</h4>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        amount = st.number_input("Transaction Amount ($)", value=5000)
    with col2:
        oldbalance = st.number_input("Current Balance ($)", value=20000)
    
    col1, col2 = st.columns(2)
    with col1:
        newbalance = st.number_input("New Balance ($)", value=15000)
    with col2:
        st.empty()
    
    if st.button("🔍 Analyze Transaction", use_container_width=True):
        status, result = call_api("/predict", {
            "amount": amount,
            "oldbalanceOrg": oldbalance,
            "newbalanceOrig": newbalance
        })
        
        if status == 200:
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{result['risk_score']:.1f}%</div>
                    <div class="metric-label">Risk Score</div>
                </div>
                """, unsafe_allow_html=True)
            with col2:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{result['severity']}</div>
                    <div class="metric-label">Severity</div>
                </div>
                """, unsafe_allow_html=True)
            with col3:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{'✅' if not result['alert_sent'] else '⚠️'}</div>
                    <div class="metric-label">Status</div>
                </div>
                """, unsafe_allow_html=True)
            
            st.markdown(f"<p style='color: #94A3B8;'><strong>Summary:</strong> {result['summary']}</p>", unsafe_allow_html=True)
            st.markdown(f"<p style='color: #CBD5E1;'><strong>Reasons:</strong> {', '.join(result['reasons'])}</p>", unsafe_allow_html=True)

def clv_tab():
    st.markdown("<h4>💰 Customer Lifetime Value</h4>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        income = st.number_input("Annual Income ($)", value=50000)
    with col2:
        transactions = st.number_input("Monthly Transactions", value=12)
    
    if st.button("📈 Calculate CLV", use_container_width=True):
        status, result = call_api("/clv", {"income": income, "transactions": transactions})
        if status == 200:
            st.markdown(f"""
            <div class="glass-card">
                <p style="font-size: 2rem; color: #10B981; font-weight: 700;">${result['clv']:,.2f}</p>
                <p style="color: #94A3B8;">Estimated lifetime value</p>
                <p style="margin-top: 12px; color: #CBD5E1;"><strong>Segment:</strong> {result['band']}</p>
            </div>
            """, unsafe_allow_html=True)

def recommendation_tab():
    st.markdown("<h4>📦 Product Recommendation</h4>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        age = st.number_input("Customer Age", value=30)
    with col2:
        salary = st.number_input("Annual Salary ($)", value=60000)
    
    if st.button("💡 Get Recommendation", use_container_width=True):
        status, result = call_api("/recommend", {"age": age, "salary": salary})
        if status == 200:
            st.markdown(f"""
            <div class="glass-card">
                <p style="font-size: 1.3rem; color: #6366F1; font-weight: 700;">{result['product']}</p>
                <p style="color: #94A3B8; margin-top: 8px;">{result['reason']}</p>
            </div>
            """, unsafe_allow_html=True)

def insights_tab():
    st.markdown("<h4>📊 Analytics & Insights</h4>", unsafe_allow_html=True)
    
    # Create summary data
    if st.session_state.backend_history:
        fraud_actions = [h for h in st.session_state.backend_history if h["action"] == "fraud"]
        clv_actions = [h for h in st.session_state.backend_history if h["action"] == "clv"]
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown(f"<p style='color: #94A3B8;'><strong>Total Fraud Scans:</strong> {len(fraud_actions)}</p>", unsafe_allow_html=True)
            if fraud_actions:
                avg_risk = sum([h.get("risk_score", 0) for h in fraud_actions]) / len(fraud_actions)
                st.markdown(f"<p style='color: #94A3B8;'><strong>Average Risk:</strong> {avg_risk:.1f}%</p>", unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"<p style='color: #94A3B8;'><strong>Total CLV Requests:</strong> {len(clv_actions)}</p>", unsafe_allow_html=True)

def activity_tab():
    st.markdown("<h4>📝 Activity Log</h4>", unsafe_allow_html=True)
    
    if st.session_state.backend_history:
        df_history = pd.DataFrame([{
            "Type": h["action"].upper(),
            "Title": h["title"],
            "Risk": h.get("risk_score", "-"),
            "Time": h["created_at"][:10]
        } for h in st.session_state.backend_history[:20]])
        st.dataframe(df_history, use_container_width=True)
    else:
        st.info("No activity yet")

def settings_tab():
    st.markdown("<h4>⚙️ Settings</h4>", unsafe_allow_html=True)
    
    status, profile = get_api("/profile")
    if status == 200:
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown(f"<p><strong>Username:</strong> {profile.get('username')}</p>", unsafe_allow_html=True)
            st.markdown(f"<p><strong>Email:</strong> {profile.get('email')}</p>", unsafe_allow_html=True)
            st.markdown(f"<p><strong>Role:</strong> {profile.get('role')}</p>", unsafe_allow_html=True)
        
        with col2:
            full_name = st.text_input("Full Name", value=profile.get("full_name", ""))
            department = st.text_input("Department", value=profile.get("department", ""))
            phone = st.text_input("Phone", value=profile.get("phone", ""))
        
        st.divider()
        st.markdown("<h5>🔐 Change Password</h5>", unsafe_allow_html=True)
        
        col1, col2 = st.columns(2)
        with col1:
            old_password = st.text_input("Current Password", type="password")
        with col2:
            new_password = st.text_input("New Password", type="password")
        
        if st.button("💾 Update Settings"):
            update_data = {
                "full_name": full_name,
                "department": department,
                "phone": phone
            }
            status, result = call_api("/profile", update_data)  # This would need PUT method
    
    st.divider()
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.token = None
        st.session_state.username = None
        st.session_state.role = None
        st.rerun()

def admin_tab():
    admin_col1, admin_col2, admin_col3 = st.columns(3)
    
    with admin_col1:
        if st.button("👥 User Management"):
            st.session_state.current_page = "admin_users"
    with admin_col2:
        if st.button("📋 Audit Log"):
            st.session_state.current_page = "admin_audit"
    with admin_col3:
        if st.button("📊 System Health"):
            st.session_state.current_page = "admin_health"
    
    if st.session_state.current_page == "admin_users":
        admin_users_page()
    elif st.session_state.current_page == "admin_audit":
        admin_audit_page()
    elif st.session_state.current_page == "admin_health":
        admin_health_page()

def admin_users_page():
    st.markdown("<h4>👥 User Management</h4>", unsafe_allow_html=True)
    
    status, result = get_api("/admin/users")
    if status == 200:
        df_users = pd.DataFrame(result['users'])
        st.dataframe(df_users, use_container_width=True)
        
        st.markdown("<h5>Change User Role</h5>", unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1:
            target_user = st.selectbox("Select User", df_users['username'].tolist())
        with col2:
            new_role = st.selectbox("New Role", ["user", "analyst", "admin"])
        
        if st.button("Update Role"):
            status, result = call_api(f"/admin/user/{target_user}/role", {"role": new_role})
            if status == 200:
                st.success(result.get("message"))
            else:
                st.error(result.get("message"))

def admin_audit_page():
    st.markdown("<h4>📋 Audit Log</h4>", unsafe_allow_html=True)
    
    status, result = get_api("/admin/audit-log")
    if status == 200:
        df_audit = pd.DataFrame(result['audit_log'])
        st.dataframe(df_audit, use_container_width=True)

def admin_health_page():
    st.markdown("<h4>📊 System Health</h4>", unsafe_allow_html=True)
    
    status, result = get_api("/admin/system-health")
    if status == 200:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Status", result.get("status"))
        with col2:
            st.metric("Version", result.get("version"))
        with col3:
            st.metric("Total Users", result["database"]["total_users"])
        
        st.divider()
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total Events", result["database"]["total_events"])
        with col2:
            st.metric("High Risk Alerts", result["fraud_stats"]["high_risk_alerts"])

# ============= MAIN FLOW =============
if st.session_state.token:
    dashboard_page()
else:
    login_page()
