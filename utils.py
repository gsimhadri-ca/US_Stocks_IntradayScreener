"""
Utility Functions
Common utilities for logging, time, and helper functions.
"""
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime, time
import pytz


# Set up timezone
EST = pytz.timezone('America/New_York')


def setup_logging(name: str, config: dict) -> logging.Logger:
    """
    Set up logging with file and console handlers.
    
    Args:
        name: Logger name
        config: Logging configuration dictionary
        
    Returns:
        Configured logger
    """
    logger = logging.getLogger(name)
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    logger.setLevel(config['level'])
    
    # Create formatter
    formatter = logging.Formatter(config['format'])
    
    # File handler with rotation - UTF-8 encoding for emojis
    file_handler = RotatingFileHandler(
        config['file'],
        maxBytes=config['max_bytes'],
        backupCount=config['backup_count'],
        encoding='utf-8'  # Fix emoji encoding issues
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Console handler - UTF-8 encoding
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger


def get_est_time() -> datetime:
    """
    Get current time in EST timezone.
    
    Returns:
        Current datetime in EST
    """
    return datetime.now(EST)


def is_market_hours(current_time: datetime = None) -> bool:
    """
    Check if market is currently open.
    
    Args:
        current_time: Time to check (default: current EST time)
        
    Returns:
        True if market is open
    """
    if current_time is None:
        current_time = get_est_time()
    
    # Check if weekday (Monday = 0, Sunday = 6)
    if current_time.weekday() >= 5:  # Saturday or Sunday
        return False
    
    # Market hours: 9:30 AM - 4:00 PM EST
    market_open = time(9, 30)
    market_close = time(16, 0)
    
    current_time_only = current_time.time()
    
    return market_open <= current_time_only <= market_close


def format_price(price: float) -> str:
    """
    Format price with 2 decimal places.
    
    Args:
        price: Price value
        
    Returns:
        Formatted price string
    """
    return f"${price:.2f}"


def format_percentage(value: float) -> str:
    """
    Format percentage value.
    
    Args:
        value: Decimal value (e.g., 0.05 for 5%)
        
    Returns:
        Formatted percentage string
    """
    return f"{value * 100:.2f}%"


def calculate_risk_reward_ratio(entry: float, stop_loss: float, 
                                take_profit: float) -> float:
    """
    Calculate risk-reward ratio.
    
    Args:
        entry: Entry price
        stop_loss: Stop loss price
        take_profit: Take profit price
        
    Returns:
        Risk-reward ratio
    """
    risk = abs(entry - stop_loss)
    reward = abs(take_profit - entry)
    
    if risk == 0:
        return 0.0
    
    return reward / risk


def is_trading_day(date: datetime = None) -> bool:
    """
    Check if given date is a trading day (weekday).
    
    Args:
        date: Date to check (default: today)
        
    Returns:
        True if trading day
    """
    if date is None:
        date = get_est_time()
    
    # Simple check: weekday
    # Note: Doesn't account for market holidays
    return date.weekday() < 5


def round_to_penny(value: float) -> float:
    """
    Round value to nearest penny.
    
    Args:
        value: Value to round
        
    Returns:
        Rounded value
    """
    return round(value, 2)


def shares_to_dollars(shares: int, price: float) -> float:
    """
    Convert shares to dollar value.
    
    Args:
        shares: Number of shares
        price: Price per share
        
    Returns:
        Total dollar value
    """
    return shares * price


def dollars_to_shares(dollars: float, price: float) -> int:
    """
    Convert dollar amount to number of shares.
    
    Args:
        dollars: Dollar amount
        price: Price per share
        
    Returns:
        Number of shares
    """
    if price <= 0:
        return 0
    return int(dollars / price)


# Export logging config for other modules
LOGGING_CONFIG = {
    'level': 'INFO',
    'file': 'trading_system.log',
    'max_bytes': 10485760,
    'backup_count': 5,
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
}
