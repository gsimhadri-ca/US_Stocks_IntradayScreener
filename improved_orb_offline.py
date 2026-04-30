"""
Improved ORB Strategy - CSV Data Version
Test the strategy without needing TWS connection
"""
import pandas as pd
import numpy as np
from datetime import datetime, time
import sys

print("="*60)
print("Improved ORB Strategy - Backtest (Offline Mode)")
print("="*60)
print()

# Check if user has data file
print("This version works with CSV data files.")
print()
print("Options:")
print("  1. Use sample data (synthetic)")
print("  2. Load your own CSV file")
print()

choice = input("Choose option (1 or 2): ").strip()

if choice == "2":
    csv_file = input("Enter CSV file path: ").strip()
    try:
        df = pd.read_csv(csv_file)
        print(f"✅ Loaded {len(df)} rows from {csv_file}")
    except Exception as e:
        print(f"❌ Error loading file: {e}")
        input("\nPress Enter to exit...")
        sys.exit(1)
else:
    print("\n📊 Generating sample QQQ data for demonstration...")
    print("   (In production, use real data from IBKR)")
    
    # Generate synthetic data
    dates = pd.date_range(start='2024-12-21', end='2025-01-20', freq='1D')
    data = []
    
    base_price = 400
    for date in dates:
        # Skip weekends
        if date.weekday() >= 5:
            continue
        
        # Generate intraday 5-minute bars (9:30 AM - 4:00 PM EST)
        trading_minutes = 390  # 6.5 hours
        num_bars = trading_minutes // 5
        
        for i in range(num_bars):
            hour = 9 + (30 + i * 5) // 60
            minute = (30 + i * 5) % 60
            
            timestamp = date.replace(hour=hour, minute=minute)
            
            # Simulate price movement
            volatility = np.random.normal(0, 0.002)  # 0.2% volatility
            price = base_price * (1 + volatility)
            
            data.append({
                'date': timestamp,
                'open': price * (1 + np.random.uniform(-0.001, 0.001)),
                'high': price * (1 + np.random.uniform(0, 0.003)),
                'low': price * (1 + np.random.uniform(-0.003, 0)),
                'close': price,
                'volume': np.random.randint(1000000, 5000000)
            })
            
            base_price = price
    
    df = pd.DataFrame(data)
    print(f"✅ Generated {len(df)} sample bars\n")

# Strategy class
class ImprovedORBStrategy:
    """Enhanced ORB Strategy with multiple filters"""
    
    def __init__(self):
        self.name = "Improved ORB"
        self.orb_minutes = 15
        self.min_range_pct = 0.002
        self.max_range_pct = 0.015
        self.volume_multiplier = 1.5
        self.atr_periods = 14
        
    def calculate_indicators(self, df):
        """Calculate technical indicators."""
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        df['atr'] = ranges.max(axis=1).rolling(self.atr_periods).mean()
        df['volume_ma'] = df['volume'].rolling(20).mean()
        df['sma_fast'] = df['close'].rolling(10).mean()
        df['sma_slow'] = df['close'].rolling(20).mean()
        df['trend'] = np.where(df['sma_fast'] > df['sma_slow'], 1, -1)
        df['momentum'] = df['close'] - df['close'].shift(10)
        return df
    
    def calculate_opening_range(self, df, date):
        """Calculate opening range."""
        market_open = time(9, 30)
        orb_end = time(9, 45)
        
        mask = (df['date'].dt.date == date) & \
               (df['date'].dt.time >= market_open) & \
               (df['date'].dt.time < orb_end)
        
        or_bars = df[mask]
        
        if len(or_bars) < 2:
            return None
        
        or_high = or_bars['high'].max()
        or_low = or_bars['low'].min()
        or_mid = (or_high + or_low) / 2
        or_range = or_high - or_low
        or_range_pct = or_range / or_mid
        or_volume = or_bars['volume'].sum()
        avg_volume = df['volume_ma'].iloc[-1]
        
        if or_range_pct < self.min_range_pct or or_range_pct > self.max_range_pct:
            return None
        
        return {
            'high': or_high,
            'low': or_low,
            'mid': or_mid,
            'range': or_range,
            'range_pct': or_range_pct,
            'volume': or_volume,
            'avg_volume': avg_volume
        }
    
    def check_entry_conditions(self, df, idx, or_data):
        """Check entry conditions."""
        row = df.iloc[idx]
        
        if row['close'] <= or_data['high']:
            return False, "Price below OR high"
        
        if row['volume'] < or_data['avg_volume'] * self.volume_multiplier:
            return False, "Low volume"
        
        if row['trend'] != 1:
            return False, "Against trend"
        
        if row['momentum'] <= 0:
            return False, "Negative momentum"
        
        entry_time = row['date'].time()
        if entry_time < time(10, 0) or entry_time > time(14, 0):
            return False, "Outside time window"
        
        distance_from_or = (row['close'] - or_data['high']) / or_data['high']
        if distance_from_or > 0.005:
            return False, "Too far from breakout"
        
        return True, None
    
    def calculate_stops(self, entry_price, or_data, atr):
        """Calculate stops."""
        stop_distance = max(entry_price - or_data['mid'], atr * 1.5)
        stop_loss = entry_price - stop_distance
        tp_fixed = entry_price + (stop_distance * 3)
        tp_atr = entry_price + (atr * 4)
        take_profit = min(tp_fixed, tp_atr)
        return stop_loss, take_profit
    
    def backtest(self, df, initial_capital=100000):
        """Run backtest."""
        print(f"\nRunning {self.name} Strategy...")
        print("="*60)
        
        df = self.calculate_indicators(df)
        df['date'] = pd.to_datetime(df['date'])
        
        capital = initial_capital
        position = 0
        trades = []
        entry_idx = None
        entry_price = 0
        stop_loss = 0
        take_profit = 0
        
        dates = df['date'].dt.date.unique()
        
        for date in dates:
            day_df = df[df['date'].dt.date == date].copy().reset_index(drop=True)
            
            if len(day_df) < 20:
                continue
            
            or_data = self.calculate_opening_range(day_df, date)
            if or_data is None:
                continue
            
            for i in range(3, len(day_df)):
                row = day_df.iloc[i]
                
                if position == 0:
                    valid_entry, reason = self.check_entry_conditions(day_df, i, or_data)
                    
                    if valid_entry:
                        atr = row['atr']
                        stop_loss, take_profit = self.calculate_stops(row['close'], or_data, atr)
                        
                        risk_per_share = row['close'] - stop_loss
                        if risk_per_share <= 0:
                            continue
                        
                        shares = int(200 / risk_per_share)
                        shares = min(shares, 1000)
                        
                        if shares > 10:
                            position = shares
                            entry_price = row['close']
                            entry_idx = i
                
                elif position > 0:
                    exit_price = None
                    exit_reason = None
                    
                    if row['low'] <= stop_loss:
                        exit_price = stop_loss
                        exit_reason = 'Stop Loss'
                    elif row['high'] >= take_profit:
                        exit_price = take_profit
                        exit_reason = 'Take Profit'
                    elif (row['close'] - entry_price) / entry_price > 0.01:
                        stop_loss = max(stop_loss, entry_price)
                    elif i - entry_idx > 24:
                        exit_price = row['close']
                        exit_reason = 'Time Stop'
                    elif row['date'].time() >= time(15, 45):
                        exit_price = row['close']
                        exit_reason = 'EOD Exit'
                    
                    if exit_price:
                        pnl = (exit_price - entry_price) * position
                        pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                        capital += pnl
                        
                        trades.append({
                            'date': date,
                            'entry': entry_price,
                            'exit': exit_price,
                            'shares': position,
                            'pnl': pnl,
                            'pnl_pct': pnl_pct,
                            'reason': exit_reason,
                            'bars_held': i - entry_idx
                        })
                        
                        position = 0
        
        return self.analyze_results(initial_capital, capital, trades)
    
    def analyze_results(self, initial_capital, final_capital, trades):
        """Analyze results."""
        print("\n" + "="*60)
        print(f"{self.name} BACKTEST RESULTS")
        print("="*60)
        
        if not trades:
            print("\n❌ No trades executed")
            print("\nPossible reasons:")
            print("  - Filters too strict (no valid setups)")
            print("  - Market conditions not suitable")
            print("  - Need more data or different time period")
            return None
        
        total_return = ((final_capital - initial_capital) / initial_capital) * 100
        total_pnl = final_capital - initial_capital
        
        winners = [t for t in trades if t['pnl'] > 0]
        losers = [t for t in trades if t['pnl'] < 0]
        
        win_rate = (len(winners) / len(trades)) * 100
        
        avg_win = np.mean([t['pnl'] for t in winners]) if winners else 0
        avg_loss = np.mean([t['pnl'] for t in losers]) if losers else 0
        
        print(f"\n📊 Performance:")
        print(f"  Initial Capital: ${initial_capital:,.2f}")
        print(f"  Final Capital:   ${final_capital:,.2f}")
        print(f"  Total P&L:       ${total_pnl:,.2f} ({total_return:+.2f}%)")
        
        print(f"\n📈 Trade Statistics:")
        print(f"  Total Trades:    {len(trades)}")
        print(f"  Winners:         {len(winners)}")
        print(f"  Losers:          {len(losers)}")
        print(f"  Win Rate:        {win_rate:.2f}%")
        
        print(f"\n💰 Profit/Loss:")
        print(f"  Average Win:     ${avg_win:,.2f}")
        print(f"  Average Loss:    ${avg_loss:,.2f}")
        
        if avg_loss != 0:
            profit_factor = abs(sum([t['pnl'] for t in winners]) / sum([t['pnl'] for t in losers]))
            print(f"  Profit Factor:   {profit_factor:.2f}")
        
        print("\n" + "="*60)
        
        if win_rate >= 80:
            print(f"\n🎉 SUCCESS! Achieved {win_rate:.2f}% win rate!")
        elif win_rate >= 70:
            print(f"\n✅ GOOD! {win_rate:.2f}% win rate (target: 80%)")
        elif win_rate >= 60:
            print(f"\n📊 ACCEPTABLE: {win_rate:.2f}% win rate")
        else:
            print(f"\n⚠️  Below target: {win_rate:.2f}% win rate")
        
        return {
            'win_rate': win_rate,
            'total_return': total_return,
            'total_trades': len(trades)
        }

# Run strategy
strategy = ImprovedORBStrategy()
results = strategy.backtest(df)

print("\n" + "="*60)
print("\n💡 NOTE: This used " + ("sample" if choice == "1" else "your") + " data.")
if choice == "1":
    print("   For real backtest results, use data from IBKR.")
    print("   Run: python simple_backtest.py (requires TWS running)")
print("\n" + "="*60)

input("\nPress Enter to exit...")
