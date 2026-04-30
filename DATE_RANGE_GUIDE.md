# 📅 How to Change Backtest Date Ranges

This guide shows you exactly where to change the date range for backtesting in each file.

---

## 🎯 Quick Answer

### **ultra_advanced_orb.py** ⭐ (EASIEST)

At the **top of the file**, find this section:

```python
# Configuration - CHANGE THESE TO TEST DIFFERENT PERIODS
BACKTEST_CONFIG = {
    'symbol': 'QQQ',           # Stock symbol to test
    'duration': '30 D',        # ← CHANGE THIS!
    'bar_size': '5 mins',
    'initial_capital': 100000
}
```

**Change `'duration'` to test different periods:**

| Duration String | Meaning |
|----------------|---------|
| `'30 D'` | 30 days (1 month) |
| `'60 D'` | 60 days (2 months) |
| `'90 D'` | 90 days (3 months) |
| `'6 M'` | 6 months |
| `'1 Y'` | 1 year |
| `'2 Y'` | 2 years |

**Examples:**
```python
'duration': '90 D',    # Test 3 months
'duration': '6 M',     # Test 6 months
'duration': '1 Y',     # Test 1 year
```

---

## 📁 File-by-File Guide

### **1. ultra_advanced_orb.py** (Recommended)

**Location:** Top of file (around line 350)

```python
BACKTEST_CONFIG = {
    'symbol': 'QQQ',
    'duration': '30 D',        # ← Change here
    'bar_size': '5 mins',
    'initial_capital': 100000
}
```

**To test 6 months:**
```python
'duration': '6 M',
```

---

### **2. improved_orb_strategy.py**

**Location:** Inside the `test_improved_strategy()` function (around line 375)

```python
bars = await ib.reqHistoricalDataAsync(
    contract=contract,
    endDateTime='',
    durationStr='30 D',        # ← Change here
    barSizeSetting='5 mins',
    whatToShow='TRADES',
    useRTH=True,
    formatDate=1
)
```

**To test 6 months:**
```python
durationStr='6 M',
```

---

### **3. simple_backtest.py**

**Location:** Top of file (around line 15)

```python
# Configuration
SYMBOL = 'QQQ'
DAYS_BACK = 30              # ← Change here (in days)
INITIAL_CAPITAL = 100000
```

**To test 90 days:**
```python
DAYS_BACK = 90
```

**Note:** This file uses days only, not the duration string format.

---

### **4. backtest.py** (Main backtest module)

**Location:** In `config.py` file (not backtest.py itself!)

**File:** `config.py`

**Location:** Around line 86

```python
BACKTEST_CONFIG = {
    'enabled': True,
    'start_date': '2024-12-21',  # ← Change start date
    'end_date': '2025-01-20',    # ← Change end date
    'initial_capital': 100000,
    'commission_per_share': 0.005,
    'slippage_pct': 0.001,
    'bar_size': '5 mins',
    'symbols': ['QQQ'],
}
```

**To test 6 months (July to December 2024):**
```python
'start_date': '2024-07-01',
'end_date': '2024-12-31',
```

---

## 🎯 Recommended Approach

### **Use ultra_advanced_orb.py** - It's the easiest!

Just change one line at the top:

```python
BACKTEST_CONFIG = {
    'symbol': 'QQQ',
    'duration': '90 D',  # ← Simply change this
    'bar_size': '5 mins',
    'initial_capital': 100000
}
```

Then run:
```cmd
python ultra_advanced_orb.py
```

---

## 📊 Understanding Duration Strings

IBKR accepts these duration formats:

### **Days:**
- `'1 D'` = 1 day
- `'30 D'` = 30 days
- `'60 D'` = 60 days
- `'90 D'` = 90 days

### **Weeks:**
- `'1 W'` = 1 week
- `'4 W'` = 4 weeks
- `'8 W'` = 8 weeks

### **Months:**
- `'1 M'` = 1 month
- `'3 M'` = 3 months
- `'6 M'` = 6 months

### **Years:**
- `'1 Y'` = 1 year
- `'2 Y'` = 2 years

---

## ⚠️ Important Limitations

### **1. IBKR Data Limits**

Different bar sizes have different maximum durations:

| Bar Size | Max Duration | Best For |
|----------|--------------|----------|
| 1 min | ~7 days | Very short-term |
| 5 mins | ~30-60 days | Intraday (recommended) |
| 15 mins | ~180 days | Intraday |
| 1 hour | ~1 year | Swing trading |
| 1 day | Several years | Long-term |

**For our 5-minute intraday strategy:**
- ✅ `'30 D'` - Works great
- ✅ `'60 D'` - Works well
- ⚠️ `'90 D'` - May hit limits
- ❌ `'1 Y'` - Too much data for 5-min bars

### **2. Market Closed Days**

The system only gets data for days when the market was open:
- Weekends are excluded
- Holidays are excluded
- `'30 D'` = ~21-22 actual trading days

### **3. Memory Considerations**

More data = more memory:
- 30 days of 5-min data = ~2,400 bars
- 90 days of 5-min data = ~7,200 bars
- 1 year of 5-min data = May be too much!

---

## 🔄 Quick Change Workflow

1. **Open the file** (e.g., `ultra_advanced_orb.py`)

2. **Find the configuration section:**
   ```python
   BACKTEST_CONFIG = {
       'duration': '30 D',  # ← This line
   }
   ```

3. **Change the duration:**
   ```python
   'duration': '90 D',  # Now testing 3 months
   ```

4. **Save the file**

5. **Run the backtest:**
   ```cmd
   python ultra_advanced_orb.py
   ```

6. **Check the output:**
   ```
   📅 Actual Date Range: 2024-10-20 to 2025-01-20
   📊 Total Trading Days: 63
   ```

---

## 💡 Pro Tips

### **Tip 1: Test Multiple Periods**

Test your strategy on different periods to ensure it's robust:

```python
# Test 1: Recent market (30 days)
'duration': '30 D',

# Test 2: Medium term (90 days)  
'duration': '90 D',

# Test 3: Including different market conditions
'duration': '6 M',
```

### **Tip 2: Match Bar Size to Duration**

For 5-minute bars:
- ✅ Best: 30-60 days
- ⚠️ Okay: 90 days
- ❌ Too much: 6+ months

### **Tip 3: Test Different Symbols**

Also change the symbol to test on different stocks:

```python
BACKTEST_CONFIG = {
    'symbol': 'SPY',    # Test on S&P 500
    'duration': '60 D',
    ...
}
```

---

## 📝 Example Configurations

### **Conservative (High Win Rate):**
```python
BACKTEST_CONFIG = {
    'symbol': 'QQQ',
    'duration': '30 D',      # Short period
    'bar_size': '5 mins',
    'initial_capital': 100000
}
```

### **Robust Testing:**
```python
BACKTEST_CONFIG = {
    'symbol': 'QQQ',
    'duration': '90 D',      # Longer period
    'bar_size': '5 mins',
    'initial_capital': 100000
}
```

### **Different Market:**
```python
BACKTEST_CONFIG = {
    'symbol': 'SPY',         # S&P 500 instead
    'duration': '60 D',
    'bar_size': '5 mins',
    'initial_capital': 100000
}
```

---

## 🎯 Summary

**Easiest Way:**
1. Edit `ultra_advanced_orb.py`
2. Change line ~350: `'duration': '90 D',`
3. Save and run

**That's it!** 🚀

The output will now show:
```
📅 Actual Date Range: [start] to [end]
📊 Total Trading Days: [number]
```

So you always know exactly what period you're testing!
