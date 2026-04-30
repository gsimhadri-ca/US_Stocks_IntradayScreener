"""
Improved ORB Strategy - Target 80%+ Win Rate
Enhanced with volume, volatility, and trend filters
"""
import pandas as pd
import numpy as np
from datetime import datetime, time

class ImprovedORBStrategy:
    """
    Enhanced Opening Range Breakout Strategy
    
    Improvements:
    1. Volume confirmation (must be above average)
    2. Trend filter (ADX/momentum)
    3. Volatility filter (optimal range size)
    4. Time-of-day filter (best performance times)
    5. Dynamic stop loss and take profit
    6. Multiple confirmation signals
    """
    
    def __init__(self):
        self.name = "Improved ORB"
        
        # Configuration
        self.orb_minutes = 15  # Opening range period
        self.min_range_pct = 0.002  # 0.2% minimum
        self.max_range_pct = 0.015  # 1.5% maximum
        self.volume_multiplier = 1.5  # Volume must be 1.5x average
        self.atr_periods = 14
        self.trend_periods = 20
        
    def calculate_indicators(self, df):
        """Calculate technical indicators."""
        
        # ATR for volatility
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        df['atr'] = ranges.max(axis=1).rolling(self.atr_periods).mean()
        
        # Volume MA
        df['volume_ma'] = df['volume'].rolling(20).mean()
        
        # Simple trend indicator (SMA crossover)
        df['sma_fast'] = df['close'].rolling(10).mean()
        df['sma_slow'] = df['close'].rolling(20).mean()
        df['trend'] = np.where(df['sma_fast'] > df['sma_slow'], 1, -1)
        
        # Momentum
        df['momentum'] = df['close'] - df['close'].shift(10)
        
        return df
    
    def calculate_opening_range(self, df, date):
        """Calculate opening range with validation."""
        
        market_open = time(9, 30)
        orb_end = time(9, 45)  # 15 minutes
        
        # Get OR bars
        mask = (df['date'].dt.date == date) & \
               (df['date'].dt.time >= market_open) & \
               (df['date'].dt.time < orb_end)
        
        or_bars = df[mask]
        
        if len(or_bars) < 2:  # Need at least 2 bars
            return None
        
        or_high = or_bars['high'].max()
        or_low = or_bars['low'].min()
        or_mid = (or_high + or_low) / 2
        or_range = or_high - or_low
        or_range_pct = or_range / or_mid
        
        # Volume in OR
        or_volume = or_bars['volume'].sum()
        avg_volume = df['volume_ma'].iloc[-1]
        
        # Validate range size
        if or_range_pct < self.min_range_pct:
            return None  # Range too small
        
        if or_range_pct > self.max_range_pct:
            return None  # Range too large (too volatile)
        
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
        """Check if all entry conditions are met."""
        
        row = df.iloc[idx]
        
        # Condition 1: Price must close above OR high (for long)
        if row['close'] <= or_data['high']:
            return False, None
        
        # Condition 2: Volume confirmation
        if row['volume'] < or_data['avg_volume'] * self.volume_multiplier:
            return False, "Low volume"
        
        # Condition 3: Trend filter (must be in uptrend for long)
        if row['trend'] != 1:
            return False, "Against trend"
        
        # Condition 4: Momentum must be positive
        if row['momentum'] <= 0:
            return False, "Negative momentum"
        
        # Condition 5: Time filter (best after 10:00 AM, before 2:00 PM)
        entry_time = row['date'].time()
        if entry_time < time(10, 0) or entry_time > time(14, 0):
            return False, "Outside optimal time window"
        
        # Condition 6: Not too far from OR high (avoid chasing)
        distance_from_or = (row['close'] - or_data['high']) / or_data['high']
        if distance_from_or > 0.005:  # More than 0.5% above
            return False, "Too far from breakout level"
        
        # All conditions met!
        return True, None
    
    def calculate_stops(self, entry_price, or_data, atr):
        """Calculate dynamic stop loss and take profit."""
        
        # Stop loss: Below OR midpoint but use ATR for buffer
        stop_distance = max(
            entry_price - or_data['mid'],  # OR midpoint
            atr * 1.5  # 1.5x ATR
        )
        stop_loss = entry_price - stop_distance
        
        # Take profit: Multiple approaches
        # 1. Fixed R:R ratio (3:1 instead of 2:1)
        tp_fixed = entry_price + (stop_distance * 3)
        
        # 2. ATR-based target
        tp_atr = entry_price + (atr * 4)
        
        # Use the more conservative (closer) target
        take_profit = min(tp_fixed, tp_atr)
        
        return stop_loss, take_profit
    
    def backtest(self, df, initial_capital=100000):
        """Run backtest with improved strategy."""
        
        print(f"\nRunning {self.name} Strategy Backtest...")
        print("="*60)
        
        # Calculate indicators
        df = self.calculate_indicators(df)
        df['date'] = pd.to_datetime(df['date'])
        
        # Initialize tracking
        capital = initial_capital
        position = 0
        trades = []
        
        entry_idx = None
        entry_price = 0
        stop_loss = 0
        take_profit = 0
        
        # Process each date
        dates = df['date'].dt.date.unique()
        
        for date in dates:
            day_df = df[df['date'].dt.date == date].copy()
            day_df = day_df.reset_index(drop=True)
            
            if len(day_df) < 20:  # Need enough data
                continue
            
            # Calculate OR for this day
            or_data = self.calculate_opening_range(day_df, date)
            
            if or_data is None:
                continue
            
            # Look for entry after OR period
            for i in range(3, len(day_df)):  # Start after OR
                row = day_df.iloc[i]
                
                # Entry logic
                if position == 0:
                    valid_entry, reason = self.check_entry_conditions(day_df, i, or_data)
                    
                    if valid_entry:
                        # Calculate position size (risk $200)
                        atr = row['atr']
                        stop_loss, take_profit = self.calculate_stops(
                            row['close'], or_data, atr
                        )
                        
                        risk_per_share = row['close'] - stop_loss
                        if risk_per_share <= 0:
                            continue
                        
                        shares = int(200 / risk_per_share)
                        shares = min(shares, 1000)  # Max 1000 shares
                        
                        if shares > 10:  # Minimum 10 shares
                            position = shares
                            entry_price = row['close']
                            entry_idx = i
                
                # Exit logic
                elif position > 0:
                    exit_price = None
                    exit_reason = None
                    
                    # Stop loss hit
                    if row['low'] <= stop_loss:
                        exit_price = stop_loss
                        exit_reason = 'Stop Loss'
                    
                    # Take profit hit
                    elif row['high'] >= take_profit:
                        exit_price = take_profit
                        exit_reason = 'Take Profit'
                    
                    # Trailing stop (move stop to breakeven after 1% profit)
                    elif (row['close'] - entry_price) / entry_price > 0.01:
                        stop_loss = max(stop_loss, entry_price)
                    
                    # Time stop: Exit if held > 2 hours (24 bars)
                    elif i - entry_idx > 24:
                        exit_price = row['close']
                        exit_reason = 'Time Stop'
                    
                    # EOD exit: Exit before 3:45 PM
                    elif row['date'].time() >= time(15, 45):
                        exit_price = row['close']
                        exit_reason = 'EOD Exit'
                    
                    # Execute exit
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
        
        # Analyze results
        return self.analyze_results(initial_capital, capital, trades)
    
    def analyze_results(self, initial_capital, final_capital, trades):
        """Analyze and display backtest results."""
        
        print("\n" + "="*60)
        print(f"{self.name} BACKTEST RESULTS")
        print("="*60)
        
        if not trades:
            print("\n❌ No trades executed")
            return None
        
        # Calculate metrics
        total_return = ((final_capital - initial_capital) / initial_capital) * 100
        total_pnl = final_capital - initial_capital
        
        winners = [t for t in trades if t['pnl'] > 0]
        losers = [t for t in trades if t['pnl'] < 0]
        
        win_rate = (len(winners) / len(trades)) * 100
        
        avg_win = np.mean([t['pnl'] for t in winners]) if winners else 0
        avg_loss = np.mean([t['pnl'] for t in losers]) if losers else 0
        
        avg_win_pct = np.mean([t['pnl_pct'] for t in winners]) if winners else 0
        avg_loss_pct = np.mean([t['pnl_pct'] for t in losers]) if losers else 0
        
        max_win = max([t['pnl'] for t in winners]) if winners else 0
        max_loss = min([t['pnl'] for t in losers]) if losers else 0
        
        avg_bars_held = np.mean([t['bars_held'] for t in trades])
        
        # Print results
        print(f"\n📊 Performance:")
        print(f"  Initial Capital: ${initial_capital:,.2f}")
        print(f"  Final Capital:   ${final_capital:,.2f}")
        print(f"  Total P&L:       ${total_pnl:,.2f} ({total_return:+.2f}%)")
        
        print(f"\n📈 Trade Statistics:")
        print(f"  Total Trades:    {len(trades)}")
        print(f"  Winners:         {len(winners)} ({len(winners)/len(trades)*100:.1f}%)")
        print(f"  Losers:          {len(losers)} ({len(losers)/len(trades)*100:.1f}%)")
        print(f"  Win Rate:        {win_rate:.2f}%")
        
        print(f"\n💰 Profit/Loss:")
        print(f"  Average Win:     ${avg_win:,.2f} ({avg_win_pct:+.2f}%)")
        print(f"  Average Loss:    ${avg_loss:,.2f} ({avg_loss_pct:+.2f}%)")
        print(f"  Largest Win:     ${max_win:,.2f}")
        print(f"  Largest Loss:    ${max_loss:,.2f}")
        
        if avg_loss != 0:
            profit_factor = abs(sum([t['pnl'] for t in winners]) / sum([t['pnl'] for t in losers]))
            print(f"  Profit Factor:   {profit_factor:.2f}")
        
        print(f"\n⏱️  Holding Period:")
        print(f"  Avg Bars Held:   {avg_bars_held:.1f} ({avg_bars_held*5:.0f} minutes)")
        
        # Exit reasons breakdown
        print(f"\n🎯 Exit Reasons:")
        exit_reasons = {}
        for t in trades:
            reason = t['reason']
            exit_reasons[reason] = exit_reasons.get(reason, 0) + 1
        
        for reason, count in sorted(exit_reasons.items(), key=lambda x: x[1], reverse=True):
            pct = (count / len(trades)) * 100
            print(f"  {reason:15s} {count:3d} ({pct:.1f}%)")
        
        print("\n" + "="*60)
        
        # Show sample trades
        print(f"\n📋 Sample Trades (Last 10):")
        for i, trade in enumerate(trades[-10:], 1):
            sign = "+" if trade['pnl'] > 0 else ""
            print(f"  {i:2d}. {trade['date']} | Entry: ${trade['entry']:.2f} → "
                  f"Exit: ${trade['exit']:.2f} | P&L: {sign}${trade['pnl']:.2f} "
                  f"({sign}{trade['pnl_pct']:.2f}%) | {trade['reason']}")
        
        print("="*60)
        
        return {
            'win_rate': win_rate,
            'total_return': total_return,
            'total_trades': len(trades),
            'profit_factor': profit_factor if avg_loss != 0 else 0
        }


# Test function
if __name__ == "__main__":
    import asyncio
    from ib_insync import IB, Stock, util
    
    async def test_improved_strategy():
        print("="*60)
        print("Testing Improved ORB Strategy")
        print("="*60)
        print()
        print("⚠️  IMPORTANT: Make sure TWS or IB Gateway is running!")
        print("   1. Start TWS/IB Gateway")
        print("   2. Login to your paper trading account")
        print("   3. Ensure API is enabled (port 7497)")
        print()
        input("Press Enter when TWS/Gateway is ready...")
        print()
        
        # Connect
        ib = IB()
        try:
            print("Connecting to IBKR...")
            await ib.connectAsync('127.0.0.1', 7497, clientId=997, timeout=10)
            print("✅ Connected to IBKR\n")
        except ConnectionRefusedError:
            print("\n❌ CONNECTION FAILED!")
            print("\nTWS/IB Gateway is not running or API is not enabled.")
            print("\nPlease:")
            print("  1. Start TWS or IB Gateway")
            print("  2. Login to paper trading account")
            print("  3. Enable API: Edit → Global Configuration → API → Settings")
            print("  4. Check 'Enable ActiveX and Socket Clients'")
            print("  5. Set Socket Port to 7497")
            print("  6. UNCHECK 'Read-Only API'")
            print("  7. Click OK and restart TWS")
            print("\nThen run this script again.")
            input("\nPress Enter to exit...")
            return
        except Exception as e:
            print(f"\n❌ Connection error: {e}")
            input("\nPress Enter to exit...")
            return
        
        # Fetch data
        print("Fetching QQQ data...")
        contract = Stock('QQQ', 'SMART', 'USD')
        await ib.qualifyContractsAsync(contract)
        
        bars = await ib.reqHistoricalDataAsync(
            contract=contract,
            endDateTime='',
            durationStr='30 D',
            barSizeSetting='5 mins',
            whatToShow='TRADES',
            useRTH=True,
            formatDate=1
        )
        
        df = util.df(bars)
        print(f"✅ Retrieved {len(df)} bars\n")
        
        # Run improved strategy
        strategy = ImprovedORBStrategy()
        results = strategy.backtest(df)
        
        # Disconnect
        ib.disconnect()
        
        if results and results['win_rate'] >= 80:
            print(f"\n🎉 SUCCESS! Win rate: {results['win_rate']:.2f}%")
        elif results:
            print(f"\n⚠️  Win rate: {results['win_rate']:.2f}% (target: 80%)")
            print("Consider further optimization or different market conditions")
        
    asyncio.run(test_improved_strategy())
    input("\nPress Enter to exit...")
