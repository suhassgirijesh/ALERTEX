from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_bcrypt import Bcrypt
import jwt
from datetime import datetime, timedelta, UTC
import json
import sqlite3
from pathlib import Path
import smtplib
from email.mime.text import MIMEText

app = Flask(__name__)
CORS(app)

bcrypt = Bcrypt(app)

# ---------------- CONFIG ----------------
SECRET_KEY = "ALERTEX_SUPER_SECRET_KEY_CHANGE_ME_2026"
DB_PATH = Path(__file__).with_name("alvertex.db")

SENDER_EMAIL = "chithrapandi9686@gmail.com"
SENDER_PASSWORD = "xexw zxel dawh vnlg"


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            email TEXT NOT NULL,
            password TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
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
        """
    )
    conn.commit()
    conn.close()


def record_history(username, action, title, details, payload=None, result=None, risk_score=None):
    conn = get_db_connection()
    conn.execute(
        """
        INSERT INTO history (username, action, title, details, payload, result, risk_score, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            username,
            action,
            title,
            details,
            json.dumps(payload or {}, ensure_ascii=True),
            json.dumps(result or {}, ensure_ascii=True),
            risk_score,
            datetime.now(UTC).isoformat(),
        ),
    )
    conn.commit()
    conn.close()


def get_user(username):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return row


def get_history(username=None, limit=25):
    conn = get_db_connection()
    if username:
        rows = conn.execute(
            "SELECT * FROM history WHERE username = ? ORDER BY id DESC LIMIT ?",
            (username, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM history ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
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
    fraud_scans = conn.execute(f"SELECT COUNT(*) AS count FROM history {user_filter + (' AND' if user_filter else ' WHERE')} action = 'fraud'", params).fetchone()["count"] if True else 0
    clv_requests = conn.execute(f"SELECT COUNT(*) AS count FROM history {user_filter + (' AND' if user_filter else ' WHERE')} action = 'clv'", params).fetchone()["count"] if True else 0
    recommendation_requests = conn.execute(f"SELECT COUNT(*) AS count FROM history {user_filter + (' AND' if user_filter else ' WHERE')} action = 'recommend'", params).fetchone()["count"] if True else 0
    high_risk_alerts = conn.execute(f"SELECT COUNT(*) AS count FROM history {user_filter + (' AND' if user_filter else ' WHERE')} action = 'fraud' AND risk_score >= 70", params).fetchone()["count"] if True else 0
    recent_days = conn.execute(
        f"SELECT COUNT(*) AS count FROM history {user_filter + (' AND' if user_filter else ' WHERE')} created_at >= datetime('now', '-7 days')",
        params,
    ).fetchone()["count"]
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


init_db()

# ---------------- EMAIL FUNCTION ----------------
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

# ---------------- JWT TOKEN ----------------
def generate_token(username):
    return jwt.encode({
        "user": username,
        "exp": datetime.now(UTC) + timedelta(hours=1)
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

# ---------------- INIT ROUTES ----------------

@app.route('/', methods=['GET'])
def index():
    return jsonify({
        "status": "running",
        "message": "Backend is active",
        "metrics": get_metrics(),
    })


@app.route('/metrics', methods=['GET'])
def metrics():
    token = request.headers.get("Authorization")
    user = verify_token(token) if token else None
    if token and not user:
        return jsonify({"message": "Unauthorized"}), 401
    return jsonify(get_metrics(user))


@app.route('/history', methods=['GET'])
def history():
    token = request.headers.get("Authorization")
    user = verify_token(token)
    if not user:
        return jsonify({"message": "Unauthorized"}), 401

    limit = int(request.args.get("limit", 50))
    rows = get_history(user, limit)
    items = []
    for row in rows:
        items.append({
            "id": row["id"],
            "username": row["username"],
            "action": row["action"],
            "title": row["title"],
            "details": row["details"],
            "payload": json.loads(row["payload"]),
            "result": json.loads(row["result"]),
            "risk_score": row["risk_score"],
            "created_at": row["created_at"],
        })
    return jsonify({"history": items})

# ---------------- AUTH ROUTES ----------------

@app.route('/signup', methods=['POST'])
def signup():
    data = request.json

    username = data.get("username")
    password = data.get("password")
    email = data.get("email")

    if get_user(username):
        return jsonify({"message": "User already exists"}), 400

    hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
    conn = get_db_connection()
    conn.execute(
        "INSERT INTO users (username, email, password, created_at) VALUES (?, ?, ?, ?)",
        (username, email, hashed_pw, datetime.now(UTC).isoformat()),
    )
    conn.commit()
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

    if bcrypt.check_password_hash(user_row["password"], password):
        token = generate_token(username)
        return jsonify({
            "token": token,
            "username": username,
            "email": user_row["email"],
        })
    else:
        return jsonify({"message": "Invalid password"}), 401

# ---------------- FRAUD DETECTION ----------------

@app.route('/predict', methods=['POST'])
def predict():
    token = request.headers.get("Authorization")

    user = verify_token(token)
    if not user:
        return jsonify({"message": "Unauthorized"}), 401

    data = request.json

    amount = data.get("amount", 0)
    oldbalanceOrg = data.get("oldbalanceOrg", 0)
    newbalanceOrig = data.get("newbalanceOrig", 0)

    user_row = get_user(user)
    user_email = user_row["email"] if user_row else ""

    # ---------------- RISK LOGIC ----------------
    balance_drop = max(oldbalanceOrg - newbalanceOrig, 0)
    risk_score = min((amount / 18000) * 0.7 + (balance_drop / max(oldbalanceOrg + 1, 1)) * 0.4 * 100, 1.0)
    risk_percent = round(risk_score * 100, 2)

    prediction = 1 if risk_score > 0.7 else 0

    # ---------------- AI EXPLANATION ----------------
    reasons = []

    if amount > 10000:
        reasons.append("High transaction amount")

    if newbalanceOrig < oldbalanceOrg:
        reasons.append("Sudden balance drop detected")

    if not reasons:
        reasons.append("Normal transaction pattern")

    severity = "Low"
    if risk_percent >= 70:
        severity = "High"
    elif risk_percent >= 30:
        severity = "Medium"

    # ---------------- EMAIL ALERT ----------------
    if prediction == 1:
        send_fraud_alert(user_email, risk_percent)

    result = {
        "prediction": prediction,
        "risk_score": risk_percent,
        "severity": severity,
        "reasons": reasons,
        "alert_sent": bool(prediction == 1),
        "summary": f"{severity} risk transaction" if prediction else "Transaction looks normal",
    }

    record_history(
        user,
        "fraud",
        f"{severity} fraud scan",
        f"Transaction assessed at {risk_percent}% risk",
        payload={
            "amount": amount,
            "oldbalanceOrg": oldbalanceOrg,
            "newbalanceOrig": newbalanceOrig,
        },
        result=result,
        risk_score=risk_percent,
    )

    return jsonify(result)

# ---------------- CLV ----------------

@app.route('/clv', methods=['POST'])
def clv():
    token = request.headers.get("Authorization")

    user = verify_token(token)
    if not user:
        return jsonify({"message": "Unauthorized"}), 401

    data = request.json
    income = data.get("income", 0)
    transactions = data.get("transactions", 0)

    clv_value = income * transactions * 0.1

    result = {
        "clv": round(clv_value, 2),
        "band": "High" if clv_value >= 100000 else "Medium" if clv_value >= 25000 else "Starter",
        "summary": "Estimated customer lifetime value",
    }

    record_history(
        user,
        "clv",
        "CLV prediction",
        f"CLV estimated at {result['clv']}",
        payload={"income": income, "transactions": transactions},
        result=result,
        risk_score=None,
    )

    return jsonify(result)

# ---------------- RECOMMENDATION ----------------

@app.route('/recommend', methods=['POST'])
def recommend():
    token = request.headers.get("Authorization")

    user = verify_token(token)
    if not user:
        return jsonify({"message": "Unauthorized"}), 401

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

    record_history(
        user,
        "recommend",
        "Product recommendation",
        f"Recommended {product}",
        payload={"age": age, "salary": salary},
        result=result,
        risk_score=None,
    )

    return jsonify(result)

# ---------------- RUN ----------------

if __name__ == '__main__':
    app.run(debug=True)