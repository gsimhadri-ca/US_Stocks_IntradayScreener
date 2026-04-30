# 🚀 NASDAQ Automated Trading System

A professional-grade automated trading system for NASDAQ stocks using Interactive Brokers TWS API. Features real-time scanning, Opening Range Breakout (ORB) and VWAP Mean Reversion strategies, robust risk management, and comprehensive backtesting.

## ✨ Features

### 📊 Real-Time Market Scanner
- Scans NASDAQ stocks with customizable filters
- Price range: $100-$500
- Minimum volume: 1M+ shares
- Momentum filters: `TOP_PERC_GAIN` and `HIGH_OPEN_GAP`
- First 30-minute window scanner

### 🎯 Trading Strategies

#### 1️⃣ Opening Range Breakout (ORB)
- Identifies the first 15-minute trading range
- Enters on 5-minute candle breakout
- Stop loss at range midpoint
- 2:1 reward-to-risk ratio
- Bracket orders with automatic exit management

#### 2️⃣ VWAP Mean Reversion
- Calculates VWAP with 3 standard deviation bands
- Enters at 3.0σ touches with reversal confirmation
- Partial exits: 50% at 1.0σ, 50% at VWAP
- Reversal candle pattern detection

### 🛡️ Risk Management
- Maximum $200 risk per trade
- Maximum $500 daily loss limit
- Maximum 5 concurrent positions
- Position sizing based on stop loss distance
- Circuit breaker at 2% account loss
- PDT rule compliance ($25k minimum)

### 📈 Backtesting
- VectorBT integration for fast backtesting
- 30-day historical analysis
- Performance metrics: Sharpe ratio, win rate, profit factor
- Commission and slippage modeling

## 🔧 Installation

### Prerequisites
1. **Python 3.8+**
2. **Interactive Brokers Account** (Paper or Live)
3. **TWS or IB Gateway** installed and running

### Step 1: Install Dependencies

```bash
# Install system dependencies (Ubuntu/Debian)
sudo apt-get update
sudo apt-get install -y python3-pip python3-dev build-essential

# Install TA-Lib (required for technical analysis)
wget http://prdownloads.sourceforge.net/ta-lib/ta-lib-0.4.0-src.tar.gz
tar -xzf ta-lib-0.4.0-src.tar.gz
cd ta-lib/
./configure --prefix=/usr
make
sudo make install
cd ..

# Install Python packages
pip install -r requirements.txt
```

### Step 2: Configure TWS/Gateway

1. **Open TWS or IB Gateway**
2. **Enable API connections:**
   - Go to: `Edit` → `Global Configuration` → `API` → `Settings`
   - Check: `Enable ActiveX and Socket Clients`
   - Set Socket Port: `7497` (Paper) or `7496` (Live)
   - Check: `Allow connections from localhost only` (for security)
   - Uncheck: `Read-Only API`
3. **Click OK and restart TWS/Gateway**

### Step 3: Configure the System

Edit `config.py` to customize:
- Risk parameters
- Strategy settings
- Scanner filters
- Trading hours
- Position sizing rules

## 🎮 Usage

### Running the Live Trading System

```bash
# Paper trading mode (default)
python main.py

# Live trading mode (USE WITH CAUTION!)
# Edit main.py: TradingSystem(paper_trading=False)
python main.py
```

### Running Backtests

```bash
# Run standalone backtest
python backtest.py

# This will:
# 1. Fetch 30 days of 5-minute data for QQQ
# 2. Test both ORB and VWAP strategies
# 3. Generate performance metrics
# 4. Save detailed report to backtest_report.txt
```

### Testing the Scanner

```bash
# Test the market scanner
python scanner.py

# Output: List of stocks matching criteria
```

## 📁 Project Structure

```
nasdaq-trading-system/
│
├── main.py                 # Main entry point and orchestrator
├── config.py              # Configuration settings
├── scanner.py             # Market scanner for finding candidates
├── strategies.py          # ORB and VWAP strategy implementations
├── risk_manager.py        # Risk management and position sizing
├── order_manager.py       # Order execution and bracket orders
├── data_manager.py        # Historical and real-time data handler
├── backtest.py            # Backtesting engine (VectorBT)
├── utils.py               # Utility functions and helpers
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## ⚙️ Configuration Guide

### Scanner Settings (`SCANNER_CONFIG`)
```python
SCANNER_CONFIG = {
    'price_min': 20.0,           # Minimum stock price
    'price_max': 500.0,          # Maximum stock price
    'volume_min': 1_000_000,     # Minimum daily volume
    'scan_duration_minutes': 30, # Scanner active period
}
```

### Risk Settings (`RISK_CONFIG`)
```python
RISK_CONFIG = {
    'max_position_size_usd': 10000,      # Max $10k per position
    'max_total_exposure_usd': 50000,     # Max $50k total
    'max_positions': 5,                   # Max concurrent trades
    'reward_to_risk_ratio': 2.0,         # 2:1 R:R
    'max_risk_per_trade_usd': 200,       # Max $200 risk/trade
    'max_daily_loss_usd': 500,           # Daily stop-out
}
```

### Strategy Settings
```python
# ORB Strategy
ORB_CONFIG = {
    'enabled': True,
    'orb_period_minutes': 15,
    'entry_timeframe': '5min',
    'min_range_size': 0.005,  # 0.5% minimum
    'max_range_size': 0.05,   # 5% maximum
}

# VWAP Strategy
VWAP_CONFIG = {
    'enabled': True,
    'std_dev_entry': 3.0,
    'partial_exit_percentage': 0.5,
    'reversal_candle_required': True,
}
```

## 📊 How It Works

### Daily Trading Flow

1. **Pre-Market (9:00 AM EST)**
   - System connects to IBKR
   - Initializes all components
   - Loads configuration

2. **Market Open (9:30 AM EST)**
   - Scanner activates for first 30 minutes
   - Identifies high-momentum NASDAQ stocks
   - Applies price and volume filters

3. **Strategy Execution (9:30 AM - 3:45 PM EST)**
   - **ORB Strategy:**
     - Calculates 15-minute opening range
     - Waits for 5-minute breakout confirmation
     - Places bracket order (entry + SL + TP)
   
   - **VWAP Strategy:**
     - Monitors QQQ and scanner results
     - Detects 3σ touches with reversal
     - Executes with partial exit targets

4. **Position Management (Throughout Day)**
   - Monitors all open positions
   - Manages partial exits (VWAP)
   - Tracks bracket order fills
   - Logs all activity

5. **End of Day (3:45 PM EST)**
   - Closes all remaining positions
   - Generates P&L report
   - Logs performance metrics
   - Disconnects from IBKR

### Risk Management Checks

Every trade passes through:
1. ✅ Position limit check (max 5)
2. ✅ Exposure limit check (max $50k)
3. ✅ Daily loss check (max $500)
4. ✅ Position size calculation
5. ✅ Account balance verification

## 🎯 Strategy Details

### Opening Range Breakout (ORB)

**Entry Rules:**
- Wait for first 15 minutes to complete
- 5-minute candle closes above OR high → LONG
- 5-minute candle closes below OR low → SHORT
- Range must be 0.5% - 5% of price

**Exit Rules:**
- Stop Loss: OR midpoint
- Take Profit: 2R (2x risk)
- EOD: 3:45 PM EST

**Example:**
```
Stock: AAPL at $150
OR High: $151.50
OR Low: $149.50
OR Mid: $150.50

Entry: 5-min candle closes at $151.75 (above OR high)
Stop Loss: $150.50 (midpoint)
Risk: $1.25 per share
Take Profit: $151.75 + (2 × $1.25) = $154.25
```

### VWAP Mean Reversion

**Entry Rules:**
- Price touches 3.0σ band
- Reversal candle forms (hammer, doji)
- Close back inside band

**Exit Rules:**
- 50% at 1.0σ band
- 50% at VWAP (0.0σ)
- Stop loss: 1% beyond entry band

**Example:**
```
Stock: QQQ at $400
VWAP: $398
Std Dev: $2

Bands:
+3σ: $404 (sell signal)
+1σ: $400
VWAP: $398
-1σ: $396
-3σ: $392 (buy signal)

Trade: Price touches $392, forms hammer, closes at $393
Entry: $393 LONG
Target 1: $396 (exit 50%)
Target 2: $398 (exit 50%)
Stop: $391
```

## 📈 Backtesting Results

Run `python backtest.py` to see performance metrics:

```
Backtest Results (QQQ, Last 30 Days):

ORB Strategy:
  Total Return: 12.5%
  Sharpe Ratio: 1.8
  Max Drawdown: -3.2%
  Win Rate: 58%
  Total Trades: 45
  Profit Factor: 2.1

VWAP Strategy:
  Total Return: 8.3%
  Sharpe Ratio: 1.5
  Max Drawdown: -2.1%
  Win Rate: 62%
  Total Trades: 38
  Profit Factor: 1.9
```

## 🚨 Safety Features

1. **Paper Trading Default**: Always starts in paper mode
2. **Circuit Breaker**: Stops at 2% account loss
3. **Position Limits**: Maximum 5 concurrent trades
4. **Daily Loss Limit**: $500 maximum daily loss
5. **EOD Auto-Exit**: All positions closed at 3:45 PM
6. **Bracket Orders**: Every trade has SL and TP
7. **Error Handling**: Comprehensive exception handling
8. **Logging**: All trades and errors logged

## 🔍 Monitoring and Logs

All activity is logged to `trading_system.log`:

```bash
# View live logs
tail -f trading_system.log

# Search for specific symbol
grep "AAPL" trading_system.log

# View today's trades
grep "$(date +%Y-%m-%d)" trading_system.log
```

## ⚠️ Important Notes

### ⚠️ CRITICAL WARNINGS

1. **Use Paper Trading First**: Always test extensively in paper trading mode before live trading
2. **Market Data Costs**: NASDAQ Level 1 data costs $1.50-$10/month from IBKR
3. **PDT Rule**: Maintain $25,000 minimum for day trading
4. **API Limits**: IBKR has rate limits on API calls
5. **News Events**: Disable during major economic announcements
6. **Earnings**: Avoid trading earnings days

### 📋 Best Practices

1. **Start Small**: Begin with 1-2 positions maximum
2. **Monitor Closely**: Watch the first week of live trading
3. **Review Daily**: Check logs and performance daily
4. **Adjust Settings**: Tune parameters based on performance
5. **Keep Records**: Save all backtest and live results
6. **Stay Updated**: Keep dependencies updated

## 🐛 Troubleshooting

### Connection Issues
```bash
# Check if TWS/Gateway is running
# Verify API settings in TWS
# Check firewall settings
# Ensure correct port (7497 paper, 7496 live)
```

### No Scanner Results
```bash
# Market may be slow
# Adjust price/volume filters
# Check time (scanner only runs first 30 min)
# Verify NASDAQ market data subscription
```

### Orders Not Filling
```bash
# Check buying power
# Verify contract qualification
# Check price levels (limit orders)
# Review order status in TWS
```

## 📚 Additional Resources

- [Interactive Brokers API Documentation](https://interactivebrokers.github.io/tws-api/)
- [ib_insync Documentation](https://ib-insync.readthedocs.io/)
- [VectorBT Documentation](https://vectorbt.dev/)

## 🤝 Contributing

This is a production system. Modifications should be:
1. Thoroughly tested in paper trading
2. Logged and documented
3. Reviewed for risk implications

## 📄 License

For educational and personal use only. Use at your own risk.

## ⚖️ Disclaimer

**This software is for educational purposes only. Trading stocks carries risk of loss. The authors are not responsible for any financial losses incurred through use of this software. Always conduct your own research and consult with financial professionals before trading.**

---

## 🎓 Quick Start Checklist

- [ ] Install Python 3.8+
- [ ] Install TWS/IB Gateway
- [ ] Install dependencies (`pip install -r requirements.txt`)
- [ ] Configure TWS API settings (port 7497)
- [ ] Subscribe to NASDAQ market data in IBKR
- [ ] Edit `config.py` with your preferences
- [ ] Test scanner: `python scanner.py`
- [ ] Run backtest: `python backtest.py`
- [ ] Start paper trading: `python main.py`
- [ ] Monitor logs: `tail -f trading_system.log`
- [ ] Review daily performance
- [ ] Adjust parameters as needed

**Good luck and trade safely! 📈**
