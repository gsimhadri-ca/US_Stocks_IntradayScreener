"""
Main Trading System - NASDAQ Automated Trading
Entry point for the automated trading system with scanner, strategies, and risk management.
"""
import asyncio
import logging
from datetime import datetime, time
from typing import List, Dict, Optional
from ib_insync import IB, Stock, util
import pytz

from config import (
    IBKR_CONFIG, SCANNER_CONFIG, TRADING_HOURS, RISK_CONFIG,
    LOGGING_CONFIG, WATCHLIST, SAFETY_CONFIG
)
from scanner import NasdaqScanner
from strategies import ORBStrategy, VWAPMeanReversionStrategy
from risk_manager import RiskManager
from order_manager import OrderManager
from data_manager import DataManager
from utils import setup_logging, is_market_hours, get_est_time


class TradingSystem:
    """
    Main orchestrator for the automated trading system.
    Manages connection, scanning, strategy execution, and risk control.
    """
    
    def __init__(self, paper_trading: bool = True):
        """
        Initialize the trading system.
        
        Args:
            paper_trading: If True, use paper trading mode (port 7497)
        """
        self.logger = setup_logging('TradingSystem', LOGGING_CONFIG)
        self.ib = IB()
        self.paper_trading = paper_trading
        
        # Update port based on trading mode
        self.port = 7497 if paper_trading else 7496
        
        # Initialize components
        self.scanner = None
        self.data_manager = None
        self.risk_manager = None
        self.order_manager = None
        self.strategies = []
        
        # State management
        self.active_positions: Dict = {}
        self.daily_pnl: float = 0.0
        self.trading_active: bool = True
        self.scanned_symbols: List[str] = []
        self.est_tz = pytz.timezone('America/New_York')
        
    async def connect(self) -> bool:
        """
        Connect to Interactive Brokers TWS/Gateway.
        
        Returns:
            bool: True if connection successful
        """
        try:
            await self.ib.connectAsync(
                host=IBKR_CONFIG['host'],
                port=self.port,
                clientId=IBKR_CONFIG['client_id'],
                timeout=20
            )
            
            # Verify connection
            if not self.ib.isConnected():
                self.logger.error("Failed to connect to IBKR")
                return False
            
            mode = "PAPER TRADING" if self.paper_trading else "LIVE TRADING"
            self.logger.info(f"✅ Connected to IBKR in {mode} mode")
            self.logger.info(f"Account: {self.ib.managedAccounts()}")
            
            # Initialize components after connection
            await self._initialize_components()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Connection error: {e}")
            return False
    
    async def _initialize_components(self):
        """Initialize all system components."""
        try:
            # Initialize data manager
            self.data_manager = DataManager(self.ib)
            
            # Initialize risk manager
            self.risk_manager = RiskManager(self.ib)
            await self.risk_manager.initialize()
            
            # Initialize order manager
            self.order_manager = OrderManager(self.ib, self.risk_manager)
            
            # Initialize scanner
            self.scanner = NasdaqScanner(self.ib)
            
            # Initialize strategies
            orb_strategy = ORBStrategy(
                ib=self.ib,
                data_manager=self.data_manager,
                order_manager=self.order_manager,
                risk_manager=self.risk_manager
            )
            
            vwap_strategy = VWAPMeanReversionStrategy(
                ib=self.ib,
                data_manager=self.data_manager,
                order_manager=self.order_manager,
                risk_manager=self.risk_manager
            )
            
            self.strategies = [orb_strategy, vwap_strategy]
            
            self.logger.info("✅ All components initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Component initialization error: {e}")
            raise
    
    async def run_scanner(self) -> List[str]:
        """
        Run the market scanner to find trading candidates.
        
        Returns:
            List of symbol strings that pass all filters
        """
        self.logger.info("🔍 Starting market scanner...")
        
        try:
            # Run both scan types
            symbols = await self.scanner.scan_market()
            
            if symbols:
                self.logger.info(f"📊 Scanner found {len(symbols)} candidates: {symbols}")
                self.scanned_symbols = symbols
            else:
                self.logger.warning("⚠️ No symbols found by scanner")
                self.scanned_symbols = []
            
            return self.scanned_symbols
            
        except Exception as e:
            self.logger.error(f"Scanner error: {e}")
            return []
    
    async def run_strategies(self, symbols: List[str]):
        """
        Execute trading strategies on the given symbols.
        
        Args:
            symbols: List of stock symbols to trade
        """
        self.logger.info(f"📈 Running strategies on {len(symbols)} symbols")
        
        # Combine scanner results with watchlist
        all_symbols = list(set(symbols + WATCHLIST))
        
        for symbol in all_symbols:
            try:
                # Check if we can take more positions
                if not self.risk_manager.can_open_new_position():
                    self.logger.warning("⚠️ Max positions reached, skipping new entries")
                    break
                
                # Create contract
                contract = Stock(symbol, 'SMART', 'USD')
                await self.ib.qualifyContractsAsync(contract)
                
                # Get current market data
                ticker = self.ib.reqMktData(contract)
                await asyncio.sleep(2)  # Wait for data
                
                # Run each strategy
                for strategy in self.strategies:
                    if strategy.enabled:
                        await strategy.evaluate(contract, ticker)
                
            except Exception as e:
                self.logger.error(f"Error running strategies on {symbol}: {e}")
    
    async def manage_positions(self):
        """Monitor and manage active positions."""
        try:
            positions = self.ib.positions()
            
            for position in positions:
                symbol = position.contract.symbol
                
                # Update each strategy's position management
                for strategy in self.strategies:
                    await strategy.manage_position(position)
                    
        except Exception as e:
            self.logger.error(f"Position management error: {e}")
    
    async def check_eod_exit(self):
        """Check if it's time to exit all positions (End of Day)."""
        current_time = get_est_time()
        eod_time = TRADING_HOURS['eod_exit_time']
        
        if current_time.time() >= eod_time:
            self.logger.warning("⏰ EOD exit time reached, closing all positions")
            await self.close_all_positions("EOD Exit")
    
    async def close_all_positions(self, reason: str = "Manual"):
        """
        Close all open positions.
        
        Args:
            reason: Reason for closing positions
        """
        self.logger.info(f"🛑 Closing all positions - Reason: {reason}")
        
        positions = self.ib.positions()
        
        for position in positions:
            try:
                if position.position != 0:
                    symbol = position.contract.symbol
                    quantity = abs(position.position)
                    action = 'SELL' if position.position > 0 else 'BUY'
                    
                    await self.order_manager.place_market_order(
                        contract=position.contract,
                        action=action,
                        quantity=quantity,
                        reason=reason
                    )
                    
            except Exception as e:
                self.logger.error(f"Error closing position {position.contract.symbol}: {e}")
    
    async def check_safety_limits(self) -> bool:
        """
        Check various safety limits and circuit breakers.
        
        Returns:
            bool: True if safe to continue trading
        """
        # Check daily loss limit
        daily_pnl = self.risk_manager.get_daily_pnl()
        if abs(daily_pnl) >= RISK_CONFIG['max_daily_loss_usd']:
            self.logger.error(f"🚨 Daily loss limit reached: ${daily_pnl:.2f}")
            await self.close_all_positions("Daily Loss Limit")
            self.trading_active = False
            return False
        
        # Check account balance (PDT rule)
        account_value = self.risk_manager.get_account_value()
        if account_value < SAFETY_CONFIG['min_account_balance']:
            self.logger.error(f"🚨 Account below minimum balance: ${account_value:.2f}")
            self.trading_active = False
            return False
        
        # Check circuit breaker
        initial_capital = self.risk_manager.initial_capital
        loss_pct = abs(daily_pnl) / initial_capital if initial_capital > 0 else 0
        
        if loss_pct >= SAFETY_CONFIG['circuit_breaker_loss_pct']:
            self.logger.error(f"🚨 Circuit breaker triggered: {loss_pct*100:.2f}% loss")
            await self.close_all_positions("Circuit Breaker")
            self.trading_active = False
            return False
        
        return True
    
    async def main_loop(self):
        """Main trading loop."""
        self.logger.info("🚀 Starting main trading loop")
        
        scan_completed = False
        last_position_check = datetime.now()
        
        while self.trading_active:
            try:
                current_time = get_est_time()
                
                # Check if market is open
                if not is_market_hours(current_time):
                    self.logger.info("⏸️ Market is closed, waiting...")
                    await asyncio.sleep(60)
                    continue
                
                # Check safety limits
                if not await self.check_safety_limits():
                    break
                
                # Run scanner during first 30 minutes
                scan_end = TRADING_HOURS['scan_end_time']
                if not scan_completed and current_time.time() < scan_end:
                    symbols = await self.run_scanner()
                    if symbols:
                        await self.run_strategies(symbols)
                    scan_completed = True
                
                # Run strategies on watchlist throughout the day
                if scan_completed:
                    await self.run_strategies(WATCHLIST)
                
                # Manage positions every 30 seconds
                if (datetime.now() - last_position_check).seconds >= 30:
                    await self.manage_positions()
                    last_position_check = datetime.now()
                
                # Check for EOD exit
                await self.check_eod_exit()
                
                # Sleep briefly
                await asyncio.sleep(5)
                
            except KeyboardInterrupt:
                self.logger.info("⚠️ Keyboard interrupt received")
                break
            except Exception as e:
                self.logger.error(f"Error in main loop: {e}", exc_info=True)
                await asyncio.sleep(10)
        
        self.logger.info("🛑 Trading loop ended")
    
    async def shutdown(self):
        """Graceful shutdown of the trading system."""
        self.logger.info("🔄 Shutting down trading system...")
        
        # Close all positions
        await self.close_all_positions("System Shutdown")
        
        # Generate end-of-day report
        self.generate_eod_report()
        
        # Disconnect from IBKR
        if self.ib.isConnected():
            self.ib.disconnect()
            self.logger.info("✅ Disconnected from IBKR")
    
    def generate_eod_report(self):
        """Generate end-of-day summary report."""
        self.logger.info("=" * 60)
        self.logger.info("END OF DAY REPORT")
        self.logger.info("=" * 60)
        
        daily_pnl = self.risk_manager.get_daily_pnl()
        account_value = self.risk_manager.get_account_value()
        
        self.logger.info(f"Daily P&L: ${daily_pnl:.2f}")
        self.logger.info(f"Account Value: ${account_value:.2f}")
        self.logger.info(f"Symbols Scanned: {len(self.scanned_symbols)}")
        self.logger.info(f"Symbols Traded: {self.scanned_symbols}")
        self.logger.info("=" * 60)
    
    async def run(self):
        """Main entry point to run the trading system."""
        try:
            # Connect to IBKR
            if not await self.connect():
                return
            
            # Run main loop
            await self.main_loop()
            
        except Exception as e:
            self.logger.error(f"Fatal error: {e}", exc_info=True)
        finally:
            await self.shutdown()


async def main():
    """Entry point."""
    # Create trading system in paper trading mode
    system = TradingSystem(paper_trading=True)
    
    await system.run()


if __name__ == "__main__":
    # Run the trading system
    asyncio.run(main())
