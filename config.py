"""
Configuration file for NASDAQ Automated Trading System
"""
from typing import Dict, List
from datetime import time

# ==================== IBKR CONNECTION SETTINGS ====================
IBKR_CONFIG = {
    'host': '127.0.0.1',
    'port': 7497,  # 7497 for Paper Trading, 7496 for Live Trading
    'client_id': 1,
    'account': '',  # Will be auto-detected
}

# ==================== SCANNER SETTINGS ====================
SCANNER_CONFIG = {
    'instrument': 'STK',
    'location_code': 'STK.NASDAQ',
    'scan_code': 'TOP_PERC_GAIN',  # or 'HIGH_OPEN_GAP'
    'num_rows': 50,
    'price_min': 100.0,
    'price_max': 500.0,
    'volume_min': 1_000_000,
    'scan_duration_minutes': 30,  # First 30 minutes after market open
}

# Additional scan filters
SCANNER_FILTERS = [
    {'scan_code': 'TOP_PERC_GAIN'},
    {'scan_code': 'HIGH_OPEN_GAP'},
]

# ==================== TRADING HOURS ====================
TRADING_HOURS = {
    'market_open': time(9, 30),  # EST
    'market_close': time(16, 0),  # EST
    'orb_period_minutes': 15,  # Opening Range period
    'eod_exit_time': time(15, 45),  # Exit all positions before close
    'scan_end_time': time(10, 0),  # Stop scanning after first 30 minutes
}

# ==================== STRATEGY PARAMETERS ====================

# Opening Range Breakout (ORB) Strategy
ORB_CONFIG = {
    'enabled': True,
    'orb_period_minutes': 15,  # First 15 minutes for range
    'entry_timeframe': '5min',  # 5-minute candles for entry signal
    'min_range_size': 0.005,  # Minimum 0.5% range to trade
    'max_range_size': 0.05,  # Maximum 5% range to avoid excessive volatility
}

# VWAP Mean Reversion Strategy
VWAP_CONFIG = {
    'enabled': True,
    'std_dev_entry': 3.0,  # Enter at 3.0 standard deviations
    'std_dev_partial_exit': 1.0,  # Partial exit at 1.0 SD
    'std_dev_final_exit': 0.0,  # Final exit at VWAP (0.0 SD)
    'partial_exit_percentage': 0.5,  # Exit 50% at first target
    'reversal_candle_required': True,  # Require reversal pattern
}

# ==================== RISK MANAGEMENT ====================
RISK_CONFIG = {
    'max_position_size_usd': 10000,  # Maximum $10k per position
    'max_total_exposure_usd': 50000,  # Maximum $50k total exposure
    'max_positions': 5,  # Maximum concurrent positions
    'reward_to_risk_ratio': 2.0,  # 2:1 R:R ratio
    'max_risk_per_trade_usd': 200,  # Max $200 risk per trade
    'max_daily_loss_usd': 500,  # Stop trading after $500 daily loss
    'position_sizing_method': 'fixed_risk',  # 'fixed_risk' or 'fixed_dollar'
}

# ==================== ORDER SETTINGS ====================
ORDER_CONFIG = {
    'order_type': 'LMT',  # 'LMT' or 'MKT'
    'limit_price_offset_pct': 0.001,  # 0.1% offset for limit orders
    'bracket_order': True,  # Always use bracket orders
    'tif': 'DAY',  # Time in force: DAY
    'outside_rth': False,  # Only trade regular trading hours
}

# ==================== BACKTESTING SETTINGS ====================
BACKTEST_CONFIG = {
    'enabled': True,
    'start_date': '2022-12-01',  # Last 30 days
    'end_date': '2025-01-01',
    'initial_capital': 100000,
    'commission_per_share': 0.005,  # $0.005 per share
    'slippage_pct': 0.001,  # 0.1% slippage
    'bar_size': '5 mins',
    'symbols': ['QQQ'],  # Start with QQQ for backtesting
}

# ==================== DATA SETTINGS ====================
DATA_CONFIG = {
    'bar_size': '5 mins',
    'duration': '1 D',  # 1 day of historical data for calculations
    'what_to_show': 'TRADES',
    'use_rth': True,  # Regular trading hours only
    'keep_up_to_date': True,  # Keep data updated in real-time
}

# ==================== LOGGING SETTINGS ====================
LOGGING_CONFIG = {
    'level': 'INFO',  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    'file': 'trading_system.log',
    'max_bytes': 10485760,  # 10MB
    'backup_count': 5,
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
}

# ==================== WATCHLIST ====================
# Always include QQQ for VWAP strategy
WATCHLIST: List[str] = ['QQQ']

# ==================== EXCLUDED SYMBOLS ====================
# Symbols to exclude from trading (e.g., too volatile, illiquid)
EXCLUDED_SYMBOLS: List[str] = []

# ==================== TECHNICAL INDICATOR SETTINGS ====================
INDICATOR_CONFIG = {
    'vwap': {
        'period': 'day',  # Reset VWAP daily
        'std_dev_periods': [1.0, 2.0, 3.0],
    },
    'volume': {
        'ma_period': 20,  # 20-period volume moving average
    },
}

# ==================== ALERT SETTINGS ====================
ALERT_CONFIG = {
    'email_enabled': False,
    'email_on_trade': True,
    'email_on_error': True,
    'email_daily_summary': True,
}

# ==================== SAFETY LIMITS ====================
SAFETY_CONFIG = {
    'max_order_quantity': 1000,  # Max 1000 shares per order
    'min_account_balance': 25000,  # PDT rule - maintain $25k
    'circuit_breaker_loss_pct': 0.02,  # Stop all trading at 2% account loss
    'max_api_errors_per_minute': 10,  # Disconnect if too many errors
}
