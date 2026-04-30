# NASDAQ Trading System - Quick Reference Guide

## 🚀 Quick Start (5 Minutes)

### 1. Install & Setup
```bash
bash setup.sh  # Run the setup script
```

### 2. Start TWS/Gateway
- Open TWS or IB Gateway
- Login to your paper trading account
- Verify API is enabled (port 7497)

### 3. Run the System
```bash
python3 launcher.py  # Interactive menu
# OR
python3 main.py      # Direct start
```

---

## ⌨️ Command Reference

### Main Commands
| Command | Description |
|---------|-------------|
| `python3 main.py` | Start trading system (paper trading) |
| `python3 backtest.py` | Run backtesting |
| `python3 scanner.py` | Test market scanner |
| `python3 launcher.py` | Interactive menu launcher |

### Viewing Logs
```bash
tail -f trading_system.log          # Live log monitoring
grep "ERROR" trading_system.log     # Find errors
grep "AAPL" trading_system.log      # Track specific symbol
```

---

## 🎯 Strategy Quick Reference

### Opening Range Breakout (ORB)
```
Entry:    5-min close > 15-min OR High (LONG)
          5-min close < 15-min OR Low (SHORT)
Stop:     OR Midpoint
Target:   2R (2x risk)
Time:     After 9:45 AM EST
Exit:     3:45 PM EST (EOD)
```

### VWAP Mean Reversion
```
Entry:    Touch 3.0σ + Reversal candle
Stop:     1% beyond entry band
Target 1: 1.0σ (exit 50%)
Target 2: VWAP (exit 50%)
Symbols:  QQQ + Scanner results
```

---

## ⚙️ Key Configuration Parameters

### Risk Settings (config.py)
```python
max_risk_per_trade_usd = 200    # Max $ risk per trade
max_daily_loss_usd = 500        # Daily stop-out
max_positions = 5                # Concurrent trades
reward_to_risk_ratio = 2.0      # R:R ratio
```

### Scanner Settings
```python
price_min = 100.0               # Min stock price
price_max = 500.0               # Max stock price
volume_min = 1_000_000          # Min daily volume
scan_duration_minutes = 30      # First 30 mins
```

---

## 📊 Reading the Logs

### Log Symbols
- 🚀 System startup
- 🔍 Scanner running
- 🎯 Trading signal detected
- ✅ Order placed successfully
- 📊 Position management
- ⚠️ Warning message
- ❌ Error occurred
- 🛑 System shutdown

### Example Log Entry
```
2025-01-20 10:15:23 - ORBStrategy - INFO - 🎯 AAPL ORB LONG signal at $150.50
2025-01-20 10:15:24 - OrderManager - INFO - ✅ Bracket order placed for AAPL
```

---

## 🛡️ Safety Checklist

Before Going Live:
- [ ] Tested in paper trading for 2+ weeks
- [ ] Reviewed all backtest results
- [ ] Understand all strategy rules
- [ ] Set appropriate risk limits
- [ ] Have $25,000+ account (PDT rule)
- [ ] Subscribed to market data
- [ ] Reviewed and understand all code
- [ ] Have stop-loss on every trade
- [ ] Know how to emergency stop system

Emergency Stop:
```
Ctrl+C in terminal
OR close TWS/Gateway
OR close all positions manually in TWS
```

---

## 🔧 Common Issues & Solutions

### "Cannot connect to IBKR"
✅ Solution:
- Verify TWS/Gateway is running
- Check API is enabled
- Confirm port 7497 (paper) or 7496 (live)
- Check firewall settings

### "No scanner results"
✅ Solution:
- Check market is open (9:30-4:00 PM EST)
- Scanner only runs first 30 minutes
- Adjust filters if too restrictive
- Verify market data subscription

### "Order not filled"
✅ Solution:
- Check buying power
- Review order status in TWS
- Verify price levels (limit orders)
- Check contract qualification

### "Position limit reached"
✅ Solution:
- Close existing positions
- Increase max_positions in config
- Check risk exposure limits

---

## 📈 Performance Monitoring

### Daily Checklist
1. Review overnight news
2. Check system logs for errors
3. Verify connection to IBKR
4. Monitor first scanner results
5. Track position entries/exits
6. Review EOD P&L report

### Weekly Review
1. Analyze win rate and R:R
2. Review largest winners/losers
3. Check strategy performance
4. Adjust parameters if needed
5. Review risk metrics
6. Update watchlist

---

## 📱 File Structure Quick View

```
nasdaq-trading-system/
├── main.py              ← Start here
├── launcher.py          ← Menu interface
├── config.py            ← All settings
├── scanner.py           ← Market scanner
├── strategies.py        ← ORB + VWAP
├── risk_manager.py      ← Risk control
├── order_manager.py     ← Trade execution
├── data_manager.py      ← Data handling
├── backtest.py          ← Backtesting
├── utils.py             ← Helpers
├── setup.sh             ← Installation
├── requirements.txt     ← Dependencies
├── README.md            ← Full docs
└── QUICK_REFERENCE.md   ← This file
```

---

## 🎓 Key Concepts

### Bracket Order
```
Entry Order  → Main order to enter position
Stop Loss    → Auto-exit if price goes against you
Take Profit  → Auto-exit at profit target
```

### Risk-Reward Ratio (2:1)
```
Risk:   $100 (entry to stop loss)
Reward: $200 (entry to take profit)
Ratio:  2:1 (2x reward for 1x risk)
```

### Position Sizing
```
Account:     $100,000
Risk/Trade:  $200 (0.2%)
Entry:       $100
Stop Loss:   $98
Risk/Share:  $2
Shares:      $200 ÷ $2 = 100 shares
```

---

## 📞 Getting Help

1. Read README.md for detailed documentation
2. Check logs for error messages
3. Review configuration settings
4. Test components individually
5. Start with paper trading
6. Reduce position sizes initially

---

## ⚡ Pro Tips

1. **Start Small**: Use 1-2 positions max initially
2. **Paper Trade**: Test for 2+ weeks minimum
3. **Review Logs**: Check daily for errors
4. **Monitor Closely**: Watch first week carefully
5. **Adjust Settings**: Tune based on performance
6. **Keep Records**: Save all results
7. **Stay Disciplined**: Follow your rules
8. **Don't Overtrade**: Quality over quantity
9. **Manage Risk**: Never risk more than you can afford
10. **Keep Learning**: Continuously improve

---

## 🎯 Daily Workflow

```
8:00 AM  - Review overnight news
8:30 AM  - Start TWS/Gateway
8:45 AM  - Run system checks
9:00 AM  - Start trading system
9:30 AM  - Scanner activates
9:30-10:00 - High activity period
10:00-15:45 - Monitor positions
15:45 PM - Auto-exit all positions
16:00 PM - Review daily P&L
16:15 PM - Update trading journal
```

---

**Remember: Trade safely and never risk more than you can afford to lose!** 📊
