"""
Multi-Symbol NASDAQ Strategy
Scan and backtest multiple NASDAQ stocks automatically
"""
import pandas as pd
import numpy as np
from datetime import datetime, time
from ib_insync import IB, Stock, util
import asyncio

# ==================== CONFIGURATION ====================

# OPTION 1: Specify your own list of NASDAQ stocks
CUSTOM_SYMBOLS = [
    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'TSLA', 'NVDA', 'AMD',
    'INTC', 'NFLX', 'ADBE', 'PYPL', 'CSCO', 'AVGO', 'QCOM', 'TXN'
]

# OPTION 2: Use scanner to find stocks automatically
USE_SCANNER = True  # Set to True to auto-scan NASDAQ stocks
SCANNER_CRITERIA = {
    'price_min': 20,          # Minimum price
    'price_max': 500,         # Maximum price
    'volume_min': 1_000_000,  # Minimum daily volume
    'max_stocks': 20          # How many stocks to test
}

# Backtest settings
BACKTEST_CONFIG = {
    'duration': '60 D',       # Test period
    'bar_size': '5 mins',     # Bar size
    'initial_capital': 100000,
    'max_capital_per_stock': 20000  # Max $20k per stock
}

# Strategy mode
STRATEGY_MODE = 'balanced'  # aggressive, balanced, conservative, ultra_strict

MODE_SETTINGS = {
    'aggressive': {
        'require_pullback': False,
        'volume_multiplier': 1.3,
        'max_distance_from_or': 0.005,
        'trend_strength_threshold': 0.002,
        'time_start': time(9, 45),
        'time_end': time(15, 0),
        'reward_risk_ratio': 2.5,
    },
    'balanced': {
        'require_pullback': True,
        'volume_multiplier': 1.5,
        'max_distance_from_or': 0.003,
        'trend_strength_threshold': 0.003,
        'time_start': time(10, 0),
        'time_end': time(14, 30),
        'reward_risk_ratio': 3.0,
    },
    'conservative': {
        'require_pullback': True,
        'volume_multiplier': 1.8,
        'max_distance_from_or': 0.002,
        'trend_strength_threshold': 0.004,
        'time_start': time(10, 15),
        'time_end': time(13, 30),
        'reward_risk_ratio': 3.5,
    },
}


class MultiSymbolNASDAQStrategy:
    """Trade multiple NASDAQ stocks with ORB strategy."""
    
    def __init__(self, ib, mode='balanced'):
        self.ib = ib
        self.mode = mode
        self.settings = MODE_SETTINGS[mode]
        self.results = {}
        
    async def scan_nasdaq_stocks(self):
        """Scan NASDAQ for tradeable stocks."""
        print("🔍 Scanning NASDAQ stocks...")
        print(f"   Criteria: ${SCANNER_CRITERIA['price_min']}-${SCANNER_CRITERIA['price_max']}, "
              f"Volume > {SCANNER_CRITERIA['volume_min']:,}")
        
        from ib_insync import ScannerSubscription
        
        try:
            # Create scanner subscription
            sub = ScannerSubscription(
                instrument='STK',
                locationCode='STK.NASDAQ',
                scanCode='TOP_PERC_GAIN',
                numberOfRows=SCANNER_CRITERIA['max_stocks'] * 3  # Get extra to filter
            )
            
            sub.abovePrice = SCANNER_CRITERIA['price_min']
            sub.belowPrice = SCANNER_CRITERIA['price_max']
            sub.aboveVolume = int(SCANNER_CRITERIA['volume_min'] / 100)
            
            # Run scan
            scan_data = self.ib.reqScannerData(sub)
            await asyncio.sleep(3)
            
            symbols = []
            for item in scan_data[:SCANNER_CRITERIA['max_stocks']]:
                symbols.append(item.contractDetails.contract.symbol)
            
            self.ib.cancelScannerSubscription(sub)
            
            print(f"✅ Found {len(symbols)} stocks: {symbols[:10]}{'...' if len(symbols) > 10 else ''}")
            return symbols
            
        except Exception as e:
            print(f"⚠️  Scanner error: {e}")
            print("   Falling back to custom symbol list")
            return CUSTOM_SYMBOLS[:SCANNER_CRITERIA['max_stocks']]
    
    async def fetch_data(self, symbol):
        """Fetch historical data for a symbol."""
        try:
            contract = Stock(symbol, 'SMART', 'USD')
            await self.ib.qualifyContractsAsync(contract)
            
            bars = await self.ib.reqHistoricalDataAsync(
                contract=contract,
                endDateTime='',
                durationStr=BACKTEST_CONFIG['duration'],
                barSizeSetting=BACKTEST_CONFIG['bar_size'],
                whatToShow='TRADES',
                useRTH=True,
                formatDate=1,
                timeout=30
            )
            
            if bars and len(bars) > 0:
                return util.df(bars)
            return None
            
        except Exception as e:
            print(f"   ⚠️  {symbol}: {str(e)[:50]}")
            return None
    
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
        
        if or_range_pct < 0.003 or or_range_pct > 0.015:
            return None
        
        return {'high': or_high, 'low': or_low, 'mid': or_mid}
    
    def check_entry(self, df, idx, or_data):
        """Check entry conditions."""
        row = df.iloc[idx]
        
        if row['close'] <= or_data['high']:
            return False
        
        # Pullback check
        if self.settings['require_pullback']:
            found_breakout = False
            pullback_found = False
            
            for i in range(max(0, idx-10), idx):
                bar = df.iloc[i]
                if bar['high'] > or_data['high']:
                    found_breakout = True
                if found_breakout and bar['low'] < or_data['high']:
                    pullback_found = True
                    break
            
            if not found_breakout or not pullback_found:
                return False
        
        # Distance check
        distance = (row['close'] - or_data['high']) / or_data['high']
        if distance > self.settings['max_distance_from_or']:
            return False
        
        # Volume, trend, time checks
        if row['volume'] < row['volume_ma'] * self.settings['volume_multiplier']:
            return False
        
        if row['trend'] != 1 or row['trend_strength'] < self.settings['trend_strength_threshold']:
            return False
        
        entry_time = row['date'].time()
        if entry_time < self.settings['time_start'] or entry_time > self.settings['time_end']:
            return False
        
        return True
    
    def backtest_symbol(self, symbol, df):
        """Backtest strategy on a single symbol."""
        df = self.calculate_indicators(df)
        df['date'] = pd.to_datetime(df['date'])
        
        capital = BACKTEST_CONFIG['max_capital_per_stock']
        trades = []
        position = 0
        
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
                    if not self.check_entry(day_df, i, or_data):
                        continue
                    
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
                        exit_reason = 'SL'
                    elif row['high'] >= take_profit:
                        exit_price = take_profit
                        exit_reason = 'TP'
                    elif i - entry_idx > 30:
                        exit_price = row['close']
                        exit_reason = 'Time'
                    elif row['date'].time() >= time(15, 45):
                        exit_price = row['close']
                        exit_reason = 'EOD'
                    
                    if exit_price:
                        pnl = (exit_price - entry_price) * position
                        capital += pnl
                        trades.append({'pnl': pnl, 'reason': exit_reason})
                        position = 0
        
        return {
            'symbol': symbol,
            'trades': len(trades),
            'winners': len([t for t in trades if t['pnl'] > 0]),
            'losers': len([t for t in trades if t['pnl'] < 0]),
            'total_pnl': sum(t['pnl'] for t in trades),
            'win_rate': (len([t for t in trades if t['pnl'] > 0]) / len(trades) * 100) if trades else 0
        }
    
    async def run_multi_symbol_backtest(self, symbols):
        """Run backtest on multiple symbols."""
        print(f"\n{'='*60}")
        print(f"Multi-Symbol NASDAQ Backtest - {self.mode.upper()} Mode")
        print(f"{'='*60}")
        print(f"Testing {len(symbols)} stocks")
        print(f"Period: {BACKTEST_CONFIG['duration']}")
        print(f"{'='*60}\n")
        
        all_results = []
        
        for i, symbol in enumerate(symbols, 1):
            print(f"[{i}/{len(symbols)}] {symbol}...", end=' ')
            
            df = await self.fetch_data(symbol)
            
            if df is None or len(df) < 100:
                print("❌ Insufficient data")
                continue
            
            result = self.backtest_symbol(symbol, df)
            all_results.append(result)
            
            if result['trades'] > 0:
                print(f"✅ {result['trades']} trades, {result['win_rate']:.0f}% WR, "
                      f"P&L: ${result['total_pnl']:,.0f}")
            else:
                print("⚠️  No trades")
            
            # Small delay to avoid pacing violations
            await asyncio.sleep(0.5)
        
        return all_results
    
    def analyze_multi_symbol_results(self, results):
        """Analyze results across all symbols."""
        print(f"\n{'='*60}")
        print("MULTI-SYMBOL RESULTS SUMMARY")
        print(f"{'='*60}\n")
        
        # Filter stocks with trades
        traded = [r for r in results if r['trades'] > 0]
        
        if not traded:
            print("❌ No trades across all symbols")
            print("\nSuggestions:")
            print("  • Try 'aggressive' mode")
            print("  • Test longer period")
            print("  • Check different stocks")
            return
        
        # Overall statistics
        total_trades = sum(r['trades'] for r in traded)
        total_winners = sum(r['winners'] for r in traded)
        total_losers = sum(r['losers'] for r in traded)
        total_pnl = sum(r['total_pnl'] for r in traded)
        overall_wr = (total_winners / total_trades * 100) if total_trades > 0 else 0
        
        print(f"📊 Overall Performance:")
        print(f"  Stocks Tested: {len(results)}")
        print(f"  Stocks with Trades: {len(traded)}")
        print(f"  Total Trades: {total_trades}")
        print(f"  Winners: {total_winners}")
        print(f"  Losers: {total_losers}")
        print(f"  Win Rate: {overall_wr:.1f}%")
        print(f"  Total P&L: ${total_pnl:,.2f}")
        
        # Top performers
        print(f"\n🏆 Top 5 Performers:")
        sorted_results = sorted(traded, key=lambda x: x['total_pnl'], reverse=True)
        for i, r in enumerate(sorted_results[:5], 1):
            print(f"  {i}. {r['symbol']:6s} - {r['trades']} trades, {r['win_rate']:.0f}% WR, "
                  f"${r['total_pnl']:,.0f}")
        
        # Worst performers
        if len(traded) > 5:
            print(f"\n📉 Bottom 3:")
            for i, r in enumerate(sorted_results[-3:], 1):
                print(f"  {i}. {r['symbol']:6s} - {r['trades']} trades, {r['win_rate']:.0f}% WR, "
                      f"${r['total_pnl']:,.0f}")
        
        print(f"\n{'='*60}")
        
        if overall_wr >= 70:
            print(f"✅ GREAT! {overall_wr:.1f}% overall win rate")
        elif overall_wr >= 60:
            print(f"📊 GOOD: {overall_wr:.1f}% overall win rate")
        else:
            print(f"⚠️  {overall_wr:.1f}% win rate - try different mode or stocks")


async def main():
    print("="*60)
    print("Multi-Symbol NASDAQ Strategy Backtest")
    print("="*60)
    print()
    
    ib = IB()
    try:
        await ib.connectAsync('127.0.0.1', 7497, clientId=994, timeout=20)
        print("✅ Connected to IBKR\n")
        
        # Get symbols
        strategy = MultiSymbolNASDAQStrategy(ib, mode=STRATEGY_MODE)
        
        if USE_SCANNER:
            symbols = await strategy.scan_nasdaq_stocks()
        else:
            symbols = CUSTOM_SYMBOLS[:SCANNER_CRITERIA['max_stocks']]
            print(f"📋 Using custom list: {len(symbols)} stocks")
        
        if not symbols:
            print("❌ No symbols to test")
            return
        
        # Run backtest
        results = await strategy.run_multi_symbol_backtest(symbols)
        
        # Analyze
        strategy.analyze_multi_symbol_results(results)
        
        ib.disconnect()
        print("\n✅ Disconnected from IBKR")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        if ib.isConnected():
            ib.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
    input("\nPress Enter to exit...")
