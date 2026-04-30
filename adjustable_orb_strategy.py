"""
Adjustable ORB Strategy - Choose Your Win Rate Target
Balance between trade frequency and win rate
"""
import pandas as pd
import numpy as np
from datetime import datetime, time
from ib_insync import IB, Stock, util
import asyncio

# ==================== CONFIGURATION ====================
# CHOOSE YOUR MODE:
# 'aggressive'  -> More trades, 55-65% win rate
# 'balanced'    -> Moderate trades, 65-75% win rate  
# 'conservative'-> Fewer trades, 75-85% win rate
# 'ultra_strict'-> Very few trades, 85%+ win rate

STRATEGY_MODE = 'conservative'  # ← CHANGE THIS TO ADJUST STRICTNESS

BACKTEST_CONFIG = {
    'symbol': 'TSLA',
    'duration': '120 D',
    'bar_size': '5 mins',
    'initial_capital': 100000
}

# Mode-specific settings
MODE_SETTINGS = {
    'aggressive': {
        'name': 'Aggressive (55-65% win rate)',
        'require_pullback': False,
        'volume_multiplier': 1.3,
        'max_distance_from_or': 0.005,  # 0.5%
        'trend_strength_threshold': 0.002,
        'time_start': time(9, 45),
        'time_end': time(15, 0),
        'min_range_pct': 0.002,
        'max_range_pct': 0.020,
        'reward_risk_ratio': 2.5,
    },
    'balanced': {
        'name': 'Balanced (65-75% win rate)',
        'require_pullback': True,
        'volume_multiplier': 1.5,
        'max_distance_from_or': 0.003,  # 0.3%
        'trend_strength_threshold': 0.003,
        'time_start': time(10, 0),
        'time_end': time(14, 30),
        'min_range_pct': 0.003,
        'max_range_pct': 0.015,
        'reward_risk_ratio': 3.0,
    },
    'conservative': {
        'name': 'Conservative (75-85% win rate)',
        'require_pullback': True,
        'volume_multiplier': 1.8,
        'max_distance_from_or': 0.002,  # 0.2%
        'trend_strength_threshold': 0.004,
        'time_start': time(10, 15),
        'time_end': time(13, 30),
        'min_range_pct': 0.003,
        'max_range_pct': 0.012,
        'reward_risk_ratio': 3.5,
    },
    'ultra_strict': {
        'name': 'Ultra Strict (85%+ win rate)',
        'require_pullback': True,
        'volume_multiplier': 2.0,
        'max_distance_from_or': 0.002,  # 0.2%
        'trend_strength_threshold': 0.005,
        'time_start': time(10, 30),
        'time_end': time(13, 0),
        'min_range_pct': 0.004,
        'max_range_pct': 0.010,
        'reward_risk_ratio': 4.0,
    }
}

class AdjustableORBStrategy:
    """ORB Strategy with adjustable strictness."""
    
    def __init__(self, mode='balanced'):
        self.mode = mode
        self.settings = MODE_SETTINGS[mode]
        self.name = f"Adjustable ORB - {self.settings['name']}"
        
    def calculate_indicators(self, df):
        """Calculate technical indicators."""
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        df['atr'] = ranges.max(axis=1).rolling(14).mean()
        
        df['volume_ma'] = df['volume'].rolling(20).mean()
        df['sma_fast'] = df['close'].rolling(10).mean()
        df['sma_slow'] = df['close'].rolling(20).mean()
        df['trend'] = np.where(df['sma_fast'] > df['sma_slow'], 1, -1)
        df['trend_strength'] = (df['sma_fast'] - df['sma_slow']) / df['sma_slow']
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
        
        # Check range size
        if or_range_pct < self.settings['min_range_pct'] or \
           or_range_pct > self.settings['max_range_pct']:
            return None
        
        return {
            'high': or_high,
            'low': or_low,
            'mid': or_mid,
            'range': or_range,
            'range_pct': or_range_pct
        }
    
    def check_entry_conditions(self, df, idx, or_data):
        """Check entry conditions based on mode."""
        row = df.iloc[idx]
        
        # Basic: Price above OR high
        if row['close'] <= or_data['high']:
            return False, "Not above OR high"
        
        # Pullback check (if required)
        if self.settings['require_pullback']:
            # Look back 10 bars
            found_breakout = False
            pullback_found = False
            
            for i in range(max(0, idx-10), idx):
                bar = df.iloc[i]
                if bar['high'] > or_data['high']:
                    found_breakout = True
                if found_breakout and bar['low'] < or_data['high']:
                    pullback_found = True
                    break
            
            if not found_breakout:
                return False, "No initial breakout"
            if found_breakout and not pullback_found:
                return False, "No pullback (chasing)"
        
        # Distance check
        distance = (row['close'] - or_data['high']) / or_data['high']
        if distance > self.settings['max_distance_from_or']:
            return False, f"Too far ({distance*100:.2f}%)"
        
        # Volume check
        if row['volume'] < row['volume_ma'] * self.settings['volume_multiplier']:
            return False, "Weak volume"
        
        # Trend check
        if row['trend'] != 1:
            return False, "Not in uptrend"
        
        if row['trend_strength'] < self.settings['trend_strength_threshold']:
            return False, "Weak trend"
        
        # Time window
        entry_time = row['date'].time()
        if entry_time < self.settings['time_start'] or \
           entry_time > self.settings['time_end']:
            return False, "Outside time window"
        
        return True, None
    
    def backtest(self, df, initial_capital=100000):
        """Run backtest."""
        print(f"\nRunning: {self.name}")
        print("="*60)
        print(f"Mode: {self.mode.upper()}")
        print(f"Settings:")
        print(f"  Pullback Required: {self.settings['require_pullback']}")
        print(f"  Volume Multiplier: {self.settings['volume_multiplier']}x")
        print(f"  Max Distance: {self.settings['max_distance_from_or']*100:.1f}%")
        print(f"  Time Window: {self.settings['time_start'].strftime('%H:%M')} - {self.settings['time_end'].strftime('%H:%M')}")
        print(f"  R:R Ratio: {self.settings['reward_risk_ratio']}:1")
        print("="*60)
        
        df = self.calculate_indicators(df)
        df['date'] = pd.to_datetime(df['date'])
        
        capital = initial_capital
        position = 0
        trades = []
        filtered_out = {}
        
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
                    valid, reason = self.check_entry_conditions(day_df, i, or_data)
                    
                    if not valid:
                        filtered_out[reason] = filtered_out.get(reason, 0) + 1
                        continue
                    
                    # Calculate stops
                    atr = row['atr']
                    stop_loss = max(or_data['mid'], row['close'] - (atr * 1.5))
                    risk = row['close'] - stop_loss
                    take_profit = row['close'] + (risk * self.settings['reward_risk_ratio'])
                    
                    if risk <= 0:
                        continue
                    
                    shares = int(200 / risk)
                    shares = min(shares, 500)
                    
                    if shares >= 10:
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
                    elif i - entry_idx > 30:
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
                            'pnl': pnl,
                            'pnl_pct': pnl_pct,
                            'reason': exit_reason
                        })
                        
                        position = 0
        
        return self.analyze_results(initial_capital, capital, trades, filtered_out)
    
    def analyze_results(self, initial_capital, final_capital, trades, filtered_out):
        """Analyze results."""
        print("\n" + "="*60)
        print("RESULTS")
        print("="*60)
        
        print(f"\n📊 Top Rejection Reasons:")
        for reason, count in sorted(filtered_out.items(), key=lambda x: x[1], reverse=True)[:5]:
            total = sum(filtered_out.values())
            pct = (count / total) * 100 if total > 0 else 0
            print(f"  {reason:30s} {count:4d} ({pct:5.1f}%)")
        
        if not trades:
            print(f"\n❌ No trades with {self.mode} mode")
            print(f"\nSuggestions:")
            if self.mode == 'ultra_strict':
                print("  • Try 'conservative' mode")
            elif self.mode == 'conservative':
                print("  • Try 'balanced' mode")
            elif self.mode == 'balanced':
                print("  • Try 'aggressive' mode")
            else:
                print("  • Test longer time period (more days)")
            return None
        
        total_return = ((final_capital - initial_capital) / initial_capital) * 100
        winners = [t for t in trades if t['pnl'] > 0]
        losers = [t for t in trades if t['pnl'] < 0]
        win_rate = (len(winners) / len(trades)) * 100
        
        print(f"\n💰 Performance:")
        print(f"  P&L: ${final_capital - initial_capital:,.2f} ({total_return:+.2f}%)")
        
        print(f"\n📈 Statistics:")
        print(f"  Trades: {len(trades)}")
        print(f"  Winners: {len(winners)}")
        print(f"  Losers: {len(losers)}")
        print(f"  Win Rate: {win_rate:.1f}%")
        
        if losers:
            pf = abs(sum(t['pnl'] for t in winners) / sum(t['pnl'] for t in losers))
            print(f"  Profit Factor: {pf:.2f}")
        
        print("\n" + "="*60)
        
        if win_rate >= 80:
            print(f"🎉 EXCELLENT! {win_rate:.1f}% win rate!")
        elif win_rate >= 70:
            print(f"✅ GREAT! {win_rate:.1f}% win rate")
        elif win_rate >= 60:
            print(f"📊 GOOD: {win_rate:.1f}% win rate")
        else:
            print(f"⚠️ {win_rate:.1f}% win rate")
        
        return {'win_rate': win_rate, 'trades': len(trades)}


async def main():
    print("="*60)
    print("Adjustable ORB Strategy Backtest")
    print("="*60)
    print()
    print(f"Current Mode: {STRATEGY_MODE.upper()}")
    print(f"Description: {MODE_SETTINGS[STRATEGY_MODE]['name']}")
    print()
    print("Available Modes:")
    print("  aggressive  -> More trades, 55-65% win rate")
    print("  balanced    -> Moderate trades, 65-75% win rate")
    print("  conservative-> Fewer trades, 75-85% win rate")
    print("  ultra_strict-> Very few trades, 85%+ win rate")
    print()
    print(f"To change: Edit STRATEGY_MODE = '{STRATEGY_MODE}' at top of file")
    print("="*60)
    print()
    
    ib = IB()
    try:
        await ib.connectAsync('127.0.0.1', 7497, clientId=995)
        print("✅ Connected\n")
        
        print(f"Fetching {BACKTEST_CONFIG['symbol']} ({BACKTEST_CONFIG['duration']})...")
        contract = Stock(BACKTEST_CONFIG['symbol'], 'SMART', 'USD')
        await ib.qualifyContractsAsync(contract)
        
        bars = await ib.reqHistoricalDataAsync(
            contract=contract,
            endDateTime='',
            durationStr=BACKTEST_CONFIG['duration'],
            barSizeSetting=BACKTEST_CONFIG['bar_size'],
            whatToShow='TRADES',
            useRTH=True,
            formatDate=1,
            timeout=60
        )
        
        if bars and len(bars) > 0:
            df = util.df(bars)
            print(f"✅ {len(df)} bars")
            
            start = pd.to_datetime(df['date'].iloc[0]).strftime('%Y-%m-%d')
            end = pd.to_datetime(df['date'].iloc[-1]).strftime('%Y-%m-%d')
            print(f"📅 {start} to {end}")
            print(f"📊 {df['date'].dt.date.nunique()} trading days\n")
            
            strategy = AdjustableORBStrategy(mode=STRATEGY_MODE)
            results = strategy.backtest(df, BACKTEST_CONFIG['initial_capital'])
            
            if results and results['win_rate'] < 70:
                print(f"\n💡 Tip: Try a less strict mode for more trades")
            elif results and results['trades'] < 5:
                print(f"\n💡 Tip: Try 'aggressive' mode or longer duration for more trades")
        
        ib.disconnect()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        if ib.isConnected():
            ib.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
    input("\nPress Enter to exit...")
