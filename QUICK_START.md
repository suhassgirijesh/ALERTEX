# ALERTEX 2.0 - Quick Start Guide

## Getting Started

### 1. Start Services
```bash
# Terminal 1: Backend
cd ALERTEX/BACKEND
python APP.py

# Terminal 2: Frontend
cd ALERTEX/FRONTEND
streamlit run app.py --server.port 8501
```

### 2. Open Application
Navigate to: **http://localhost:8501**

---

## 🔐 Demo Accounts

### Regular User
- **Username**: `user1`
- **Password**: `user123`
- **Role**: User
- **Access**: Fraud detection, CLV, recommendations, personal history

### Analyst Account
- **Username**: `analyst1`
- **Password**: `analyst123`
- **Role**: Analyst
- **Access**: All user features + report generation, CSV export

### Admin Account
- **Username**: `admin1`
- **Password**: `admin123`
- **Role**: Admin
- **Access**: Everything + user management, audit logs, system health

---

## 📋 Dashboard Walkthrough

### Login Page
1. Click "Login" tab
2. Enter username and password
3. Click "Login" button
4. Redirected to main dashboard

OR

1. Click "Sign Up" tab
2. Create new account with username, email, password
3. Login with new credentials

### Dashboard Tabs

#### 🎯 Overview
- 7-day activity trend chart
- Risk distribution pie chart (Low/Medium/High)
- Quick metrics at top

#### 🚨 Fraud Detection
- Enter transaction details:
  - Transaction Amount
  - Current Balance
  - New Balance
- Click "Analyze Transaction"
- View:
  - Risk Score %
  - Severity Level
  - Risk Factors
  - Email alert status

#### 💰 Customer Lifetime Value
- Enter customer data:
  - Annual Income
  - Monthly Transactions
- Click "Calculate CLV"
- View:
  - Estimated lifetime value ($)
  - Customer segment (Starter/Medium/High)

#### 📦 Product Recommendation
- Enter customer details:
  - Customer Age
  - Annual Salary
- Click "Get Recommendation"
- Receive product suggestion with reasoning

#### 📊 Analytics & Insights
- View summary statistics:
  - Total fraud scans
  - Average risk score
  - CLV request count
  - Recommendation count

#### 📝 Activity Log
- See all your recent actions
- View fraud scans, CLV requests, recommendations
- Filter by action type
- See risk scores and timestamps

#### ⚙️ Settings
- **User Profile Section**:
  - View username, email, role, theme
  - Update full name, department, phone
  
- **Password Section**:
  - Change password securely
  - Requires current password verification

- **Logout**:
  - Safely end session

---

## 🔐 Admin Features (Admin Role Only)

### Access Admin Panel
- Login as admin user
- Scroll down on dashboard
- See "🔐 Admin Panel" section

### User Management
1. Click "👥 User Management" in admin panel
2. View all users and their roles
3. Select user from dropdown
4. Choose new role (user/analyst/admin)
5. Click "Update Role"

### Audit Log Viewer
1. Click "📋 Audit Log" in admin panel
2. See all admin actions and their timestamps
3. Review user signups, logins, password changes
4. Track role assignments and updates

### System Health
1. Click "📊 System Health" in admin panel
2. View system status: "healthy"
3. Check version: 2.0.0
4. Monitor metrics:
   - Total users
   - Total events
   - Activity (7-day)
   - Fraud scans
   - High-risk alerts

---

## 🔌 API Usage (For Developer Integration)

### Authenticate First
```bash
curl -X POST http://localhost:5000/login \
  -H "Content-Type: application/json" \
  -d '{"username":"user1","password":"user123"}'

# Response:
# {
#   "token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
#   "username": "user1",
#   "email": "user1@example.com",
#   "role": "user"
# }
```

### Use Token in Headers
```bash
curl -H "Authorization: eyJ0eXAiOiJKV1QiLCJhbGc..."
```

### Fraud Detection API
```bash
curl -X POST http://localhost:5000/predict \
  -H "Authorization: YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 50000,
    "oldbalanceOrg": 100000,
    "newbalanceOrig": 50000
  }'
```

### CLV API
```bash
curl -X POST http://localhost:5000/clv \
  -H "Authorization: YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "income": 75000,
    "transactions": 24
  }'
```

### Get User Metrics
```bash
curl -H "Authorization: YOUR_TOKEN" http://localhost:5000/metrics
```

### Admin: List All Users
```bash
curl -H "Authorization: ADMIN_TOKEN" \
  http://localhost:5000/admin/users
```

### Admin: Change User Role
```bash
curl -X POST http://localhost:5000/admin/user/user1/role \
  -H "Authorization: ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role":"analyst"}'
```

---

## 🎨 UI Theme Features

### Dark Mode (Default)
- Glassmorphism design
- Dark background with transparent cards
- Gradient accent colors
- Low-light friendly

### Color Scheme
- **Primary**: Indigo (#6366F1)
- **Secondary**: Purple (#8B5CF6)
- **Accent**: Pink (#EC4899)
- **Success**: Green (#10B981)
- **Warning**: Amber (#F59E0B)
- **Danger**: Red (#EF4444)

### Customization
In Settings > User Profile:
- Change theme preference
- Toggle notifications
- Update personal info

---

## 📊 Sample Data to Try

### Test Fraud Detection
```
High Risk (>70%):
- Amount: $50,000
- Old Balance: $10,000
- New Balance: $1,000

Medium Risk (30-70%):
- Amount: $15,000
- Old Balance: $50,000
- New Balance: $35,000

Low Risk (<30%):
- Amount: $1,000
- Old Balance: $100,000
- New Balance: $99,000
```

### Test CLV
```
High CLV (>$100k):
- Income: $150,000
- Transactions: 60

Medium CLV ($25k-$100k):
- Income: $60,000
- Transactions: 24

Low CLV (<$25k):
- Income: $30,000
- Transactions: 12
```

### Test Recommendations
```
Student Card (Age <25):
- Age: 22
- Salary: $0

Premium Card (High Income):
- Age: 35
- Salary: $120,000

Savings Account (Standard):
- Age: 45
- Salary: $55,000
```

---

## 🔒 Security Tips

1. **Never share your token**: It's valid for 24 hours
2. **Change default passwords**: Update demo accounts
3. **Use HTTPS in production**: Not in localhost
4. **Keep SECRET_KEY secret**: Change in production
5. **Review audit logs**: Check for suspicious activity
6. **Logout before leaving**: Session ends on logout
7. **Enable 2FA**: (Coming in future versions)

---

## 🐛 Troubleshooting

### Backend not starting
```bash
# Check if port 5000 is in use
netstat -ano | findstr :5000

# Kill process
taskkill /PID <PID> /F

# Restart backend
python APP.py
```

### Frontend not connecting
- Verify backend is running: `http://localhost:5000`
- Check firewall settings
- Ensure correct port (8501)

### Login failed
- Verify username exists
- Check password is correct
- Ensure backend is running
- Look for database errors in backend logs

### Emails not sending
- Verify Gmail account and app password
- Check firewall allows SMTP
- Review sender email configuration

---

## 📈 Next Steps

1. ✅ Create user accounts
2. ✅ Run fraud detection tests
3. ✅ Explore CLV and recommendations
4. ✅ Check activity logs
5. ✅ (Admin) Manage users and roles
6. ✅ Export data as CSV
7. ✅ Generate reports

---

## 📞 Feature Status

| Feature | Status | Notes |
|---------|--------|-------|
| Authentication | ✅ Ready | JWT, bcrypt |
| Fraud Detection | ✅ Ready | Real-time scoring |
| CLV Analysis | ✅ Ready | Lifetime value calc |
| Recommendations | ✅ Ready | Smart suggestions |
| Role Management | ✅ Ready | 3-level hierarchy |
| Audit Logging | ✅ Ready | Complete trail |
| User Profiles | ✅ Ready | Customizable |
| Analytics | ✅ Ready | Charts & metrics |
| Email Alerts | ✅ Ready | SMTP configured |
| Batch Upload | ✅ Ready | CSV support |
| CSV Export | ✅ Ready | History export |
| Admin Dashboard | ✅ Ready | Full system view |

---

**Version**: 2.0.0  
**Status**: Production Ready  
**Last Updated**: April 2, 2026

---

## 🎓 For Final Year Project

This implementation demonstrates:
- ✅ Full-stack web application
- ✅ RESTful API design
- ✅ Role-based access control
- ✅ Database design and persistence
- ✅ Authentication & authorization
- ✅ Responsive UI design
- ✅ Real-time data processing
- ✅ Audit trail & compliance
- ✅ Email notifications
- ✅ Batch processing

Perfect for portfolio and interviews!
