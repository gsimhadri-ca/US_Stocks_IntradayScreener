"""
Simple Backtest Runner
Tests strategies on recent historical data with proper date formatting
"""
import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from ib_insync import IB, Stock, util

print("="*60)
print("NASDAQ Trading System - Simple Backtest")
print("="*60)
print()

# Configuration
SYMBOL = 'QQQ'
DAYS_BACK = 30
INITIAL_CAPITAL = 100000

async def fetch_data(ib, symbol, days):
    """Fetch historical data from IBKR."""
    print(f"Fetching {days} days of data for {symbol}...")
    
    try:
        # Create contract
        contract = Stock(symbol, 'SMART', 'USD')
        await ib.qualifyContractsAsync(contract)
        
        # Request historical data - use empty string for current time
        bars = await ib.reqHistoricalDataAsync(
            contract=contract,
            endDateTime='',  # Empty string = now
            durationStr=f'{days} D',
            barSizeSetting='5 mins',
            whatToShow='TRADES',
            useRTH=True,  # Regular trading hours only
            formatDate=1
        )
        
        if bars:
            df = util.df(bars)
            print(f"✅ Retrieved {len(df)} bars")
            return df
        else:
            print("❌ No data returned")
            return None
            
    except Exception as e:
        print(f"❌ Error fetching data: {e}")
        return None

def calculate_orb_signals(df):
    """Calculate ORB strategy signals."""
    print("\nCalculating ORB signals...")
    
    # Group by date
    df['date_only'] = pd.to_datetime(df['date']).dt.date
    df['time_only'] = pd.to_datetime(df['date']).dt.time
    
    # Market opens at 9:30
    market_open = pd.to_datetime('09:30:00').time()
    orb_end = pd.to_datetime('09:45:00').time()  # 15 min OR
    
    # Initialize signals
    df['or_high'] = np.nan
    df['or_low'] = np.nan
    df['signal'] = 0
    
    for date in df['date_only'].unique():
        # Get opening range bars
        mask = (df['date_only'] == date) & \
               (df['time_only'] >= market_open) & \
               (df['time_only'] < orb_end)
        
        or_bars = df[mask]
        
        if len(or_bars) > 0:
            or_high = or_bars['high'].max()
            or_low = or_bars['low'].min()
            
            # Set OR levels for this day
            day_mask = df['date_only'] == date
            df.loc[day_mask, 'or_high'] = or_high
            df.loc[day_mask, 'or_low'] = or_low
    
    # Generate signals: 1 = long when close > OR high
    df['signal'] = 0
    df.loc[df['close'] > df['or_high'], 'signal'] = 1
    
    # Count signals
    signals = (df['signal'] == 1).sum()
    print(f"   Found {signals} ORB breakout signals")
    
    return df

def simple_backtest(df, initial_capital):
    """Run a simple backtest."""
    print("\nRunning backtest...")
    
    capital = initial_capital
    position = 0
    entry_price = 0
    trades = []
    
    for i in range(1, len(df)):
        row = df.iloc[i]
        
        # Entry signal
        if row['signal'] == 1 and position == 0:
            # Calculate position size (risk $200)
            risk = 200
            or_mid = (row['or_high'] + row['or_low']) / 2
            risk_per_share = row['close'] - or_mid
            
            if risk_per_share > 0:
                shares = int(risk / risk_per_share)
                shares = min(shares, 1000)  # Max 1000 shares
                
                if shares > 0:
                    position = shares
                    entry_price = row['close']
                    entry_date = row['date']
                    
                    # Set targets
                    stop_loss = or_mid
                    take_profit = entry_price + (2 * risk_per_share)
        
        # Exit management
        elif position > 0:
            exit_reason = None
            exit_price = None
            
            # Check stop loss
            if row['low'] <= stop_loss:
                exit_price = stop_loss
                exit_reason = 'Stop Loss'
            
            # Check take profit
            elif row['high'] >= take_profit:
                exit_price = take_profit
                exit_reason = 'Take Profit'
            
            # Check time stop (hold max 20 bars = 100 minutes)
            elif i - df[df['date'] == entry_date].index[0] > 20:
                exit_price = row['close']
                exit_reason = 'Time Stop'
            
            # Execute exit
            if exit_price:
                pnl = (exit_price - entry_price) * position
                capital += pnl
                
                trades.append({
                    'entry': entry_price,
                    'exit': exit_price,
                    'shares': position,
                    'pnl': pnl,
                    'reason': exit_reason
                })
                
                position = 0
    
    return capital, trades

def analyze_results(initial_capital, final_capital, trades):
    """Analyze backtest results."""
    print("\n" + "="*60)
    print("BACKTEST RESULTS")
    print("="*60)
    
    if not trades:
        print("\n❌ No trades executed")
        return
    
    total_return = ((final_capital - initial_capital) / initial_capital) * 100
    total_pnl = final_capital - initial_capital
    
    winners = [t for t in trades if t['pnl'] > 0]
    losers = [t for t in trades if t['pnl'] < 0]
    
    win_rate = (len(winners) / len(trades)) * 100 if trades else 0
    
    avg_win = np.mean([t['pnl'] for t in winners]) if winners else 0
    avg_loss = np.mean([t['pnl'] for t in losers]) if losers else 0
    
    print(f"\nCapital:")
    print(f"  Initial: ${initial_capital:,.2f}")
    print(f"  Final:   ${final_capital:,.2f}")
    print(f"  P&L:     ${total_pnl:,.2f} ({total_return:+.2f}%)")
    
    print(f"\nTrades:")
    print(f"  Total:   {len(trades)}")
    print(f"  Winners: {len(winners)}")
    print(f"  Losers:  {len(losers)}")
    print(f"  Win Rate: {win_rate:.1f}%")
    
    print(f"\nAverage Trade:")
    print(f"  Avg Win:  ${avg_win:,.2f}")
    print(f"  Avg Loss: ${avg_loss:,.2f}")
    
    if avg_loss != 0:
        profit_factor = abs(sum([t['pnl'] for t in winners]) / sum([t['pnl'] for t in losers]))
        print(f"  Profit Factor: {profit_factor:.2f}")
    
    print(f"\nTrade Details:")
    for i, trade in enumerate(trades[-10:], 1):  # Last 10 trades
        sign = "+" if trade['pnl'] > 0 else ""
        print(f"  Trade {i}: Entry=${trade['entry']:.2f}, Exit=${trade['exit']:.2f}, "
              f"P&L={sign}${trade['pnl']:.2f} ({trade['reason']})")
    
    print("\n" + "="*60)

async def main():
    """Main backtest function."""
    print(f"Symbol: {SYMBOL}")
    print(f"Period: Last {DAYS_BACK} days")
    print(f"Initial Capital: ${INITIAL_CAPITAL:,.2f}")
    print()
    
    # Connect to IBKR
    print("Connecting to IBKR...")
    ib = IB()
    
    try:
        await ib.connectAsync('127.0.0.1', 7497, clientId=998)
        print("✅ Connected to IBKR\n")
        
        # Fetch data
        df = await fetch_data(ib, SYMBOL, DAYS_BACK)
        
        if df is None or len(df) == 0:
            print("\n❌ Cannot run backtest without data")
            return
        
        # Calculate signals
        df = calculate_orb_signals(df)
        
        # Run backtest
        final_capital, trades = simple_backtest(df, INITIAL_CAPITAL)
        
        # Analyze results
        analyze_results(INITIAL_CAPITAL, final_capital, trades)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
    
    finally:
        if ib.isConnected():
            ib.disconnect()
            print("\nDisconnected from IBKR")

if __name__ == "__main__":
    asyncio.run(main())
    input("\nPress Enter to exit...")
