# TWS Connection Troubleshooting Guide

## ❌ Error: "The remote computer refused the network connection"

This means TWS/Gateway either:
1. Isn't running
2. API isn't enabled
3. Wrong port number
4. Firewall is blocking the connection

---

## 🔧 Step-by-Step Fix

### Step 1: Verify TWS/Gateway is Running

**Check your taskbar** - you should see either:
- TWS (Trader Workstation) icon
- IB Gateway icon

If NOT running:
1. Launch TWS or IB Gateway
2. Login with paper trading credentials
3. Wait for it to fully load (can take 1-2 minutes)

---

### Step 2: Check API Settings in TWS/Gateway

#### For TWS (Trader Workstation):

1. Click `Edit` (top menu bar)
2. Click `Global Configuration`
3. In the left panel, expand `API`
4. Click `Settings`
5. Verify these settings:

```
✅ Enable ActiveX and Socket Clients
   Socket Port: 7497
   
✅ Allow connections from localhost only
   Trusted IP Addresses: 127.0.0.1

❌ Read-Only API (UNCHECKED)

✅ Create API message log file (optional)

✅ Include market data in API log file (optional)
```

6. Click `OK` or `Apply`
7. **IMPORTANT:** Restart TWS/Gateway completely

#### For IB Gateway:

1. Click `Configure` → `Settings`
2. Go to `API` → `Settings`
3. Same settings as above
4. Click `OK` and restart

---

### Step 3: Verify Port Number

The system is trying to connect to port **7497** (paper trading).

**Double-check:**
- Paper Trading = Port 7497
- Live Trading = Port 7496

Make sure your TWS shows port 7497 in the API settings.

---

### Step 4: Test Connection Manually

Create a file called `test_connection.py`:

```python
from ib_insync import IB
import time

print("Testing IBKR connection...")
print()

ib = IB()

try:
    print("Attempting to connect to 127.0.0.1:7497...")
    ib.connect('127.0.0.1', 7497, clientId=999)
    
    print("✅ CONNECTION SUCCESSFUL!")
    print(f"Connected to accounts: {ib.managedAccounts()}")
    
    time.sleep(2)
    ib.disconnect()
    print("Disconnected successfully")
    
except Exception as e:
    print(f"❌ CONNECTION FAILED!")
    print(f"Error: {e}")
    print()
    print("Troubleshooting steps:")
    print("1. Make sure TWS/Gateway is running")
    print("2. Check API is enabled in TWS settings")
    print("3. Verify port is 7497")
    print("4. Try restarting TWS/Gateway")
    
input("\nPress Enter to exit...")
```

Run it:
```cmd
python test_connection.py
```

---

### Step 5: Check Windows Firewall

Windows Firewall might be blocking the connection.

**Option A: Temporarily disable firewall to test**
1. Search "Windows Defender Firewall"
2. Click "Turn Windows Defender Firewall on or off"
3. Turn off for Private networks (temporarily)
4. Test connection
5. Turn firewall back on

**Option B: Add firewall rule**
1. Windows Firewall → Advanced Settings
2. Inbound Rules → New Rule
3. Port → TCP → 7497
4. Allow the connection
5. Apply to all profiles

---

### Step 6: Restart Everything

Sometimes you just need to restart:

1. **Close TWS/Gateway completely**
2. **Close your Python script**
3. **Wait 10 seconds**
4. **Start TWS/Gateway**
5. **Wait for it to fully load**
6. **Login to paper trading**
7. **Run your Python script again**

---

## 🎯 Visual Check - TWS Should Show:

When API is working, you should see in TWS:
- API settings show port 7497
- When you run the Python script, TWS may show a popup asking to accept the connection
- Bottom of TWS window may show "API connection active"

---

## 🔍 Common Mistakes

### ❌ Mistake 1: Wrong Port
- Make sure it's **7497** for paper trading
- NOT 7496 (that's for live trading)

### ❌ Mistake 2: Read-Only API is Checked
- This must be **UNCHECKED**
- Read-only API prevents trading

### ❌ Mistake 3: Not Restarting TWS
- After changing API settings, you MUST restart TWS
- Close it completely and reopen

### ❌ Mistake 4: Wrong Account Type
- Make sure you're logged into **Paper Trading**
- Live account won't work with port 7497

### ❌ Mistake 5: TWS Still Loading
- Wait for TWS to fully load before connecting
- Can take 1-2 minutes after login

---

## 📱 Quick Diagnostic Checklist

Run through this checklist:

- [ ] TWS/Gateway is open and running
- [ ] You are logged in (can see account info)
- [ ] Edit → Global Configuration → API → Settings shows:
  - [ ] "Enable ActiveX and Socket Clients" is checked
  - [ ] Socket Port is 7497
  - [ ] "Read-Only API" is UNCHECKED
- [ ] You restarted TWS after changing settings
- [ ] Windows Firewall allows the connection
- [ ] You're using paper trading account (not live)

---

## 💡 Alternative: Try IB Gateway Instead of TWS

IB Gateway is simpler and lighter than TWS:

1. Download IB Gateway from IBKR website
2. Install it
3. Login with paper trading credentials
4. Configure → Settings → API
5. Same settings as above (port 7497)
6. Click OK
7. Leave it running

---

## 🆘 Still Not Working?

If you've tried everything:

1. **Check IBKR System Status:**
   https://www.interactivebrokers.com/en/general/systemStatus.php

2. **Verify your paper trading account is active:**
   Login to Account Management → Check account status

3. **Try a different port temporarily:**
   Edit config.py and change port to 4001 or 4002
   Then change TWS settings to match

4. **Check TWS logs:**
   TWS creates logs in: `C:\Users\YourName\Jts\`
   Look for connection errors

---

## 📞 What Information to Provide

If still stuck, provide:
1. TWS or IB Gateway? Which version?
2. Paper trading or live account?
3. What port shows in TWS API settings?
4. Is "Enable ActiveX and Socket Clients" checked?
5. What happens when you run test_connection.py?
6. Any error messages in TWS?

---

**Most Common Solution:** Restart TWS completely after enabling API settings! 🔄
