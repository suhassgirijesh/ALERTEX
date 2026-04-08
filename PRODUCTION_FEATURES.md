# ALERTEX 2.0 - Production Features Documentation

## Overview
ALERTEX has been upgraded to a **production-grade banking intelligence platform** with enterprise features, role-based access control, comprehensive analytics, and admin capabilities.

---

## 🎯 Core Features

### 1. **Authentication & Authorization**
- ✅ JWT Token-based authentication (24-hour expiry)
- ✅ Secure password hashing (bcrypt)
- ✅ Role-based access control (RBAC)
  - **User**: Standard fraud detection, CLV analysis, recommendations
  - **Analyst**: Full analytics access, report generation
  - **Admin**: Complete system access, user management, audit logs

### 2. **Fraud Detection Engine**
- ✅ Real-time transaction risk assessment
- ✅ Multi-factor risk scoring:
  - Transaction amount analysis
  - Balance drop detection
  - Historical pattern comparison
- ✅ Risk severity classification (Low/Medium/High)
- ✅ Automated fraud alerts via email (Gmail SMTP)
- ✅ Complete fraud history tracking

### 3. **Customer Analytics**
- ✅ **CLV (Customer Lifetime Value)** calculation
- ✅ **Product Recommendations** based on age/income
- ✅ **Activity Insights** with trend analysis
- ✅ **7-day activity tracking** with metrics
- ✅ **Risk distribution** analysis (pie charts)

### 4. **User Management**
- ✅ User profiles with preferences
  - Theme selection (dark/light)
  - Notification settings
  - Department tracking
- ✅ Password change functionality
- ✅ Profile customization (name, phone, dept)
- ✅ Account creation audit trails

### 5. **Admin Dashboard**
- ✅ User management interface
- ✅ Role assignment functionality
- ✅ Complete audit log viewer
- ✅ System health monitoring
- ✅ Real-time metrics display

### 6. **Data Persistence**
- ✅ SQLite database with 6 tables:
  - `users` - User credentials
  - `user_profiles` - User preferences & roles
  - `history` - All action records
  - `reports` - Generated reports
  - `audit_log` - Admin action tracking
  - `notifications` - User notifications

### 7. **Batch Processing & Reports**
- ✅ CSV file upload for bulk fraud scanning
- ✅ Batch transaction analysis
- ✅ Fraud summary reports
- ✅ CSV export of history
- ✅ High-risk transaction flagging

---

## 📊 API Endpoints

### Public Endpoints
```
GET  /                           # Service status & metrics
```

### Authentication
```
POST /signup                      # Register new user
POST /login                       # Login, get JWT token
POST /update-password             # Change password
```

### User Profile (Private)
```
GET  /profile                     # Get user profile
PUT  /profile                     # Update profile info
```

### Core Features (Private)
```
POST /predict                     # Fraud detection
POST /clv                         # CLV analysis
POST /recommend                   # Product recommendations
GET  /metrics                     # User metrics
GET  /history                     # Action history
GET  /notifications               # User notifications
POST /notifications/<id>/read     # Mark notification as read
```

### Batch Processing (Private)
```
POST /batch-fraud                 # Bulk CSV fraud analysis
```

### Reporting (Private - Analyst+)
```
GET  /report/fraud-summary        # Fraud statistics report
GET  /report/export-csv           # Export history as CSV
```

### Admin Endpoints (Admin Only)
```
GET  /admin/users                 # List all users with roles
POST /admin/user/<user>/role      # Change user role
GET  /admin/audit-log             # Complete audit trail
GET  /admin/system-health         # System metrics & status
```

---

## 🔐 Role Hierarchy

| Role | Permissions |
|------|-------------|
| **User** | Fraud detection, CLV, Recommendations, Personal history |
| **Analyst** | User permissions + Report generation, CSV export |
| **Admin** | All permissions + User management, Audit logs, System config |

### Endpoint Examples:
```bash
# User can access:
GET /predict, /clv, /recommend, /metrics, /history

# Analyst can access:
User endpoints + /report/fraud-summary, /report/export-csv

# Admin can access:
All endpoints + /admin/users, /admin/audit-log, /admin/system-health
```

---

## 🎨 Frontend Features

### Pages & Tabs
1. **Login/Signup** - Hero cards with authentication
2. **Dashboard Overview** - 7-day activity trends & risk distribution
3. **Fraud Detection** - Real-time transaction analysis
4. **CLV Calculator** - Customer lifetime value estimation
5. **Recommendations** - Smart product suggestions
6. **Analytics** - Advanced insights & metrics
7. **Activity Log** - Complete history with filtering
8. **Settings** - User profile & preferences

### Admin Sections (Role-based)
- **User Management** - List users, assign roles
- **Audit Log** - View all admin actions
- **System Health** - Monitor platform metrics

### UI Features
- ✅ Glassmorphism design with dark theme
- ✅ Gradient accents (Indigo → Purple → Pink)
- ✅ Plotly dark-themed charts
- ✅ Responsive 2-4 column layouts
- ✅ Session-based state management
- ✅ Real-time backend synchronization

---

## 📐 Database Schema

### Users Table
```sql
CREATE TABLE users (
  username TEXT PRIMARY KEY,
  email TEXT NOT NULL UNIQUE,
  password TEXT NOT NULL,
  created_at TEXT NOT NULL
)
```

### User Profiles Table
```sql
CREATE TABLE user_profiles (
  username TEXT PRIMARY KEY,
  role TEXT DEFAULT 'user',
  full_name TEXT,
  department TEXT,
  phone TEXT,
  theme TEXT DEFAULT 'dark',
  notifications_enabled INTEGER DEFAULT 1,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
)
```

### History/Audit Table
```sql
CREATE TABLE history (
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
```

### Additional Tables
- `reports` - Generated reports storage
- `audit_log` - Admin action tracking
- `notifications` - User notification queue

---

## 🔒 Security Features

1. **Authentication**
   - bcrypt password hashing
   - JWT tokens with 24-hour expiry
   - Secure token verification

2. **Authorization**
   - Role-based access control
   - Endpoint-level permission checks
   - 403 Forbidden on unauthorized access

3. **Audit Trail**
   - All admin actions logged
   - User activity tracking
   - Fraud alert notifications

4. **Email Alerts**
   - High-risk transaction notifications
   - Gmail SMTP integration
   - Configurable alert thresholds

---

## 🚀 Running the Application

### Start Backend (Port 5000)
```bash
cd ALERTEX/BACKEND
python APP.py
```

### Start Frontend (Port 8501)
```bash
cd ALERTEX/FRONTEND
streamlit run app.py --server.port 8501
```

### Access Points
- **Frontend**: http://localhost:8501
- **Backend API**: http://localhost:5000
- **Health Check**: http://localhost:5000/

---

## 📋 Test Scenarios

### 1. User Signup & Login
```bash
POST /signup
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "SecurePass123"
}

POST /login
{
  "username": "john_doe",
  "password": "SecurePass123"
}
# Returns: token, username, email, role
```

### 2. Fraud Detection
```bash
POST /predict
Headers: Authorization: {token}
{
  "amount": 25000,
  "oldbalanceOrg": 30000,
  "newbalanceOrig": 5000
}
# Returns: risk_score, severity, alert_sent, reasons
```

### 3. Admin User Management
```bash
GET /admin/users
Headers: Authorization: {admin_token}
# Returns: List of all users with roles

POST /admin/user/john_doe/role
Headers: Authorization: {admin_token}
{
  "role": "analyst"
}
# Updates user role
```

### 4. Batch Fraud Analysis
```bash
POST /batch-fraud
Headers: Authorization: {token}
Files: upload transactions.csv
# Returns: List of flagged transactions with risk scores
```

---

## 📊 Sample Dashboard Metrics

| Metric | Example Value |
|--------|---------------|
| Total Users | 5 |
| Fraud Scans | 15 |
| High-Risk Alerts | 3 |
| CLV Requests | 8 |
| Recent Activity (7 days) | 25 events |

---

## 🎯 Production Checklist

- ✅ Database schema created and tested
- ✅ Authentication system implemented
- ✅ Role-based access control enforced
- ✅ Audit logging for all admin actions
- ✅ Email alert system configured
- ✅ Batch processing for bulk operations
- ✅ Report generation endpoints
- ✅ User profile management
- ✅ Admin dashboard
- ✅ Activity history tracking
- ✅ Notification system
- ✅ CSV export functionality

---

## 🔧 Configuration

### Backend (APP.py)
```python
SECRET_KEY = "ALERTEX_PROD_SECRET_KEY_CHANGE_ME_2026"
DB_PATH = Path(__file__).with_name("alertex_prod.db")
SENDER_EMAIL = "your-email@gmail.com"
SENDER_PASSWORD = "your-app-password"
```

### Frontend (app.py)
```python
BACKEND_URL = "http://localhost:5000"
st.set_page_config(...) # Streamlit config
```

---

## 📝 Notes for Deployment

1. **Change SECRET_KEY** in production
2. **Use env variables** for sensitive config
3. **Enable HTTPS** for production
4. **Set up proper logging**
5. **Configure database backups**
6. **Implement rate limiting**
7. **Add CORS sightly more restrictive settings**

---

## 📞 Support Colors & Icons

- **High Risk** 🔴 #EF4444 (Danger)
- **Medium Risk** 🟡 #F59E0B (Warning)
- **Low Risk** 🟢 #10B981 (Success)
- **Primary** 🟣 #6366F1 (Indigo)
- **Admin** 🔐 #EC4899 (Pink)

---

**Version**: 2.0.0  
**Last Updated**: April 2, 2026  
**Status**: Production Ready
