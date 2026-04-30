# Windows Installation Guide
# NASDAQ Automated Trading System

## 🪟 Quick Setup for Windows

### Method 1: Automated Setup (Recommended)

1. **Download all project files to a folder** (e.g., `C:\TradingSystem\`)

2. **Run the setup script:**
   - Double-click `setup.bat`
   - OR open Command Prompt and run:
     ```cmd
     cd C:\TradingSystem
     setup.bat
     ```

3. **Follow the prompts:**
   - Create virtual environment: `y` (recommended)
   - Install TA-Lib: `n` (optional, can skip)

4. **Done!** The script will install everything automatically.

---

### Method 2: Manual Installation

If the automated setup doesn't work, follow these steps:

#### Step 1: Install Python

1. Download Python 3.8+ from: https://www.python.org/downloads/
2. **IMPORTANT:** Check "Add Python to PATH" during installation
3. Verify installation:
   ```cmd
   python --version
   ```

#### Step 2: Create Virtual Environment (Optional but Recommended)

```cmd
cd C:\TradingSystem
python -m venv venv
venv\Scripts\activate
```

#### Step 3: Install Packages

```cmd
pip install --upgrade pip
pip install ib_insync==0.9.86
pip install pandas==2.0.3
pip install numpy==1.24.3
pip install vectorbt==0.26.1
pip install pytz==2023.3
pip install python-dateutil==2.8.2
pip install matplotlib==3.7.2
pip install plotly==5.16.1
```

#### Step 4: Optional - Install TA-Lib

TA-Lib is optional and can be skipped. If you want it:

1. Download the appropriate `.whl` file from:
   https://github.com/cgohlke/talib-build/releases
   
2. Example for Python 3.10 64-bit:
   `TA_Lib-0.4.28-cp310-cp310-win_amd64.whl`

3. Install it:
   ```cmd
   pip install TA_Lib-0.4.28-cp310-cp310-win_amd64.whl
   ```

---

## 🚀 Running the System on Windows

### Option 1: Use the Launcher (Easiest)

```cmd
python launcher.py
```

This gives you an interactive menu to:
- Start paper trading
- Run backtests
- Test the scanner
- View configuration

### Option 2: Direct Commands

```cmd
# Start paper trading
python main.py

# Run backtest
python backtest.py

# Test scanner
python scanner.py
```

---

## 🔧 Interactive Brokers Setup (Windows)

### Install TWS or IB Gateway

1. Download from: https://www.interactivebrokers.com/en/trading/tws.php
   - **TWS (Trader Workstation)**: Full trading platform
   - **IB Gateway**: Lightweight API gateway (recommended for automated trading)

2. Install and login with your IBKR account

### Configure API Settings

1. Open TWS or IB Gateway
2. Go to: `Edit` → `Global Configuration` → `API` → `Settings`
3. Configure:
   - ✅ Enable ActiveX and Socket Clients
   - Port: `7497` (Paper Trading) or `7496` (Live Trading)
   - ✅ Allow connections from localhost only
   - ❌ Read-Only API (uncheck this)
4. Click `OK` and restart TWS/Gateway

### Verify Connection

The system will connect to:
- **Paper Trading**: `127.0.0.1:7497`
- **Live Trading**: `127.0.0.1:7496`

---

## 📁 Windows File Locations

```
C:\TradingSystem\
│
├── venv\                  (Virtual environment - if created)
├── logs\                  (Log files will be created here)
├── data\                  (Data cache)
├── reports\               (Backtest reports)
│
├── main.py               (Main trading system)
├── launcher.py           (Interactive menu)
├── config.py             (Configuration)
├── scanner.py            (Market scanner)
├── strategies.py         (Trading strategies)
├── risk_manager.py       (Risk management)
├── order_manager.py      (Order execution)
├── data_manager.py       (Data handling)
├── backtest.py           (Backtesting)
├── utils.py              (Utilities)
│
├── setup.bat             (Windows setup script)
├── requirements.txt      (Python packages)
├── README.md             (Full documentation)
├── QUICK_REFERENCE.md    (Quick guide)
└── WINDOWS_INSTALL.md    (This file)
```

---

## 🎮 Using Command Prompt

### Open Command Prompt in Project Folder

**Method 1:**
1. Open File Explorer
2. Navigate to `C:\TradingSystem`
3. Type `cmd` in the address bar
4. Press Enter

**Method 2:**
1. Press `Win + R`
2. Type `cmd`
3. Press Enter
4. Navigate: `cd C:\TradingSystem`

### Activate Virtual Environment

If you created a virtual environment:

```cmd
venv\Scripts\activate
```

You'll see `(venv)` at the start of your command prompt.

---

## 📊 Viewing Logs on Windows

### Real-time Log Monitoring

**PowerShell** (recommended):
```powershell
Get-Content trading_system.log -Wait -Tail 30
```

**Command Prompt** (alternative):
```cmd
type trading_system.log
```

**Notepad:**
```cmd
notepad trading_system.log
```

---

## ⚠️ Common Windows Issues & Solutions

### Issue 1: "Python is not recognized"

**Solution:**
- Reinstall Python and check "Add Python to PATH"
- OR manually add Python to PATH:
  1. Search "Environment Variables" in Windows
  2. Edit System PATH
  3. Add: `C:\Users\YourName\AppData\Local\Programs\Python\Python310`

### Issue 2: "pip is not recognized"

**Solution:**
```cmd
python -m pip install --upgrade pip
```

### Issue 3: Package installation fails

**Solution:**
```cmd
# Upgrade pip first
python -m pip install --upgrade pip

# Try installing with --user flag
pip install --user ib_insync pandas numpy
```

### Issue 4: TA-Lib won't install

**Solution:**
- TA-Lib is optional - the system works without it
- For manual installation, use pre-built wheels from:
  https://github.com/cgohlke/talib-build/releases

### Issue 5: "Access Denied" errors

**Solution:**
- Run Command Prompt as Administrator
- OR use `--user` flag: `pip install --user package_name`

### Issue 6: TWS won't connect

**Solution:**
1. Verify TWS/Gateway is running
2. Check port is correct (7497 for paper)
3. Disable Windows Firewall temporarily to test
4. Verify API settings are correct in TWS

---

## 🔐 Windows Firewall

If Windows Firewall blocks the connection:

1. Open Windows Firewall settings
2. Click "Allow an app through firewall"
3. Add `python.exe` to allowed apps
4. Allow for Private networks

---

## 📝 Quick Start Checklist (Windows)

- [ ] Python 3.8+ installed (with PATH)
- [ ] Run `setup.bat` (or manual installation)
- [ ] TWS/IB Gateway installed
- [ ] API enabled in TWS (port 7497)
- [ ] Virtual environment created (optional)
- [ ] All packages installed successfully
- [ ] Reviewed `config.py` settings
- [ ] Read `README.md` documentation

---

## 🎯 Running Your First Test

1. **Start TWS/Gateway** (paper trading, port 7497)

2. **Open Command Prompt** in project folder

3. **Activate virtual environment** (if created):
   ```cmd
   venv\Scripts\activate
   ```

4. **Test the scanner:**
   ```cmd
   python scanner.py
   ```
   
5. **Run a backtest:**
   ```cmd
   python backtest.py
   ```

6. **Start the trading system:**
   ```cmd
   python main.py
   ```

---

## 💡 Pro Tips for Windows Users

1. **Use PowerShell** instead of Command Prompt for better features
2. **Create a desktop shortcut** to launcher.py
3. **Use Windows Task Scheduler** to auto-start TWS and the system
4. **Pin Command Prompt** to taskbar for quick access
5. **Use VS Code** or PyCharm for editing Python files
6. **Keep logs folder** open in File Explorer to monitor activity

---

## 🆘 Getting Help

If you encounter issues:

1. Check logs: `trading_system.log`
2. Review error messages carefully
3. Verify TWS/Gateway is running
4. Check IBKR account has proper permissions
5. Ensure market data subscription is active
6. Test with paper trading first

---

## 📚 Additional Resources

- **IBKR TWS Download**: https://www.interactivebrokers.com/en/trading/tws.php
- **IBKR API Docs**: https://interactivebrokers.github.io/tws-api/
- **Python on Windows**: https://docs.python.org/3/using/windows.html
- **ib_insync Docs**: https://ib-insync.readthedocs.io/

---

**You're all set! Start with paper trading and test thoroughly before going live.** 📊

Good luck! 🚀
