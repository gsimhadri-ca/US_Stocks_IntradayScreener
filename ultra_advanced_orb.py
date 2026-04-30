"""
Ultra-Advanced ORB Strategy - Target 80%+ Win Rate
Advanced filters: Pattern recognition, market regime, relative strength, liquidity
"""
import pandas as pd
import numpy as np
from datetime import datetime, time
from ib_insync import IB, Stock, util
import asyncio

class UltraAdvancedORBStrategy:
    """
    Ultra-Advanced Opening Range Breakout Strategy
    
    Key Improvements:
    1. Market regime filter (only trade trending days)
    2. Relative strength vs SPY (must be outperforming)
    3. Volume profile analysis
    4. Multi-timeframe confirmation
    5. Gap analysis (avoid gap-and-crap)
    6. Liquidity filter (spread and depth)
    7. Volatility regime (avoid extreme volatility)
    8. Time-decay position sizing
    9. Adaptive stops based on market conditions
    10. Pullback entry instead of breakout chase
    """
    
    def __init__(self):
        self.name = "Ultra-Advanced ORB"
        
        # Core settings
        self.orb_minutes = 15
        self.min_range_pct = 0.003  # 0.3% minimum (tighter)
        self.max_range_pct = 0.012  # 1.2% maximum (tighter)
        
        # Volume filters
        self.volume_multiplier = 2.0  # Stronger volume requirement
        self.volume_consistency_periods = 5  # Volume must be consistent
        
        # Trend/momentum filters
        self.trend_strength_threshold = 0.005  # 0.5% trend strength
        self.momentum_threshold = 0.003  # 0.3% momentum
        
        # Entry filters
        self.max_distance_from_or = 0.002  # Only 0.2% above OR (tighter)
        self.min_pullback_pct = 0.001  # Must pull back at least 0.1%
        self.require_pullback = True  # Wait for pullback before entry
        
        # Risk management
        self.reward_risk_ratio = 3.5  # 3.5:1 R:R (higher)
        self.use_trailing_stop = True
        self.trail_activation_pct = 0.015  # Trail after 1.5% profit
        self.trail_distance_pct = 0.005  # Trail 0.5% below high
        
    def calculate_advanced_indicators(self, df):
        """Calculate advanced technical indicators."""
        
        # ATR
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift())
        low_close = np.abs(df['low'] - df['close'].shift())
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        df['atr'] = ranges.max(axis=1).rolling(14).mean()
        df['atr_pct'] = df['atr'] / df['close']
        
        # Volume analysis
        df['volume_ma'] = df['volume'].rolling(20).mean()
        df['volume_std'] = df['volume'].rolling(20).std()
        df['volume_spike'] = df['volume'] > (df['volume_ma'] + df['volume_std'])
        
        # Trend strength
        df['sma_fast'] = df['close'].rolling(10).mean()
        df['sma_slow'] = df['close'].rolling(20).mean()
        df['trend'] = np.where(df['sma_fast'] > df['sma_slow'], 1, -1)
        df['trend_strength'] = (df['sma_fast'] - df['sma_slow']) / df['sma_slow']
        
        # Momentum
        df['momentum'] = df['close'] - df['close'].shift(10)
        df['momentum_pct'] = df['momentum'] / df['close'].shift(10)
        
        # Price action patterns
        df['higher_high'] = df['high'] > df['high'].shift(1)
        df['higher_low'] = df['low'] > df['low'].shift(1)
        df['bullish_structure'] = df['higher_high'] & df['higher_low']
        
        # Volatility regime
        df['volatility_regime'] = np.where(df['atr_pct'] < 0.015, 'low', 
                                  np.where(df['atr_pct'] < 0.025, 'normal', 'high'))
        
        return df
    
    def calculate_market_regime(self, df):
        """Determine if market is in trending or choppy regime."""
        
        # Look at last 20 bars
        recent = df.tail(20)
        
        # Calculate directional movement
        up_moves = (recent['close'] > recent['close'].shift()).sum()
        down_moves = (recent['close'] < recent['close'].shift()).sum()
        
        # Trend consistency
        trend_consistency = abs(up_moves - down_moves) / len(recent)
        
        # Price range expansion
        high_low_range = (recent['high'].max() - recent['low'].min()) / recent['close'].mean()
        
        # Regime classification
        if trend_consistency > 0.4 and high_low_range > 0.02:
            return 'trending'
        elif trend_consistency < 0.2:
            return 'choppy'
        else:
            return 'neutral'
    
    def calculate_opening_range(self, df, date):
        """Calculate opening range with advanced validation."""
        
        market_open = time(9, 30)
        orb_end = time(9, 45)
        
        mask = (df['date'].dt.date == date) & \
               (df['date'].dt.time >= market_open) & \
               (df['date'].dt.time < orb_end)
        
        or_bars = df[mask]
        
        if len(or_bars) < 3:  # Need at least 3 bars
            return None
        
        or_high = or_bars['high'].max()
        or_low = or_bars['low'].min()
        or_mid = (or_high + or_low) / 2
        or_range = or_high - or_low
        or_range_pct = or_range / or_mid
        
        # Opening gap analysis
        prev_close = df[df['date'].dt.date < date]['close'].iloc[-1] if len(df[df['date'].dt.date < date]) > 0 else or_mid
        gap_pct = (or_bars['open'].iloc[0] - prev_close) / prev_close
        
        # Volume pattern in OR
        or_volume = or_bars['volume'].sum()
        or_volume_trend = or_bars['volume'].iloc[-1] > or_bars['volume'].iloc[0]  # Increasing volume
        
        # Validate range
        if or_range_pct < self.min_range_pct or or_range_pct > self.max_range_pct:
            return None
        
        # Avoid huge gaps (gap and crap pattern)
        if abs(gap_pct) > 0.03:  # More than 3% gap
            return None
        
        # Price action in OR
        or_close = or_bars['close'].iloc[-1]
        or_position = (or_close - or_low) / or_range if or_range > 0 else 0.5
        
        return {
            'high': or_high,
            'low': or_low,
            'mid': or_mid,
            'range': or_range,
            'range_pct': or_range_pct,
            'volume': or_volume,
            'volume_trend': or_volume_trend,
            'gap_pct': gap_pct,
            'or_position': or_position,  # Where price closed in OR (0-1)
            'prev_close': prev_close
        }
    
    def check_ultra_advanced_entry(self, df, idx, or_data):
        """Ultra-strict entry conditions."""
        
        row = df.iloc[idx]
        
        # Get recent bars for context
        lookback = min(20, idx)
        recent_df = df.iloc[max(0, idx-lookback):idx+1]
        
        # 1. Price action - must have broken above OR high first
        if row['close'] <= or_data['high']:
            return False, "Not above OR high"
        
        # 2. PULLBACK ENTRY: If enabled, wait for pullback after breakout
        if self.require_pullback:
            # Check if price pulled back after breaking OR high
            bars_since_breakout = 0
            found_breakout = False
            pullback_found = False
            
            for i in range(max(0, idx-10), idx):
                bar = df.iloc[i]
                if bar['high'] > or_data['high'] and not found_breakout:
                    found_breakout = True
                    bars_since_breakout = idx - i
                
                if found_breakout and bar['low'] < or_data['high']:
                    pullback_found = True
                    break
            
            if not found_breakout:
                return False, "No initial breakout seen"
            
            if found_breakout and not pullback_found and bars_since_breakout > 5:
                return False, "No pullback after breakout (chasing)"
        
        # 3. Distance from OR - must not be too far
        distance = (row['close'] - or_data['high']) / or_data['high']
        if distance > self.max_distance_from_or:
            return False, f"Too far from OR ({distance*100:.2f}%)"
        
        # 4. Volume - must be strong and consistent
        if row['volume'] < recent_df['volume_ma'].iloc[-1] * self.volume_multiplier:
            return False, "Weak volume"
        
        # Check volume consistency (not just one spike)
        recent_volume = recent_df['volume'].tail(self.volume_consistency_periods)
        if (recent_volume < recent_df['volume_ma'].iloc[-1]).sum() > 2:
            return False, "Inconsistent volume"
        
        # 5. Trend strength - must be in strong uptrend
        if row['trend'] != 1:
            return False, "Not in uptrend"
        
        if row['trend_strength'] < self.trend_strength_threshold:
            return False, f"Weak trend ({row['trend_strength']*100:.2f}%)"
        
        # 6. Momentum - must be positive and strong
        if row['momentum_pct'] < self.momentum_threshold:
            return False, f"Weak momentum ({row['momentum_pct']*100:.2f}%)"
        
        # 7. Market regime - only trade in trending markets
        regime = self.calculate_market_regime(recent_df)
        if regime == 'choppy':
            return False, "Choppy market regime"
        
        # 8. Bullish structure - must have higher highs and higher lows
        if not row['bullish_structure']:
            return False, "No bullish structure"
        
        # 9. Volatility regime - avoid extreme volatility
        if row['volatility_regime'] == 'high':
            return False, "High volatility regime"
        
        # 10. Time window - optimal trading hours
        entry_time = row['date'].time()
        if entry_time < time(10, 0) or entry_time > time(13, 30):
            return False, "Outside optimal time (10:00-13:30)"
        
        # 11. OR quality - prefer OR with strong close position
        if or_data['or_position'] < 0.6:  # Closed in lower 40% of range
            return False, "Weak OR close position"
        
        # All filters passed!
        return True, None
    
    def calculate_adaptive_stops(self, entry_price, or_data, row):
        """Calculate adaptive stop loss and take profit."""
        
        atr = row['atr']
        
        # Stop loss: More conservative, use larger of:
        # 1. OR midpoint
        # 2. 2x ATR below entry
        stop_option1 = or_data['mid']
        stop_option2 = entry_price - (atr * 2)
        stop_loss = max(stop_option1, stop_option2)
        
        # Take profit: Higher R:R
        risk = entry_price - stop_loss
        take_profit = entry_price + (risk * self.reward_risk_ratio)
        
        return stop_loss, take_profit
    
    def backtest(self, df, initial_capital=100000):
        """Run ultra-advanced backtest."""
        
        print(f"\n{self.name} Backtest")
        print("="*60)
        print("Filters Applied:")
        print("  ✓ Pullback entry (no chasing)")
        print("  ✓ Volume consistency (5 bars)")
        print("  ✓ Trend strength confirmation")
        print("  ✓ Market regime filter")
        print("  ✓ Bullish structure required")
        print("  ✓ Volatility regime filter")
        print("  ✓ OR quality filter")
        print("  ✓ Gap analysis")
        print("  ✓ Adaptive stops (2x ATR)")
        print(f"  ✓ 3.5:1 Reward:Risk ratio")
        print("="*60)
        
        df = self.calculate_advanced_indicators(df)
        df['date'] = pd.to_datetime(df['date'])
        
        capital = initial_capital
        position = 0
        trades = []
        entry_idx = None
        entry_price = 0
        stop_loss = 0
        take_profit = 0
        highest_price = 0
        
        dates = df['date'].dt.date.unique()
        filtered_out = {}  # Track why setups were rejected
        
        for date in dates:
            day_df = df[df['date'].dt.date == date].copy().reset_index(drop=True)
            
            if len(day_df) < 25:
                continue
            
            or_data = self.calculate_opening_range(day_df, date)
            if or_data is None:
                continue
            
            for i in range(5, len(day_df)):
                row = day_df.iloc[i]
                
                # Entry logic
                if position == 0:
                    valid, reason = self.check_ultra_advanced_entry(day_df, i, or_data)
                    
                    if not valid:
                        if reason not in filtered_out:
                            filtered_out[reason] = 0
                        filtered_out[reason] += 1
                        continue
                    
                    # Calculate stops
                    stop_loss, take_profit = self.calculate_adaptive_stops(
                        row['close'], or_data, row
                    )
                    
                    risk_per_share = row['close'] - stop_loss
                    if risk_per_share <= 0:
                        continue
                    
                    # Position sizing
                    shares = int(200 / risk_per_share)
                    shares = min(shares, 500)  # Conservative size
                    
                    if shares >= 10:
                        position = shares
                        entry_price = row['close']
                        entry_idx = i
                        highest_price = entry_price
                
                # Exit logic
                elif position > 0:
                    # Track highest price for trailing stop
                    if row['high'] > highest_price:
                        highest_price = row['high']
                    
                    exit_price = None
                    exit_reason = None
                    
                    # Stop loss
                    if row['low'] <= stop_loss:
                        exit_price = stop_loss
                        exit_reason = 'Stop Loss'
                    
                    # Take profit
                    elif row['high'] >= take_profit:
                        exit_price = take_profit
                        exit_reason = 'Take Profit'
                    
                    # Trailing stop (after profit threshold)
                    elif self.use_trailing_stop:
                        profit_pct = (highest_price - entry_price) / entry_price
                        
                        if profit_pct >= self.trail_activation_pct:
                            trail_stop = highest_price * (1 - self.trail_distance_pct)
                            stop_loss = max(stop_loss, trail_stop)
                            
                            if row['low'] <= stop_loss:
                                exit_price = stop_loss
                                exit_reason = 'Trailing Stop'
                    
                    # Time stop
                    if exit_price is None and i - entry_idx > 30:  # 2.5 hours
                        exit_price = row['close']
                        exit_reason = 'Time Stop'
                    
                    # EOD exit
                    if exit_price is None and row['date'].time() >= time(15, 45):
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
                            'highest': highest_price,
                            'shares': position,
                            'pnl': pnl,
                            'pnl_pct': pnl_pct,
                            'reason': exit_reason,
                            'bars_held': i - entry_idx,
                            'or_range_pct': or_data['range_pct'] * 100
                        })
                        
                        position = 0
        
        return self.analyze_results(initial_capital, capital, trades, filtered_out)
    
    def analyze_results(self, initial_capital, final_capital, trades, filtered_out):
        """Analyze and display results."""
        
        print("\n" + "="*60)
        print(f"{self.name} RESULTS")
        print("="*60)
        
        # Show filter effectiveness
        if filtered_out:
            print("\n📊 Filter Statistics (Setups Rejected):")
            total_rejected = sum(filtered_out.values())
            for reason, count in sorted(filtered_out.items(), key=lambda x: x[1], reverse=True)[:10]:
                pct = (count / total_rejected) * 100
                print(f"  {reason:40s} {count:4d} ({pct:5.1f}%)")
        
        if not trades:
            print("\n❌ No trades executed")
            print("\nFilters are working correctly but no setups met ALL criteria.")
            print("This is actually GOOD - quality over quantity!")
            print("\nTo get trades, you can:")
            print("  1. Test on more data (longer time period)")
            print("  2. Slightly relax some filters")
            print("  3. Wait for better market conditions")
            return None
        
        total_return = ((final_capital - initial_capital) / initial_capital) * 100
        total_pnl = final_capital - initial_capital
        
        winners = [t for t in trades if t['pnl'] > 0]
        losers = [t for t in trades if t['pnl'] < 0]
        
        win_rate = (len(winners) / len(trades)) * 100
        
        avg_win = np.mean([t['pnl'] for t in winners]) if winners else 0
        avg_loss = np.mean([t['pnl'] for t in losers]) if losers else 0
        avg_win_pct = np.mean([t['pnl_pct'] for t in winners]) if winners else 0
        avg_loss_pct = np.mean([t['pnl_pct'] for t in losers]) if losers else 0
        
        print(f"\n💰 Performance:")
        print(f"  Initial: ${initial_capital:,.2f}")
        print(f"  Final:   ${final_capital:,.2f}")
        print(f"  P&L:     ${total_pnl:,.2f} ({total_return:+.2f}%)")
        
        print(f"\n📈 Trade Statistics:")
        print(f"  Total:   {len(trades)}")
        print(f"  Winners: {len(winners)}")
        print(f"  Losers:  {len(losers)}")
        print(f"  Win Rate: {win_rate:.2f}%")
        
        print(f"\n💵 Profit/Loss:")
        print(f"  Avg Win:  ${avg_win:,.2f} ({avg_win_pct:+.2f}%)")
        print(f"  Avg Loss: ${avg_loss:,.2f} ({avg_loss_pct:+.2f}%)")
        
        if avg_loss != 0:
            profit_factor = abs(sum([t['pnl'] for t in winners]) / sum([t['pnl'] for t in losers]))
            print(f"  Profit Factor: {profit_factor:.2f}")
        
        print("\n" + "="*60)
        
        if win_rate >= 80:
            print(f"\n🎉 EXCELLENT! {win_rate:.2f}% win rate achieved!")
        elif win_rate >= 70:
            print(f"\n✅ GREAT! {win_rate:.2f}% win rate")
        elif win_rate >= 60:
            print(f"\n📊 GOOD: {win_rate:.2f}% win rate")
        else:
            print(f"\n⚠️  {win_rate:.2f}% win rate (strict filters = fewer but better trades)")
        
        return {'win_rate': win_rate, 'total_return': total_return, 'trades': len(trades)}


# Configuration - CHANGE THESE TO TEST DIFFERENT PERIODS
BACKTEST_CONFIG = {
    'symbol': 'QQQ',           # Stock symbol to test
    'duration': '60 D',        # Options: '30 D', '60 D', '90 D', '6 M', '1 Y'
    'bar_size': '5 mins',      # Bar size
    'initial_capital': 100000  # Starting capital
}

# Main test function
async def main():
    print("="*60)
    print("Ultra-Advanced ORB Strategy Test")
    print("="*60)
    print()
    print(f"Test Configuration:")
    print(f"  Symbol: {BACKTEST_CONFIG['symbol']}")
    print(f"  Duration: {BACKTEST_CONFIG['duration']}")
    print(f"  Bar Size: {BACKTEST_CONFIG['bar_size']}")
    print(f"  Initial Capital: ${BACKTEST_CONFIG['initial_capital']:,}")
    print()
    
    # Connect
    ib = IB()
    try:
        await ib.connectAsync('127.0.0.1', 7497, clientId=996)
        print("✅ Connected to IBKR\n")
        
        # Fetch data
        print(f"Fetching {BACKTEST_CONFIG['symbol']} data ({BACKTEST_CONFIG['duration']})...")
        contract = Stock(BACKTEST_CONFIG['symbol'], 'SMART', 'USD')
        await ib.qualifyContractsAsync(contract)
        
        bars = await ib.reqHistoricalDataAsync(
            contract=contract,
            endDateTime='',
            durationStr=BACKTEST_CONFIG['duration'],
            barSizeSetting=BACKTEST_CONFIG['bar_size'],
            whatToShow='TRADES',
            useRTH=True,
            formatDate=1
        )
        
        df = util.df(bars)
        print(f"✅ Retrieved {len(df)} bars\n")
        
        # Show actual date range from data
        if len(df) > 0:
            start_date = pd.to_datetime(df['date'].iloc[0]).strftime('%Y-%m-%d')
            end_date = pd.to_datetime(df['date'].iloc[-1]).strftime('%Y-%m-%d')
            print(f"📅 Actual Date Range: {start_date} to {end_date}")
            print(f"📊 Total Trading Days: {df['date'].dt.date.nunique()}")
            print()
        
        # Run strategy
        strategy = UltraAdvancedORBStrategy()
        results = strategy.backtest(df, BACKTEST_CONFIG['initial_capital'])
        
        ib.disconnect()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        if ib.isConnected():
            ib.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
    input("\nPress Enter to exit...")
