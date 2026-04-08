# Frontend Integration Guide - Option 2 Features

## Overview
The backend is **100% complete** with all Option 2 features implemented and tested. Now the frontend needs UI updates to display and interact with these new features.

---

## 1. New UI Pages/Sections Required

### 1.1 Enhanced Analysis Tab (New)
**Location:** Main dashboard, next to "Regular Analysis"

**What it should show:**
```
┌─────────────────────────────────────────────────┐
│ ENHANCED FRAUD ANALYSIS                         │
├─────────────────────────────────────────────────┤
│ Risk Score: 52.83%        │ Severity: MEDIUM    │
├─────────────────────────────────────────────────┤
│ Risk Score Breakdown:                           │
│ • Base Amount:      15%    ████░░░░░░          │
│ • Velocity Check:   10%    ██░░░░░░░░          │
│ • Location Change:  30%    ██████░░░░          │
│ • Amount Anomaly:    5%    █░░░░░░░░░          │
│ • Time Anomaly:      0%    ░░░░░░░░░░          │
│ • Daily Limit:      22%    ████░░░░░░          │
├─────────────────────────────────────────────────┤
│ Detected Issues:                                │
│ ✓ Location anomaly (UK transaction, was in US) │
│ ✓ Approaching daily limit ($8.5k of $10k used)│
│ ○ Unusual transaction time                      │
└─────────────────────────────────────────────────┘
```

**API Endpoint:**
```
POST /predict-enhanced
{
  "amount": 5000,
  "oldbalanceOrg": 50000,
  "newbalanceOrig": 45000,
  "country": "GB"
}
```

---

### 1.2 Settings > Transaction Limits (New)
**Location:** Settings > Account Settings > Limits

**What it should show:**
```
┌─────────────────────────────────────────────────┐
│ TRANSACTION LIMITS                              │
├─────────────────────────────────────────────────┤
│ Daily Limit:                                    │
│ [__________________] ▼  (Current: $10,000)     │
│                                                 │
│ Monthly Limit:                                  │
│ [__________________] ▼  (Current: $100,000)    │
│                                                 │
│ [Save Changes]                                  │
├─────────────────────────────────────────────────┤
│ Today's Usage:       $3,500 / $10,000          │
│ ███░░░░░░░░░░░░░░░░░░░░░░░░░░░░ (35%)        │
│                                                 │
│ Month's Usage:      $45,000 / $100,000        │
│ ███████░░░░░░░░░░░░░░░░░░░░░░░░░░░ (45%)    │
└─────────────────────────────────────────────────┘
```

**API Endpoints:**
```
POST /limit/set
{
  "daily_limit": 10000,
  "monthly_limit": 100000
}

GET /limit/get
(Returns current limits and usage)
```

---

### 1.3 Settings > Merchant Whitelist (New)
**Location:** Settings > Account Settings > Trusted Merchants

**What it should show:**
```
┌─────────────────────────────────────────────────┐
│ TRUSTED MERCHANTS                               │
├─────────────────────────────────────────────────┤
│ [+ Add New Merchant]                            │
├─────────────────────────────────────────────────┤
│ Merchant         │ Added       │ Action         │
├──────────────────├─────────────┼────────────────┤
│ Amazon Inc       │ Jan 15      │ [Remove]      │
│ PayPal           │ Jan 15      │ [Remove]      │
│ Stripe Inc       │ Jan 14      │ [Remove]      │
└─────────────────────────────────────────────────┘

Add New Merchant Modal:
┌─────────────────────────────────────┐
│ Add Trusted Merchant                │
├─────────────────────────────────────┤
│ Merchant ID:  [________________ ]   │
│ Merchant Name: [________________ ]  │
│                                     │
│  [Cancel]  [Add Merchant]           │
└─────────────────────────────────────┘
```

**API Endpoints:**
```
POST /merchant/whitelist
{
  "merchant_id": "amzn_123",
  "name": "Amazon Inc"
}

GET /merchant/whitelist
(Returns all whitelisted merchants)

DELETE /merchant/whitelist/<merchant_id>
(Removes merchant)
```

---

## 2. Updates to Existing Pages

### 2.1 Transaction Report/History
Add new column to transaction list:
```
Transaction ID | Amount | Date | Status | RISK SCORE
─────────────────────────────────────────────────
TX-001        | $2,000 | 1/15 | ✓ OK   | 4% (Low)
TX-002        | $8,000 | 1/15 | ✓ OK   | 22% (Low)
TX-003        | $5,000 | 1/15 | ⚠ WARN | 52% (Med)
TX-004        | $15,000| 1/15 | ✗ BLOCK| 86% (Crit)
```

**Implementation:**
- Call `/predict-enhanced` for each transaction
- Color-code severity: Green (Low), Yellow (Med), Red (High/Crit)
- Show tooltip with risk breakdown on hover

### 2.2 Dashboard Cards
Add new summary card:
```
┌─────────────────────┐
│ Today's Activity    │
├─────────────────────┤
│ Transactions: 5     │
│ Spending: $3.5k     │
│ Limit: $10k         │
│ Alerts: 1 (MEDIUM)  │
│ Avg Risk: 22%       │
└─────────────────────┘
```

---

## 3. Database/Storage Requirements

### Local Storage (if using React)
```javascript
// User settings
localStorage.setItem('tranactionLimits', JSON.stringify({
  daily_limit: 10000,
  monthly_limit: 100000,
  daily_usage: 3500
}));

// Whitelist cache
localStorage.setItem('merchantWhitelist', JSON.stringify([
  { merchant_id: 'amzn_123', name: 'Amazon Inc' },
  { merchant_id: 'pay_456', name: 'PayPal' }
]));

// Enhanced risk scores (for history)
localStorage.setItem('transactionRisks', JSON.stringify([
  { tx_id: 'TX-001', risk_score: 4.13, severity: 'Low' },
  { tx_id: 'TX-002', risk_score: 52.83, severity: 'Medium' }
]));
```

---

## 4. Implementation Steps (Priority Order)

### Phase 1: Core Features (1-2 hours)
- [ ] 1. Add "Enhanced Analysis" tab to dashboard
  - Call `/predict-enhanced` endpoint
  - Parse and display risk breakdown
  - Show severity badge (Low/Med/High/Crit)

- [ ] 2. Add "Transaction Limits" section in Settings
  - GET `/limit/get` on page load
  - POST `/limit/set` on save
  - Display usage bars (daily & monthly)

- [ ] 3. Update transaction history with risk scores
  - Call `/predict-enhanced` for each transaction
  - Display risk score and severity
  - Add color coding

### Phase 2: Merchant Features (30 mins)
- [ ] 4. Add "Trusted Merchants" section in Settings
  - GET `/merchant/whitelist` on load
  - POST `/merchant/whitelist` on add
  - DELETE `/merchant/whitelist/<id>` on remove

- [ ] 5. Add success/error notifications
  - Confirm limit updates
  - Confirm merchant additions
  - Show warning if limit exceeded

### Phase 3: Polish (30 mins)
- [ ] 6. Add hover tooltips explaining risk factors
- [ ] 7. Add historical trends/charts
- [ ] 8. Add export to CSV functionality
- [ ] 9. Handle error states gracefully

---

## 5. Code Snippets

### Frontend - Call Enhanced Detection
```javascript
// React example
const [riskScore, setRiskScore] = useState(null);

const checkFraud = async (amount, oldBalance, newBalance, country) => {
  try {
    const response = await fetch('http://localhost:5000/predict-enhanced', {
      method: 'POST',
      headers: {
        'Authorization': authToken,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        amount,
        oldbalanceOrg: oldBalance,
        newbalanceOrig: newBalance,
        country
      })
    });
    
    const data = await response.json();
    setRiskScore(data.risk_score);
    setRiskBreakdown(data.score_breakdown);
    setSeverity(data.severity);
    
  } catch (error) {
    console.error('Error checking fraud:', error);
  }
};
```

### Frontend - Load Transaction Limits
```javascript
const [limits, setLimits] = useState(null);

useEffect(() => {
  const getLimits = async () => {
    const response = await fetch('http://localhost:5000/limit/get', {
      headers: { 'Authorization': authToken }
    });
    const data = await response.json();
    setLimits(data);
  };
  
  getLimits();
}, [authToken]);

// Display
<div>
  Daily: {limits?.daily_usage} / {limits?.daily_limit}
  <ProgressBar percentage={(limits?.daily_usage / limits?.daily_limit) * 100} />
</div>
```

### Frontend - Manage Whitelist
```javascript
const addMerchant = async (merchantId, merchantName) => {
  const response = await fetch('http://localhost:5000/merchant/whitelist', {
    method: 'POST',
    headers: {
      'Authorization': authToken,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      merchant_id: merchantId,
      name: merchantName
    })
  });
  
  if (response.ok) {
    // Refresh merchant list
    refreshMerchantList();
  }
};

const removeMerchant = async (merchantId) => {
  await fetch(`http://localhost:5000/merchant/whitelist/${merchantId}`, {
    method: 'DELETE',
    headers: { 'Authorization': authToken }
  });
  
  // Refresh list
  refreshMerchantList();
};
```

---

## 6. Testing Checklist

- [ ] Enhanced Analysis tab loads without errors
- [ ] Risk scores display correctly for various transactions
- [ ] Score breakdown shows all 6 factors
- [ ] Severity badge colors match (Green/Yellow/Red)
- [ ] Transaction limits can be set and retrieved
- [ ] Daily usage bar updates correctly
- [ ] Merchants can be added to whitelist
- [ ] Merchants can be removed from whitelist
- [ ] Whitelist persists after page reload
- [ ] Error messages display for invalid inputs
- [ ] API token validation works
- [ ] All endpoints return expected data formats

---

## 7. Estimated Timeline

| Task | Estimated Time |
|------|-----------------|
| Enhanced Analysis tab | 1 hour |
| Transaction limits UI | 30 mins |
| Merchant whitelist UI | 30 mins |
| Risk score integration | 30 mins |
| Testing & debugging | 1 hour |
| **Total** | **3.5 hours** |

---

## 8. Troubleshooting

### Issue: CORS errors when calling backend
**Solution:** Ensure backend has CORS enabled:
```python
from flask_cors import CORS
app = Flask(__name__)
CORS(app)
```

### Issue: Token not being sent with requests
**Solution:** Ensure Authorization header is included:
```javascript
headers: {
  'Authorization': localStorage.getItem('authToken'),
  'Content-Type': 'application/json'
}
```

### Issue: Risk scores not updating
**Solution:** Call `/predict-enhanced` after each transaction, not just on page load

### Issue: Whitelist not persisting
**Solution:** Verify database is saving correctly - check browser DevTools Network tab

---

## 9. Additional Notes

- All new endpoints require authentication (Authorization header)
- Daily usage resets at midnight UTC
- Monthly usage resets on 1st of month UTC
- Risk scores are calculated in real-time, no caching
- Merchant whitelist is per-user (not shared)
- All timestamps are in ISO 8601 format (UTC)

---

## Next Steps

1. ✅ Backend is ready (skip to step 3)
2. (Backend implementation - DONE)
3. Start with Phase 1 implementation above
4. Test each feature as it's added
5. Deploy to production

**Current Status:** Backend ready, waiting for frontend integration  
**Priority:** High (main user-facing features depend on this)  
