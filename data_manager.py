"""
Data Manager
Handles historical and real-time market data from Interactive Brokers.
"""
import logging
import pandas as pd
from typing import Optional, List
from datetime import datetime, timedelta
from ib_insync import IB, Contract, BarDataList, util

from config import DATA_CONFIG, LOGGING_CONFIG
from utils import setup_logging


class DataManager:
    """
    Manages market data retrieval and caching.
    """
    
    def __init__(self, ib: IB):
        """
        Initialize data manager.
        
        Args:
            ib: Connected IB instance
        """
        self.ib = ib
        self.logger = setup_logging('DataManager', LOGGING_CONFIG)
        
        # Cache for historical bars
        self.bars_cache: dict = {}
        self.cache_expiry: dict = {}
        self.cache_duration_seconds = 60  # Cache for 1 minute
    
    async def get_bars(self, contract: Contract, bar_size: str = None,
                      duration: str = None, end_datetime: str = '',
                      use_rth: bool = True, what_to_show: str = 'TRADES') -> Optional[pd.DataFrame]:
        """
        Get historical bars for a contract.
        
        Args:
            contract: Trading contract
            bar_size: Bar size (e.g., '5 mins', '1 hour')
            duration: Duration string (e.g., '1 D', '2 W')
            end_datetime: End datetime (empty string for current)
            use_rth: Use regular trading hours only
            what_to_show: Data type to show
            
        Returns:
            DataFrame with OHLCV data or None
        """
        try:
            # Use defaults from config if not provided
            if bar_size is None:
                bar_size = DATA_CONFIG['bar_size']
            if duration is None:
                duration = DATA_CONFIG['duration']
            
            symbol = contract.symbol
            cache_key = f"{symbol}_{bar_size}_{duration}"
            
            # Check cache
            if cache_key in self.bars_cache:
                if datetime.now() < self.cache_expiry.get(cache_key, datetime.min):
                    self.logger.debug(f"Using cached data for {symbol}")
                    return self.bars_cache[cache_key]
            
            # Request historical data
            self.logger.debug(f"Requesting bars for {symbol}: {bar_size}, {duration}")
            
            bars = await self.ib.reqHistoricalDataAsync(
                contract=contract,
                endDateTime=end_datetime,
                durationStr=duration,
                barSizeSetting=bar_size,
                whatToShow=what_to_show,
                useRTH=use_rth,
                formatDate=1
            )
            
            if not bars:
                self.logger.warning(f"No bars returned for {symbol}")
                return None
            
            # Convert to DataFrame
            df = util.df(bars)
            
            if df.empty:
                self.logger.warning(f"Empty DataFrame for {symbol}")
                return None
            
            # Cache the data
            self.bars_cache[cache_key] = df
            self.cache_expiry[cache_key] = datetime.now() + timedelta(seconds=self.cache_duration_seconds)
            
            self.logger.debug(f"Retrieved {len(df)} bars for {symbol}")
            return df
            
        except Exception as e:
            self.logger.error(f"Error getting bars for {contract.symbol}: {e}")
            return None
    
    async def get_realtime_bars(self, contract: Contract, bar_size: int = 5,
                               what_to_show: str = 'TRADES',
                               use_rth: bool = True) -> Optional[BarDataList]:
        """
        Subscribe to real-time bars.
        
        Args:
            contract: Trading contract
            bar_size: Bar size in seconds (5, 10, 15, 30, or 60)
            what_to_show: Data type
            use_rth: Use regular trading hours only
            
        Returns:
            BarDataList or None
        """
        try:
            bars = self.ib.reqRealTimeBars(
                contract=contract,
                barSize=bar_size,
                whatToShow=what_to_show,
                useRTH=use_rth
            )
            
            return bars
            
        except Exception as e:
            self.logger.error(f"Error subscribing to real-time bars: {e}")
            return None
    
    def clear_cache(self):
        """Clear the data cache."""
        self.bars_cache.clear()
        self.cache_expiry.clear()
        self.logger.info("Data cache cleared")
    
    def clear_expired_cache(self):
        """Remove expired items from cache."""
        now = datetime.now()
        expired_keys = [k for k, v in self.cache_expiry.items() if v < now]
        
        for key in expired_keys:
            del self.bars_cache[key]
            del self.cache_expiry[key]
        
        if expired_keys:
            self.logger.debug(f"Cleared {len(expired_keys)} expired cache entries")
