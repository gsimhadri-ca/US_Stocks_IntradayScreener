"""
Risk Manager
Handles position sizing, risk limits, and portfolio risk management.
"""
import logging
from typing import Dict, Optional
from ib_insync import IB, Position
from datetime import datetime

from config import RISK_CONFIG, SAFETY_CONFIG, LOGGING_CONFIG
from utils import setup_logging


class RiskManager:
    """
    Manages trading risk including position sizing, exposure limits, and P&L tracking.
    """
    
    def __init__(self, ib: IB):
        """
        Initialize risk manager.
        
        Args:
            ib: Connected IB instance
        """
        self.ib = ib
        self.logger = setup_logging('RiskManager', LOGGING_CONFIG)
        
        self.initial_capital: float = 0.0
        self.daily_start_value: float = 0.0
        self.positions_count: int = 0
        self.total_exposure: float = 0.0
    
    async def initialize(self):
        """Initialize risk manager with account data."""
        try:
            # Get account summary
            await self.ib.reqAccountSummaryAsync()
            await self.ib.sleepAsync(2)
            
            account_value = self.get_account_value()
            
            self.initial_capital = account_value
            self.daily_start_value = account_value
            
            self.logger.info(f"💰 Initial Account Value: ${account_value:,.2f}")
            
        except Exception as e:
            self.logger.error(f"Error initializing risk manager: {e}")
            # Set default values
            self.initial_capital = 100000
            self.daily_start_value = 100000
    
    def get_account_value(self) -> float:
        """
        Get current account value.
        
        Returns:
            Total account value in USD
        """
        try:
            account_values = self.ib.accountValues()
            
            for item in account_values:
                if item.tag == 'NetLiquidation' and item.currency == 'USD':
                    return float(item.value)
            
            # Fallback
            return self.initial_capital
            
        except Exception as e:
            self.logger.error(f"Error getting account value: {e}")
            return self.initial_capital
    
    def get_buying_power(self) -> float:
        """
        Get available buying power.
        
        Returns:
            Available buying power in USD
        """
        try:
            account_values = self.ib.accountValues()
            
            for item in account_values:
                if item.tag == 'BuyingPower' and item.currency == 'USD':
                    return float(item.value)
            
            return 0.0
            
        except Exception as e:
            self.logger.error(f"Error getting buying power: {e}")
            return 0.0
    
    def get_daily_pnl(self) -> float:
        """
        Get daily profit/loss.
        
        Returns:
            Daily P&L in USD
        """
        try:
            current_value = self.get_account_value()
            daily_pnl = current_value - self.daily_start_value
            return daily_pnl
            
        except Exception as e:
            self.logger.error(f"Error calculating daily P&L: {e}")
            return 0.0
    
    def calculate_position_size(self, entry_price: float, stop_loss: float,
                               max_risk: float = None) -> int:
        """
        Calculate position size based on risk parameters.
        
        Args:
            entry_price: Entry price per share
            stop_loss: Stop loss price per share
            max_risk: Maximum risk in USD (default from config)
            
        Returns:
            Number of shares to trade
        """
        try:
            if max_risk is None:
                max_risk = RISK_CONFIG['max_risk_per_trade_usd']
            
            # Calculate risk per share
            risk_per_share = abs(entry_price - stop_loss)
            
            if risk_per_share <= 0:
                self.logger.warning("Invalid risk per share, returning 0")
                return 0
            
            # Calculate shares based on risk
            shares = int(max_risk / risk_per_share)
            
            # Apply position size limits
            max_shares = int(RISK_CONFIG['max_position_size_usd'] / entry_price)
            shares = min(shares, max_shares)
            
            # Apply safety limits
            shares = min(shares, SAFETY_CONFIG['max_order_quantity'])
            
            # Ensure minimum viable position
            if shares * entry_price < 100:  # Minimum $100 position
                return 0
            
            self.logger.debug(f"Position size: {shares} shares @ ${entry_price:.2f}, "
                            f"Risk: ${shares * risk_per_share:.2f}")
            
            return shares
            
        except Exception as e:
            self.logger.error(f"Error calculating position size: {e}")
            return 0
    
    def can_open_new_position(self) -> bool:
        """
        Check if we can open a new position based on risk limits.
        
        Returns:
            True if new position is allowed
        """
        try:
            # Check max positions limit
            positions = self.ib.positions()
            active_positions = len([p for p in positions if p.position != 0])
            
            if active_positions >= RISK_CONFIG['max_positions']:
                self.logger.debug(f"Max positions reached: {active_positions}/{RISK_CONFIG['max_positions']}")
                return False
            
            # Check total exposure
            total_exposure = sum(abs(p.position * p.avgCost) for p in positions)
            
            if total_exposure >= RISK_CONFIG['max_total_exposure_usd']:
                self.logger.debug(f"Max exposure reached: ${total_exposure:.2f}")
                return False
            
            # Check daily loss limit
            daily_pnl = self.get_daily_pnl()
            if abs(daily_pnl) >= RISK_CONFIG['max_daily_loss_usd']:
                self.logger.warning(f"Daily loss limit reached: ${daily_pnl:.2f}")
                return False
            
            # Check buying power
            buying_power = self.get_buying_power()
            if buying_power < 1000:  # Minimum $1k buying power
                self.logger.warning(f"Insufficient buying power: ${buying_power:.2f}")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error checking position limits: {e}")
            return False
    
    def get_position_exposure(self, symbol: str) -> float:
        """
        Get current exposure for a symbol.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Total exposure in USD
        """
        try:
            positions = self.ib.positions()
            
            for position in positions:
                if position.contract.symbol == symbol:
                    return abs(position.position * position.avgCost)
            
            return 0.0
            
        except Exception as e:
            self.logger.error(f"Error getting position exposure: {e}")
            return 0.0
    
    def get_risk_metrics(self) -> Dict:
        """
        Get current risk metrics summary.
        
        Returns:
            Dictionary with risk metrics
        """
        try:
            positions = self.ib.positions()
            active_positions = len([p for p in positions if p.position != 0])
            total_exposure = sum(abs(p.position * p.avgCost) for p in positions)
            
            account_value = self.get_account_value()
            daily_pnl = self.get_daily_pnl()
            buying_power = self.get_buying_power()
            
            return {
                'account_value': account_value,
                'daily_pnl': daily_pnl,
                'daily_pnl_pct': (daily_pnl / self.daily_start_value * 100) if self.daily_start_value > 0 else 0,
                'buying_power': buying_power,
                'active_positions': active_positions,
                'total_exposure': total_exposure,
                'exposure_pct': (total_exposure / account_value * 100) if account_value > 0 else 0,
                'max_positions': RISK_CONFIG['max_positions'],
                'max_exposure': RISK_CONFIG['max_total_exposure_usd'],
            }
            
        except Exception as e:
            self.logger.error(f"Error getting risk metrics: {e}")
            return {}
    
    def log_risk_summary(self):
        """Log current risk metrics."""
        metrics = self.get_risk_metrics()
        
        self.logger.info("="*60)
        self.logger.info("RISK SUMMARY")
        self.logger.info("="*60)
        self.logger.info(f"Account Value: ${metrics.get('account_value', 0):,.2f}")
        self.logger.info(f"Daily P&L: ${metrics.get('daily_pnl', 0):,.2f} "
                        f"({metrics.get('daily_pnl_pct', 0):.2f}%)")
        self.logger.info(f"Buying Power: ${metrics.get('buying_power', 0):,.2f}")
        self.logger.info(f"Active Positions: {metrics.get('active_positions', 0)}/"
                        f"{metrics.get('max_positions', 0)}")
        self.logger.info(f"Total Exposure: ${metrics.get('total_exposure', 0):,.2f} "
                        f"({metrics.get('exposure_pct', 0):.2f}%)")
        self.logger.info("="*60)
