from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from flask_bcrypt import Bcrypt
import jwt
from datetime import datetime, timedelta, UTC
import json
import sqlite3
from pathlib import Path
import smtplib
from email.mime.text import MIMEText
from functools import wraps
import csv
import io
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors

app = Flask(__name__)
CORS(app)

bcrypt = Bcrypt(app)

# ============= CONFIG =============
SECRET_KEY = "ALERTEX_PROD_SECRET_KEY_CHANGE_ME_2026"
DB_PATH = Path(__file__).with_name("alertex_prod.db")

SENDER_EMAIL = "chithrapandi9686@gmail.com"
SENDER_PASSWORD = "xexw zxel dawh vnlg"

# ============= DATABASE HELPERS =============
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    
    # Users table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    
    # User profiles table (roles, preferences)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_profiles (
            username TEXT PRIMARY KEY,
            role TEXT DEFAULT 'user',
            full_name TEXT,
            department TEXT,
            phone TEXT,
            theme TEXT DEFAULT 'dark',
            notifications_enabled INTEGER DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY(username) REFERENCES users(username)
        )
    """)
    
    # History/Audit table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            action TEXT NOT NULL,
            title TEXT NOT NULL,
            details TEXT NOT NULL,
            payload TEXT NOT NULL,
            result TEXT NOT NULL,
            risk_score REAL,
            created_at TEXT NOT NULL
        )
    """)
    
    # Reports table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            report_type TEXT NOT NULL,
            title TEXT NOT NULL,
            data TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    
    # Audit log table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            action TEXT NOT NULL,
            resource TEXT NOT NULL,
            details TEXT,
            created_at TEXT NOT NULL
        )
    """)
    
    # Notifications table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            type TEXT NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    
    # Transaction limits table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transaction_limits (
            username TEXT PRIMARY KEY,
            daily_limit REAL DEFAULT 50000,
            monthly_limit REAL DEFAULT 500000,
            created_at TEXT NOT NULL,
            FOREIGN KEY(username) REFERENCES users(username)
        )
    """)
    
    # Merchant whitelist table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS whitelist_merchants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            merchant_id TEXT,
            merchant_name TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(username, merchant_id),
            FOREIGN KEY(username) REFERENCES users(username)
        )
    """)
    
    # Device tracking table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            device_id TEXT,
            user_agent TEXT,
            ip_address TEXT,
            first_seen TEXT NOT NULL,
            last_seen TEXT NOT NULL,
            FOREIGN KEY(username) REFERENCES users(username)
        )
    """)
    
    conn.commit()
    conn.close()

# ============= DB OPERATIONS =============
def get_user(username):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return row

def get_user_profile(username):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM user_profiles WHERE username = ?", (username,)).fetchone()
    conn.close()
    return row

def get_user_role(username):
    profile = get_user_profile(username)
    return profile["role"] if profile else "user"

def record_history(username, action, title, details, payload=None, result=None, risk_score=None):
    conn = get_db_connection()
    conn.execute(
        """INSERT INTO history (username, action, title, details, payload, result, risk_score, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (username, action, title, details, json.dumps(payload or {}), json.dumps(result or {}), risk_score, datetime.now(UTC).isoformat())
    )
    conn.commit()
    conn.close()

def record_audit(username, action, resource, details=None):
    conn = get_db_connection()
    conn.execute(
        """INSERT INTO audit_log (username, action, resource, details, created_at)
           VALUES (?, ?, ?, ?, ?)""",
        (username, action, resource, details, datetime.now(UTC).isoformat())
    )
    conn.commit()
    conn.close()

def add_notification(username, notif_type, title, message):
    conn = get_db_connection()
    conn.execute(
        """INSERT INTO notifications (username, type, title, message, created_at)
           VALUES (?, ?, ?, ?, ?)""",
        (username, notif_type, title, message, datetime.now(UTC).isoformat())
    )
    conn.commit()
    conn.close()

def get_history(username=None, limit=50, action_filter=None):
    conn = get_db_connection()
    query = "SELECT * FROM history WHERE 1=1"
    params = []
    if username:
        query += " AND username = ?"
        params.append(username)
    if action_filter:
        query += " AND action = ?"
        params.append(action_filter)
    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return rows

def get_metrics(username=None):
    conn = get_db_connection()
    params = []
    user_filter = ""
    if username:
        user_filter = "WHERE username = ?"
        params.append(username)
    
    total_users = conn.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
    total_events = conn.execute(f"SELECT COUNT(*) AS count FROM history {user_filter}", params).fetchone()["count"]
    fraud_scans = conn.execute(f"SELECT COUNT(*) AS count FROM history {user_filter + (' AND' if user_filter else ' WHERE')} action = 'fraud'", params).fetchone()["count"]
    clv_requests = conn.execute(f"SELECT COUNT(*) AS count FROM history {user_filter + (' AND' if user_filter else ' WHERE')} action = 'clv'", params).fetchone()["count"]
    recommendation_requests = conn.execute(f"SELECT COUNT(*) AS count FROM history {user_filter + (' AND' if user_filter else ' WHERE')} action = 'recommend'", params).fetchone()["count"]
    high_risk_alerts = conn.execute(f"SELECT COUNT(*) AS count FROM history {user_filter + (' AND' if user_filter else ' WHERE')} action = 'fraud' AND risk_score >= 70", params).fetchone()["count"]
    recent_days = conn.execute(f"SELECT COUNT(*) AS count FROM history {user_filter + (' AND' if user_filter else ' WHERE')} created_at >= datetime('now', '-7 days')", params).fetchone()["count"]
    conn.close()
    
    return {
        "total_users": total_users,
        "total_events": total_events,
        "fraud_scans": fraud_scans,
        "clv_requests": clv_requests,
        "recommendation_requests": recommendation_requests,
        "high_risk_alerts": high_risk_alerts,
        "recent_days": recent_days,
    }

# ============= ENHANCED FRAUD DETECTION HELPERS =============
def check_velocity(username, time_window_minutes=5):
    """Check if user has too many fraud transactions in short time"""
    conn = get_db_connection()
    cutoff_time = (datetime.now(UTC) - timedelta(minutes=time_window_minutes)).isoformat()
    
    transactions = conn.execute("""
        SELECT COUNT(*) as count FROM history 
        WHERE username = ? AND action = 'fraud' AND created_at > ?
    """, (username, cutoff_time)).fetchone()
    
    conn.close()
    count = transactions['count'] if transactions else 0
    velocity_risk = min(count * 0.2, 0.6)
    return velocity_risk

def check_location_anomaly(username, country=None):
    """Check if user is in unusual location compared to last transaction"""
    if not country:
        return 0
    
    conn = get_db_connection()
    last_transaction = conn.execute("""
        SELECT payload FROM history 
        WHERE username = ? AND action = 'fraud' ORDER BY created_at DESC LIMIT 1
    """, (username,)).fetchone()
    
    conn.close()
    
    if last_transaction:
        try:
            payload = json.loads(last_transaction['payload'])
            last_country = payload.get('country', '')
            if last_country and last_country != country:
                return 0.3
        except:
            pass
    
    return 0

def check_amount_anomaly(username, current_amount):
    """Check if transaction is unusual for this user's average"""
    conn = get_db_connection()
    
    amounts = conn.execute("""
        SELECT json_extract(payload, '$.amount') as amount FROM history
        WHERE username = ? AND action = 'fraud' LIMIT 20
    """, (username,)).fetchall()
    
    conn.close()
    
    if not amounts:
        return 0
    
    amounts_list = [float(a['amount']) for a in amounts if a['amount']]
    if not amounts_list:
        return 0
    
    avg_amount = sum(amounts_list) / len(amounts_list)
    if avg_amount == 0:
        return 0
    
    avg_deviation = current_amount / avg_amount
    return 0.4 if avg_deviation > 5 else (0.2 if avg_deviation > 3 else 0)

def check_time_anomaly(username):
    """Check if transaction at unusual time for this user"""
    current_hour = datetime.now().hour
    is_night = current_hour < 6 or current_hour > 22
    return 0.25 if is_night else 0

def get_user_daily_total(username):
    """Get user's total transaction amount for today"""
    conn = get_db_connection()
    cutoff_time = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    
    result = conn.execute("""
        SELECT SUM(json_extract(payload, '$.amount')) as total FROM history
        WHERE username = ? AND action = 'fraud' AND created_at > ?
    """, (username, cutoff_time)).fetchone()
    
    conn.close()
    return float(result['total']) if result['total'] else 0

def get_transaction_limit(username):
    """Get user's daily transaction limit"""
    conn = get_db_connection()
    limit = conn.execute("""
        SELECT daily_limit FROM transaction_limits WHERE username = ?
    """, (username,)).fetchone()
    
    conn.close()
    return limit['daily_limit'] if limit else 50000

# ============= AUTH HELPERS =============
def generate_token(username):
    return jwt.encode({
        "user": username,
        "exp": datetime.now(UTC) + timedelta(hours=24)
    }, SECRET_KEY, algorithm="HS256")

def verify_token(token):
    try:
        decoded = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        user = decoded.get("user")
        if not get_user(user):
            return None
        return user
    except:
        return None

def require_auth(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        token = request.headers.get("Authorization")
        user = verify_token(token) if token else None
        if not user:
            return jsonify({"message": "Unauthorized"}), 401
        return f(*args, user=user, **kwargs)
    return wrapper

def require_role(required_role):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            token = request.headers.get("Authorization")
            user = verify_token(token) if token else None
            if not user:
                return jsonify({"message": "Unauthorized"}), 401
            
            user_role = get_user_role(user)
            roles_hierarchy = {"admin": 3, "analyst": 2, "user": 1}
            if roles_hierarchy.get(user_role, 0) < roles_hierarchy.get(required_role, 0):
                return jsonify({"message": "Insufficient permissions"}), 403
            
            return f(*args, user=user, **kwargs)
        return wrapper
    return decorator

def send_fraud_alert(user_email, risk):
    try:
        msg = MIMEText(f"""
🚨 ALERTEX FRAUD ALERT

A suspicious transaction was detected.

Risk Score: {risk}%

If this wasn't you, contact your bank immediately.
        """)
        msg['Subject'] = "🚨 ALERTEX Fraud Alert"
        msg['From'] = SENDER_EMAIL
        msg['To'] = user_email
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print("Email error:", e)
        return False

# ============= PUBLIC API ROUTES =============
@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "status": "running",
        "version": "2.0.0",
        "message": "ALERTEX Banking Intelligence Platform",
        "metrics": get_metrics(),
    })

# ============= AUTH ROUTES =============
@app.route('/signup', methods=['POST'])
def signup():
    data = request.json
    username = data.get("username")
    password = data.get("password")
    email = data.get("email")
    
    if not username or not password or not email:
        return jsonify({"message": "Missing required fields"}), 400
    
    if get_user(username):
        return jsonify({"message": "User already exists"}), 400
    
    hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
    conn = get_db_connection()
    
    try:
        conn.execute("INSERT INTO users (username, email, password, created_at) VALUES (?, ?, ?, ?)",
                     (username, email, hashed_pw, datetime.now(UTC).isoformat()))
        conn.execute("INSERT INTO user_profiles (username, role, full_name, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                     (username, "user", username, datetime.now(UTC).isoformat(), datetime.now(UTC).isoformat()))
        conn.commit()
        record_audit(None, "signup", f"user:{username}", "New user registered")
    except:
        return jsonify({"message": "Signup failed"}), 400
    finally:
        conn.close()
    
    return jsonify({"message": "User registered successfully"})

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    username = data.get("username")
    password = data.get("password")
    
    user_row = get_user(username)
    if not user_row:
        return jsonify({"message": "User not found"}), 404
    
    if not bcrypt.check_password_hash(user_row["password"], password):
        record_audit(username, "login_failed", f"user:{username}", "Invalid password")
        return jsonify({"message": "Invalid password"}), 401
    
    token = generate_token(username)
    profile = get_user_profile(username)
    record_audit(username, "login", f"user:{username}", "Successful login")
    
    return jsonify({
        "token": token,
        "username": username,
        "email": user_row["email"],
        "role": profile["role"] if profile else "user",
    })

@app.route('/update-password', methods=['POST'])
@require_auth
def update_password(user):
    data = request.json
    old_password = data.get("old_password")
    new_password = data.get("new_password")
    
    user_row = get_user(user)
    if not bcrypt.check_password_hash(user_row["password"], old_password):
        return jsonify({"message": "Invalid current password"}), 401
    
    if len(new_password) < 6:
        return jsonify({"message": "Password must be at least 6 characters"}), 400
    
    hashed_pw = bcrypt.generate_password_hash(new_password).decode('utf-8')
    conn = get_db_connection()
    conn.execute("UPDATE users SET password = ? WHERE username = ?", (hashed_pw, user))
    conn.commit()
    conn.close()
    
    record_audit(user, "password_changed", f"user:{user}", "Password updated")
    return jsonify({"message": "Password updated successfully"})

# ============= USER PROFILE ROUTES =============
@app.route('/profile', methods=['GET'])
@require_auth
def get_profile(user):
    user_row = get_user(user)
    profile_row = get_user_profile(user)
    
    if not profile_row:
        return jsonify({"message": "Profile not found"}), 404
    
    return jsonify({
        "username": user,
        "email": user_row["email"],
        "full_name": profile_row["full_name"],
        "department": profile_row["department"],
        "phone": profile_row["phone"],
        "role": profile_row["role"],
        "theme": profile_row["theme"],
        "notifications_enabled": profile_row["notifications_enabled"],
        "created_at": user_row["created_at"],
    })

@app.route('/profile', methods=['PUT'])
@require_auth
def update_profile(user):
    data = request.json
    conn = get_db_connection()
    
    conn.execute(
        """UPDATE user_profiles SET full_name = ?, department = ?, phone = ?, theme = ?, notifications_enabled = ?, updated_at = ?
           WHERE username = ?""",
        (data.get("full_name"), data.get("department"), data.get("phone"), 
         data.get("theme", "dark"), data.get("notifications_enabled", 1),
         datetime.now(UTC).isoformat(), user)
    )
    conn.commit()
    conn.close()
    
    record_audit(user, "profile_updated", f"user:{user}", "Profile information updated")
    return jsonify({"message": "Profile updated successfully"})

# ============= FRAUD DETECTION =============
@app.route('/predict', methods=['POST'])
@require_auth
def predict(user):
    data = request.json
    amount = data.get("amount", 0)
    oldbalanceOrg = data.get("oldbalanceOrg", 0)
    newbalanceOrig = data.get("newbalanceOrig", 0)
    
    user_row = get_user(user)
    user_email = user_row["email"] if user_row else ""
    
    balance_drop = max(oldbalanceOrg - newbalanceOrig, 0)
    risk_score = min((amount / 18000) * 0.7 + (balance_drop / max(oldbalanceOrg + 1, 1)) * 0.4 * 100, 1.0)
    risk_percent = round(risk_score * 100, 2)
    
    prediction = 1 if risk_score > 0.7 else 0
    
    reasons = []
    if amount > 10000:
        reasons.append("High transaction amount")
    if newbalanceOrig < oldbalanceOrg:
        reasons.append("Sudden balance drop detected")
    if not reasons:
        reasons.append("Normal transaction pattern")
    
    severity = "Low" if risk_percent < 30 else "Medium" if risk_percent < 70 else "High"
    
    if prediction == 1:
        send_fraud_alert(user_email, risk_percent)
        add_notification(user, "fraud_alert", "High-Risk Transaction", f"Transaction flagged at {risk_percent}% risk")
    
    result = {
        "prediction": prediction,
        "risk_score": risk_percent,
        "severity": severity,
        "reasons": reasons,
        "alert_sent": bool(prediction == 1),
        "summary": f"{severity} risk transaction" if prediction else "Transaction looks normal",
    }
    
    record_history(user, "fraud", f"{severity} fraud scan", f"Transaction assessed at {risk_percent}% risk",
                   payload={"amount": amount, "oldbalanceOrg": oldbalanceOrg, "newbalanceOrig": newbalanceOrig},
                   result=result, risk_score=risk_percent)
    
    return jsonify(result)

# ============= ENHANCED FRAUD DETECTION =============
@app.route('/predict-enhanced', methods=['POST'])
@require_auth
def predict_enhanced(user):
    """Enhanced fraud detection with multiple risk factors"""
    data = request.json
    amount = data.get("amount", 0)
    oldbalanceOrg = data.get("oldbalanceOrg", 0)
    newbalanceOrig = data.get("newbalanceOrig", 0)
    country = data.get("country", "US")
    
    user_row = get_user(user)
    user_email = user_row["email"] if user_row else ""
    
    # BASE SCORE (transaction amount & balance drop)
    balance_drop = max(oldbalanceOrg - newbalanceOrig, 0)
    base_score = min((amount / 18000) * 0.3 + (balance_drop / max(oldbalanceOrg + 1, 1)) * 0.2, 0.5)
    
    # VELOCITY CHECK (multiple trans in 5 min)
    velocity_score = check_velocity(user, time_window_minutes=5) * 0.2
    
    # LOCATION ANOMALY
    location_score = check_location_anomaly(user, country) * 0.15
    
    # AMOUNT ANOMALY
    amount_score = check_amount_anomaly(user, amount) * 0.1
    
    # TIME ANOMALY
    time_score = check_time_anomaly(user) * 0.05
    
    # DAILY LIMIT CHECK
    daily_total = get_user_daily_total(user)
    daily_limit = get_transaction_limit(user)
    limit_exceeded = daily_total + amount > daily_limit
    limit_score = 0.3 if limit_exceeded else 0
    
    # COMBINED SCORE
    risk_score = min(base_score + velocity_score + location_score + amount_score + time_score + limit_score, 1.0)
    risk_percent = round(risk_score * 100, 2)
    
    # BUILD REASON LIST
    reasons = []
    if amount > 10000:
        reasons.append("High transaction amount")
    if newbalanceOrig < oldbalanceOrg:
        reasons.append("Sudden balance drop detected")
    if velocity_score > 0.1:
        reasons.append("Multiple transactions in short time")
    if location_score > 0.1:
        reasons.append("Unusual location detected")
    if amount_score > 0.1:
        reasons.append("Transaction exceeds user average")
    if time_score > 0.1:
        reasons.append("Unusual time for transaction")
    if limit_exceeded:
        reasons.append(f"Daily limit exceeded (${daily_limit})")
    
    if not reasons:
        reasons = ["Normal transaction pattern"]
    
    # SEVERITY CLASSIFICATION
    severity = "Critical" if risk_percent >= 80 else "High" if risk_percent >= 60 else "Medium" if risk_percent >= 30 else "Low"
    
    prediction = 1 if risk_percent >= 70 else 0
    
    # SEND ALERT IF HIGH RISK
    if prediction == 1:
        send_fraud_alert(user_email, risk_percent)
        add_notification(user, "fraud_alert", f"Critical Risk Transaction", f"Transaction flagged at {risk_percent}% risk. Reasons: {', '.join(reasons[:2])}")
    
    result = {
        "prediction": prediction,
        "risk_score": risk_percent,
        "severity": severity,
        "reasons": reasons,
        "alert_sent": bool(prediction == 1),
        "summary": f"{severity} risk transaction" if prediction else "Transaction looks normal",
        "score_breakdown": {
            "base": round(base_score * 100, 2),
            "velocity": round(velocity_score * 100, 2),
            "location": round(location_score * 100, 2),
            "amount": round(amount_score * 100, 2),
            "time": round(time_score * 100, 2),
            "daily_limit": round(limit_score * 100, 2),
        },
        "daily_usage": {
            "current_total": round(daily_total, 2),
            "limit": daily_limit,
            "remaining": round(daily_limit - daily_total, 2)
        }
    }
    
    record_history(user, "fraud", f"{severity} fraud scan (enhanced)", f"Multi-factor risk assessment: {risk_percent}%",
                   payload={"amount": amount, "oldbalanceOrg": oldbalanceOrg, "newbalanceOrig": newbalanceOrig, "country": country},
                   result=result, risk_score=risk_percent)
    
    return jsonify(result)

# ============= CLV ROUTE =============
@app.route('/clv', methods=['POST'])
@require_auth
def clv(user):
    data = request.json
    income = data.get("income", 0)
    transactions = data.get("transactions", 0)
    
    clv_value = income * transactions * 0.1
    
    result = {
        "clv": round(clv_value, 2),
        "band": "High" if clv_value >= 100000 else "Medium" if clv_value >= 25000 else "Starter",
        "summary": "Estimated customer lifetime value",
    }
    
    record_history(user, "clv", "CLV prediction", f"CLV estimated at {result['clv']}",
                   payload={"income": income, "transactions": transactions},
                   result=result, risk_score=None)
    
    return jsonify(result)

# ============= RECOMMENDATION ROUTE =============
@app.route('/recommend', methods=['POST'])
@require_auth
def recommend(user):
    data = request.json
    age = data.get("age", 0)
    salary = data.get("salary", 0)
    
    if age < 25:
        product = "Student Credit Card"
    elif salary > 50000:
        product = "Premium Credit Card"
    else:
        product = "Savings Account"
    
    result = {
        "product": product,
        "reason": "Age-based starter product" if age < 25 else "Income-qualified premium offer" if salary > 50000 else "Balanced savings-first option",
    }
    
    record_history(user, "recommend", "Product recommendation", f"Recommended {product}",
                   payload={"age": age, "salary": salary},
                   result=result, risk_score=None)
    
    return jsonify(result)

# ============= METRICS & HISTORY =============
@app.route('/metrics', methods=['GET'])
@require_auth
def metrics(user):
    return jsonify(get_metrics(user))

@app.route('/history', methods=['GET'])
@require_auth
def history(user):
    limit = int(request.args.get("limit", 50))
    action_filter = request.args.get("action")
    
    rows = get_history(user, limit, action_filter)
    items = []
    for row in rows:
        items.append({
            "id": row["id"],
            "action": row["action"],
            "title": row["title"],
            "details": row["details"],
            "payload": json.loads(row["payload"]),
            "result": json.loads(row["result"]),
            "risk_score": row["risk_score"],
            "created_at": row["created_at"],
        })
    return jsonify({"history": items})

# ============= NOTIFICATIONS =============
@app.route('/notifications', methods=['GET'])
@require_auth
def get_notifications(user):
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM notifications WHERE username = ? ORDER BY id DESC LIMIT 20", (user,)).fetchall()
    conn.close()
    
    notifications = [dict(row) for row in rows]
    return jsonify({"notifications": notifications})

@app.route('/notifications/<int:notif_id>/read', methods=['POST'])
@require_auth
def mark_notification_read(user, notif_id):
    conn = get_db_connection()
    conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ? AND username = ?", (notif_id, user))
    conn.commit()
    conn.close()
    return jsonify({"message": "Notification marked as read"})

# ============= CSV BATCH PROCESSING =============
@app.route('/batch-fraud', methods=['POST'])
@require_auth
def batch_fraud(user):
    if 'file' not in request.files:
        return jsonify({"message": "No file provided"}), 400
    
    file = request.files['file']
    if not file.filename.endswith('.csv'):
        return jsonify({"message": "Only CSV files allowed"}), 400
    
    try:
        stream = io.StringIO(file.stream.read().decode("utf-8"), newline=None)
        csv_data = csv.DictReader(stream)
        
        results = []
        for row in csv_data:
            amount = float(row.get("amount", 0))
            oldbalanceOrg = float(row.get("oldbalanceOrg", 0))
            newbalanceOrig = float(row.get("newbalanceOrig", 0))
            
            balance_drop = max(oldbalanceOrg - newbalanceOrig, 0)
            risk_score = min((amount / 18000) * 0.7 + (balance_drop / max(oldbalanceOrg + 1, 1)) * 0.4 * 100, 1.0)
            risk_percent = round(risk_score * 100, 2)
            
            severity = "Low" if risk_percent < 30 else "Medium" if risk_percent < 70 else "High"
            results.append({
                "transaction_id": row.get("id", ""),
                "amount": amount,
                "risk_score": risk_percent,
                "severity": severity,
                "flagged": risk_percent >= 70,
            })
        
        record_audit(user, "batch_fraud", "batch_upload", f"Processed {len(results)} transactions")
        return jsonify({"results": results, "total": len(results)})
    except Exception as e:
        return jsonify({"message": f"Error processing file: {str(e)}"}), 400

# ============= REPORT GENERATION =============
@app.route('/report/fraud-summary', methods=['GET'])
@require_auth
def fraud_report(user):
    rows = get_history(user, 100, "fraud")
    
    risk_counts = {"Low": 0, "Medium": 0, "High": 0}
    total_risk = 0
    for row in rows:
        result = json.loads(row["result"])
        severity = result.get("severity", "Low")
        risk_counts[severity] += 1
        total_risk += result.get("risk_score", 0)
    
    avg_risk = round(total_risk / len(rows), 2) if rows else 0
    
    data = {
        "report_type": "fraud_summary",
        "generated_at": datetime.now(UTC).isoformat(),
        "user": user,
        "total_scans": len(rows),
        "average_risk": avg_risk,
        "risk_breakdown": risk_counts,
    }
    
    record_audit(user, "report_generated", "fraud_summary", "Fraud summary report generated")
    return jsonify(data)

@app.route('/report/export-csv', methods=['GET'])
@require_auth
def export_csv(user):
    report_type = request.args.get("type", "history")
    
    if report_type == "history":
        rows = get_history(user, 500)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["ID", "Action", "Title", "Details", "Risk Score", "Created At"])
        
        for row in rows:
            writer.writerow([row["id"], row["action"], row["title"], row["details"], row["risk_score"], row["created_at"]])
        
        output.seek(0)
        record_audit(user, "export_csv", report_type, "CSV export generated")
        return send_file(io.BytesIO(output.getvalue().encode()), mimetype="text/csv", as_attachment=True, download_name="history.csv")
    
    return jsonify({"message": "CSV export generated"})

# ============= TRANSACTION LIMITS =============
@app.route('/limit/set', methods=['POST'])
@require_auth
def set_transaction_limit(user):
    """Set user's daily transaction limit"""
    data = request.json
    daily_limit = data.get("daily_limit", 50000)
    monthly_limit = data.get("monthly_limit", 500000)
    
    if daily_limit <= 0 or monthly_limit <= 0:
        return jsonify({"message": "Limits must be positive"}), 400
    
    conn = get_db_connection()
    conn.execute("""
        INSERT OR REPLACE INTO transaction_limits 
        (username, daily_limit, monthly_limit, created_at) 
        VALUES (?, ?, ?, ?)
    """, (user, daily_limit, monthly_limit, datetime.now(UTC).isoformat()))
    conn.commit()
    conn.close()
    
    record_audit(user, "set_limit", f"transaction_limit", f"Daily: ${daily_limit}, Monthly: ${monthly_limit}")
    add_notification(user, "settings", "Limit Updated", f"Daily limit set to ${daily_limit}")
    
    return jsonify({
        "message": "Limits updated successfully",
        "daily_limit": daily_limit,
        "monthly_limit": monthly_limit
    })

@app.route('/limit/get', methods=['GET'])
@require_auth
def get_limits(user):
    """Get user's current transaction limits"""
    conn = get_db_connection()
    limits = conn.execute("""
        SELECT daily_limit, monthly_limit FROM transaction_limits 
        WHERE username = ?
    """, (user,)).fetchone()
    
    conn.close()
    
    if limits:
        return jsonify({
            "daily_limit": limits['daily_limit'],
            "monthly_limit": limits['monthly_limit'],
            "daily_usage": get_user_daily_total(user)
        })
    
    return jsonify({
        "daily_limit": 50000,
        "monthly_limit": 500000,
        "daily_usage": 0
    })

# ============= MERCHANT WHITELIST =============
@app.route('/merchant/whitelist', methods=['POST'])
@require_auth
def whitelist_merchant(user):
    """Add trusted merchant to whitelist"""
    data = request.json
    merchant_id = data.get("merchant_id", f"merchant_{datetime.now().timestamp()}")
    merchant_name = data.get("name")
    
    if not merchant_name:
        return jsonify({"message": "Merchant name required"}), 400
    
    conn = get_db_connection()
    try:
        conn.execute("""
            INSERT INTO whitelist_merchants 
            (username, merchant_id, merchant_name, created_at) 
            VALUES (?, ?, ?, ?)
        """, (user, merchant_id, merchant_name, datetime.now(UTC).isoformat()))
        conn.commit()
    except:
        conn.close()
        return jsonify({"message": "Merchant already whitelisted"}), 400
    finally:
        conn.close()
    
    record_audit(user, "whitelist_merchant", f"merchant:{merchant_id}", merchant_name)
    add_notification(user, "whitelist", "Merchant Added", f"{merchant_name} whitelisted")
    
    return jsonify({"message": f"Merchant {merchant_name} whitelisted successfully"})

@app.route('/merchant/whitelist', methods=['GET'])
@require_auth
def get_whitelist(user):
    """Get user's whitelisted merchants"""
    conn = get_db_connection()
    merchants = conn.execute("""
        SELECT merchant_id, merchant_name, created_at FROM whitelist_merchants 
        WHERE username = ? ORDER BY created_at DESC
    """, (user,)).fetchall()
    
    conn.close()
    
    return jsonify({
        "merchants": [dict(m) for m in merchants],
        "total": len(merchants)
    })

@app.route('/merchant/whitelist/<merchant_id>', methods=['DELETE'])
@require_auth
def remove_whitelist(user, merchant_id):
    """Remove merchant from whitelist"""
    conn = get_db_connection()
    conn.execute("""
        DELETE FROM whitelist_merchants 
        WHERE username = ? AND merchant_id = ?
    """, (user, merchant_id))
    conn.commit()
    conn.close()
    
    record_audit(user, "remove_whitelist", f"merchant:{merchant_id}", "Merchant removed from whitelist")
    
    return jsonify({"message": "Merchant removed from whitelist"})

# ============= ADMIN ROUTES =============
@app.route('/admin/users', methods=['GET'])
@require_role("admin")
def admin_users(user):
    conn = get_db_connection()
    rows = conn.execute("SELECT u.username, u.email, u.created_at, p.role, p.full_name FROM users u LEFT JOIN user_profiles p ON u.username = p.username").fetchall()
    conn.close()
    
    users_list = [dict(row) for row in rows]
    return jsonify({"users": users_list})

@app.route('/admin/user/<username>/role', methods=['POST'])
@require_role("admin")
def set_user_role(user, username):
    data = request.json
    new_role = data.get("role")
    
    if new_role not in ["user", "analyst", "admin"]:
        return jsonify({"message": "Invalid role"}), 400
    
    conn = get_db_connection()
    conn.execute("UPDATE user_profiles SET role = ?, updated_at = ? WHERE username = ?",
                 (new_role, datetime.now(UTC).isoformat(), username))
    conn.commit()
    conn.close()
    
    record_audit(user, "role_assigned", f"user:{username}", f"Role changed to {new_role}")
    return jsonify({"message": f"User role updated to {new_role}"})

@app.route('/admin/audit-log', methods=['GET'])
@require_role("admin")
def admin_audit_log(user):
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT 100").fetchall()
    conn.close()
    
    logs = [dict(row) for row in rows]
    return jsonify({"audit_log": logs})

@app.route('/admin/system-health', methods=['GET'])
@require_role("admin")
def system_health(user):
    metrics = get_metrics()
    
    return jsonify({
        "status": "healthy",
        "version": "2.0.0",
        "timestamp": datetime.now(UTC).isoformat(),
        "database": {
            "total_users": metrics["total_users"],
            "total_events": metrics["total_events"],
            "recent_activity": metrics["recent_days"],
        },
        "fraud_stats": {
            "total_scans": metrics["fraud_scans"],
            "high_risk_alerts": metrics["high_risk_alerts"],
        },
    })

# ============= RUN =============
if __name__ == '__main__':
    init_db()
    app.run(debug=True)
