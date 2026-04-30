"""
Backtesting Module
Backtest trading strategies using VectorBT on historical data.
"""
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import vectorbt as vbt
from ib_insync import IB, Stock, util

from config import BACKTEST_CONFIG, ORB_CONFIG, VWAP_CONFIG, RISK_CONFIG, LOGGING_CONFIG
from utils import setup_logging, EST


class Backtester:
    """
    Backtesting engine for trading strategies using VectorBT.
    """
    
    def __init__(self, ib: IB = None):
        """
        Initialize backtester.
        
        Args:
            ib: Connected IB instance (optional, for fetching data)
        """
        self.ib = ib
        self.logger = setup_logging('Backtester', LOGGING_CONFIG)
        
        self.results: Dict = {}
        self.data_cache: Dict[str, pd.DataFrame] = {}
    
    async def fetch_historical_data(self, symbols: List[str], 
                                   start_date: str, end_date: str,
                                   bar_size: str = '5 mins') -> Dict[str, pd.DataFrame]:
        """
        Fetch historical data for backtesting.
        
        Args:
            symbols: List of stock symbols
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            bar_size: Bar size
            
        Returns:
            Dictionary of symbol -> DataFrame
        """
        data = {}
        
        if not self.ib:
            self.logger.error("IB instance required for data fetching")
            return data
        
        for symbol in symbols:
            try:
                self.logger.info(f"Fetching data for {symbol}...")
                
                contract = Stock(symbol, 'SMART', 'USD')
                await self.ib.qualifyContractsAsync(contract)
                
                # Calculate duration
                start_dt = pd.to_datetime(start_date)
                end_dt = pd.to_datetime(end_date)
                days = (end_dt - start_dt).days
                
                # Format end date for IBKR (YYYYMMDD HH:MM:SS timezone)
                end_datetime_str = end_dt.strftime('%Y%m%d %H:%M:%S') + ' US/Eastern'
                
                # Request data
                bars = await self.ib.reqHistoricalDataAsync(
                    contract=contract,
                    endDateTime=end_datetime_str,
                    durationStr=f'{days} D',
                    barSizeSetting=bar_size,
                    whatToShow='TRADES',
                    useRTH=True,
                    formatDate=1
                )
                
                if bars:
                    df = util.df(bars)
                    df['symbol'] = symbol
                    data[symbol] = df
                    self.logger.info(f"✅ {symbol}: {len(df)} bars")
                else:
                    self.logger.warning(f"No data for {symbol}")
                
            except Exception as e:
                self.logger.error(f"Error fetching data for {symbol}: {e}")
        
        return data
    
    def calculate_vwap_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate VWAP mean reversion signals.
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            DataFrame with signals
        """
        # Calculate VWAP
        df['typical_price'] = (df['high'] + df['low'] + df['close']) / 3
        df['vwap'] = (df['typical_price'] * df['volume']).cumsum() / df['volume'].cumsum()
        
        # Calculate standard deviation
        df['vwap_dev'] = (df['typical_price'] - df['vwap']) ** 2
        df['vwap_var'] = (df['vwap_dev'] * df['volume']).cumsum() / df['volume'].cumsum()
        df['vwap_std'] = np.sqrt(df['vwap_var'])
        
        # Calculate bands
        std_entry = VWAP_CONFIG['std_dev_entry']
        df['upper_band'] = df['vwap'] + (std_entry * df['vwap_std'])
        df['lower_band'] = df['vwap'] - (std_entry * df['vwap_std'])
        
        # Generate signals
        # Long when price touches lower band and closes above it
        df['long_signal'] = (df['low'] <= df['lower_band']) & (df['close'] > df['lower_band'])
        
        # Short when price touches upper band and closes below it
        df['short_signal'] = (df['high'] >= df['upper_band']) & (df['close'] < df['upper_band'])
        
        return df
    
    def calculate_orb_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate Opening Range Breakout signals.
        
        Args:
            df: DataFrame with OHLCV data
            
        Returns:
            DataFrame with signals
        """
        # Group by date
        df['date_only'] = pd.to_datetime(df['date']).dt.date
        df['time_only'] = pd.to_datetime(df['date']).dt.time
        
        # Calculate opening range for each day
        orb_period = ORB_CONFIG['orb_period_minutes']
        
        # Market opens at 9:30
        market_open = pd.to_datetime('09:30:00').time()
        orb_end = (pd.to_datetime('09:30:00') + pd.Timedelta(minutes=orb_period)).time()
        
        # Initialize signals
        df['or_high'] = np.nan
        df['or_low'] = np.nan
        df['long_signal'] = False
        df['short_signal'] = False
        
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
        
        # Generate breakout signals
        # Long: close above OR high
        df['long_signal'] = (df['close'] > df['or_high']) & \
                           (df['close'].shift(1) <= df['or_high'].shift(1))
        
        # Short: close below OR low
        df['short_signal'] = (df['close'] < df['or_low']) & \
                            (df['close'].shift(1) >= df['or_low'].shift(1))
        
        return df
    
    def run_strategy_backtest(self, df: pd.DataFrame, strategy: str) -> Dict:
        """
        Run backtest for a specific strategy.
        
        Args:
            df: DataFrame with price data and signals
            strategy: Strategy name ('ORB' or 'VWAP')
            
        Returns:
            Dictionary with backtest results
        """
        try:
            # Calculate signals
            if strategy == 'ORB':
                df = self.calculate_orb_signals(df)
            elif strategy == 'VWAP':
                df = self.calculate_vwap_signals(df)
            else:
                self.logger.error(f"Unknown strategy: {strategy}")
                return {}
            
            # Create entries and exits
            entries = df['long_signal'].fillna(False).values
            exits = np.zeros(len(df), dtype=bool)
            
            # Simple exit: opposite signal or N bars later
            hold_bars = 20  # Hold for ~20 bars (100 minutes for 5-min bars)
            
            for i in range(len(entries)):
                if entries[i]:
                    # Set exit after hold_bars
                    exit_idx = min(i + hold_bars, len(df) - 1)
                    exits[exit_idx] = True
            
            # Run portfolio simulation
            portfolio = vbt.Portfolio.from_signals(
                close=df['close'],
                entries=entries,
                exits=exits,
                init_cash=BACKTEST_CONFIG['initial_capital'],
                fees=BACKTEST_CONFIG['commission_per_share'],
                slippage=BACKTEST_CONFIG['slippage_pct'],
                freq='5min'
            )
            
            # Calculate metrics
            results = {
                'total_return': portfolio.total_return(),
                'sharpe_ratio': portfolio.sharpe_ratio(),
                'max_drawdown': portfolio.max_drawdown(),
                'win_rate': portfolio.trades.win_rate(),
                'total_trades': portfolio.trades.count(),
                'avg_win': portfolio.trades.winning.pnl.mean() if len(portfolio.trades.winning) > 0 else 0,
                'avg_loss': portfolio.trades.losing.pnl.mean() if len(portfolio.trades.losing) > 0 else 0,
                'profit_factor': abs(portfolio.trades.winning.pnl.sum() / portfolio.trades.losing.pnl.sum()) 
                                if portfolio.trades.losing.pnl.sum() != 0 else 0,
            }
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error in backtest: {e}")
            return {}
    
    async def run_backtest(self, symbols: List[str] = None) -> Dict:
        """
        Run complete backtest for all strategies.
        
        Args:
            symbols: List of symbols (default from config)
            
        Returns:
            Dictionary with all results
        """
        if symbols is None:
            symbols = BACKTEST_CONFIG['symbols']
        
        self.logger.info("="*60)
        self.logger.info("STARTING BACKTEST")
        self.logger.info("="*60)
        self.logger.info(f"Symbols: {symbols}")
        self.logger.info(f"Period: {BACKTEST_CONFIG['start_date']} to {BACKTEST_CONFIG['end_date']}")
        self.logger.info(f"Initial Capital: ${BACKTEST_CONFIG['initial_capital']:,}")
        self.logger.info("="*60)
        
        # Fetch data
        data = await self.fetch_historical_data(
            symbols=symbols,
            start_date=BACKTEST_CONFIG['start_date'],
            end_date=BACKTEST_CONFIG['end_date'],
            bar_size=BACKTEST_CONFIG['bar_size']
        )
        
        if not data:
            self.logger.error("No data fetched, cannot run backtest")
            return {}
        
        # Run backtests
        all_results = {}
        
        for symbol, df in data.items():
            self.logger.info(f"\n{'='*60}")
            self.logger.info(f"Backtesting {symbol}")
            self.logger.info(f"{'='*60}")
            
            symbol_results = {}
            
            # Test ORB strategy
            if ORB_CONFIG['enabled']:
                self.logger.info("Running ORB strategy...")
                orb_results = self.run_strategy_backtest(df.copy(), 'ORB')
                symbol_results['ORB'] = orb_results
                
                if orb_results:
                    self.logger.info(f"ORB Results:")
                    self.logger.info(f"  Total Return: {orb_results['total_return']*100:.2f}%")
                    self.logger.info(f"  Sharpe Ratio: {orb_results['sharpe_ratio']:.2f}")
                    self.logger.info(f"  Max Drawdown: {orb_results['max_drawdown']*100:.2f}%")
                    self.logger.info(f"  Win Rate: {orb_results['win_rate']*100:.2f}%")
                    self.logger.info(f"  Total Trades: {orb_results['total_trades']}")
            
            # Test VWAP strategy
            if VWAP_CONFIG['enabled']:
                self.logger.info("Running VWAP strategy...")
                vwap_results = self.run_strategy_backtest(df.copy(), 'VWAP')
                symbol_results['VWAP'] = vwap_results
                
                if vwap_results:
                    self.logger.info(f"VWAP Results:")
                    self.logger.info(f"  Total Return: {vwap_results['total_return']*100:.2f}%")
                    self.logger.info(f"  Sharpe Ratio: {vwap_results['sharpe_ratio']:.2f}")
                    self.logger.info(f"  Max Drawdown: {vwap_results['max_drawdown']*100:.2f}%")
                    self.logger.info(f"  Win Rate: {vwap_results['win_rate']*100:.2f}%")
                    self.logger.info(f"  Total Trades: {vwap_results['total_trades']}")
            
            all_results[symbol] = symbol_results
        
        self.logger.info("\n" + "="*60)
        self.logger.info("BACKTEST COMPLETE")
        self.logger.info("="*60)
        
        self.results = all_results
        return all_results
    
    def generate_report(self, output_file: str = 'backtest_report.txt'):
        """
        Generate a detailed backtest report.
        
        Args:
            output_file: Output file path
        """
        if not self.results:
            self.logger.warning("No results to report")
            return
        
        with open(output_file, 'w') as f:
            f.write("="*80 + "\n")
            f.write("BACKTEST REPORT\n")
            f.write("="*80 + "\n")
            f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Period: {BACKTEST_CONFIG['start_date']} to {BACKTEST_CONFIG['end_date']}\n")
            f.write(f"Initial Capital: ${BACKTEST_CONFIG['initial_capital']:,}\n")
            f.write("="*80 + "\n\n")
            
            for symbol, strategies in self.results.items():
                f.write(f"\n{symbol}\n")
                f.write("-"*80 + "\n")
                
                for strategy_name, results in strategies.items():
                    if results:
                        f.write(f"\n{strategy_name} Strategy:\n")
                        f.write(f"  Total Return: {results['total_return']*100:.2f}%\n")
                        f.write(f"  Sharpe Ratio: {results['sharpe_ratio']:.2f}\n")
                        f.write(f"  Max Drawdown: {results['max_drawdown']*100:.2f}%\n")
                        f.write(f"  Win Rate: {results['win_rate']*100:.2f}%\n")
                        f.write(f"  Total Trades: {results['total_trades']}\n")
                        f.write(f"  Avg Win: ${results['avg_win']:.2f}\n")
                        f.write(f"  Avg Loss: ${results['avg_loss']:.2f}\n")
                        f.write(f"  Profit Factor: {results['profit_factor']:.2f}\n")
        
        self.logger.info(f"✅ Report saved to {output_file}")


# Standalone backtest runner
async def run_backtest_standalone():
    """Run backtest without live connection."""
    from ib_insync import IB
    
    # Connect to IBKR
    ib = IB()
    await ib.connectAsync('127.0.0.1', 7497, clientId=998)
    
    # Create backtester
    backtester = Backtester(ib)
    
    # Run backtest
    results = await backtester.run_backtest()
    
    # Generate report
    backtester.generate_report()
    
    # Disconnect
    ib.disconnect()


if __name__ == "__main__":
    import asyncio
    asyncio.run(run_backtest_standalone())
