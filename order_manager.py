"""
Order Manager
Handles order placement, bracket orders, and trade execution.
"""
import logging
from typing import Optional, List
from ib_insync import IB, Contract, Order, Trade, LimitOrder, MarketOrder, StopOrder
from datetime import datetime

from config import ORDER_CONFIG, LOGGING_CONFIG
from risk_manager import RiskManager
from utils import setup_logging


class OrderManager:
    """
    Manages order creation, placement, and tracking.
    Specializes in bracket orders for risk management.
    """
    
    def __init__(self, ib: IB, risk_manager: RiskManager):
        """
        Initialize order manager.
        
        Args:
            ib: Connected IB instance
            risk_manager: Risk manager instance
        """
        self.ib = ib
        self.risk_manager = risk_manager
        self.logger = setup_logging('OrderManager', LOGGING_CONFIG)
        
        self.active_orders: List[Trade] = []
    
    async def place_bracket_order(self, contract: Contract, action: str,
                                 quantity: int, entry_price: float,
                                 stop_loss: float, take_profit: float,
                                 strategy: str = "") -> Optional[Trade]:
        """
        Place a bracket order (entry + stop loss + take profit).
        
        Args:
            contract: Trading contract
            action: 'BUY' or 'SELL'
            quantity: Number of shares
            entry_price: Entry price
            stop_loss: Stop loss price
            take_profit: Take profit price
            strategy: Strategy name for logging
            
        Returns:
            Parent trade object or None
        """
        try:
            self.logger.info(f"🎯 Placing bracket order for {contract.symbol}")
            self.logger.info(f"   {action} {quantity} @ Entry=${entry_price:.2f}, "
                           f"SL=${stop_loss:.2f}, TP=${take_profit:.2f}")
            
            # Create parent order (entry)
            if ORDER_CONFIG['order_type'] == 'LMT':
                # Limit order with slight offset for better fill probability
                offset = ORDER_CONFIG['limit_price_offset_pct']
                if action == 'BUY':
                    limit_price = entry_price * (1 + offset)
                else:
                    limit_price = entry_price * (1 - offset)
                
                parent = LimitOrder(
                    action=action,
                    totalQuantity=quantity,
                    lmtPrice=round(limit_price, 2),
                    tif=ORDER_CONFIG['tif'],
                    outsideRth=ORDER_CONFIG['outside_rth'],
                    transmit=False  # Don't transmit yet
                )
            else:
                # Market order
                parent = MarketOrder(
                    action=action,
                    totalQuantity=quantity,
                    tif=ORDER_CONFIG['tif'],
                    outsideRth=ORDER_CONFIG['outside_rth'],
                    transmit=False
                )
            
            # Create stop loss order
            stop_action = 'SELL' if action == 'BUY' else 'BUY'
            stop_loss_order = StopOrder(
                action=stop_action,
                totalQuantity=quantity,
                stopPrice=round(stop_loss, 2),
                tif=ORDER_CONFIG['tif'],
                outsideRth=ORDER_CONFIG['outside_rth'],
                parentId=parent.orderId,
                transmit=False
            )
            
            # Create take profit order
            take_profit_order = LimitOrder(
                action=stop_action,
                totalQuantity=quantity,
                lmtPrice=round(take_profit, 2),
                tif=ORDER_CONFIG['tif'],
                outsideRth=ORDER_CONFIG['outside_rth'],
                parentId=parent.orderId,
                transmit=True  # Transmit all orders
            )
            
            # Place bracket order
            parent_trade = self.ib.placeOrder(contract, parent)
            stop_trade = self.ib.placeOrder(contract, stop_loss_order)
            profit_trade = self.ib.placeOrder(contract, take_profit_order)
            
            # Wait for acknowledgment
            await self.ib.sleepAsync(1)
            
            # Track orders
            self.active_orders.extend([parent_trade, stop_trade, profit_trade])
            
            self.logger.info(f"✅ Bracket order placed for {contract.symbol}")
            self.logger.info(f"   Parent Order ID: {parent.orderId}")
            self.logger.info(f"   Stop Loss Order ID: {stop_loss_order.orderId}")
            self.logger.info(f"   Take Profit Order ID: {take_profit_order.orderId}")
            
            return parent_trade
            
        except Exception as e:
            self.logger.error(f"Error placing bracket order for {contract.symbol}: {e}")
            return None
    
    async def place_market_order(self, contract: Contract, action: str,
                                quantity: int, reason: str = "") -> Optional[Trade]:
        """
        Place a simple market order.
        
        Args:
            contract: Trading contract
            action: 'BUY' or 'SELL'
            quantity: Number of shares
            reason: Reason for the order (for logging)
            
        Returns:
            Trade object or None
        """
        try:
            self.logger.info(f"📤 Placing market order: {action} {quantity} {contract.symbol}")
            if reason:
                self.logger.info(f"   Reason: {reason}")
            
            order = MarketOrder(
                action=action,
                totalQuantity=quantity,
                tif=ORDER_CONFIG['tif'],
                outsideRth=ORDER_CONFIG['outside_rth']
            )
            
            trade = self.ib.placeOrder(contract, order)
            
            # Wait for acknowledgment
            await self.ib.sleepAsync(1)
            
            self.logger.info(f"✅ Market order placed: Order ID {order.orderId}")
            
            return trade
            
        except Exception as e:
            self.logger.error(f"Error placing market order for {contract.symbol}: {e}")
            return None
    
    async def place_limit_order(self, contract: Contract, action: str,
                               quantity: int, limit_price: float,
                               reason: str = "") -> Optional[Trade]:
        """
        Place a limit order.
        
        Args:
            contract: Trading contract
            action: 'BUY' or 'SELL'
            quantity: Number of shares
            limit_price: Limit price
            reason: Reason for the order
            
        Returns:
            Trade object or None
        """
        try:
            self.logger.info(f"📤 Placing limit order: {action} {quantity} {contract.symbol} "
                           f"@ ${limit_price:.2f}")
            if reason:
                self.logger.info(f"   Reason: {reason}")
            
            order = LimitOrder(
                action=action,
                totalQuantity=quantity,
                lmtPrice=round(limit_price, 2),
                tif=ORDER_CONFIG['tif'],
                outsideRth=ORDER_CONFIG['outside_rth']
            )
            
            trade = self.ib.placeOrder(contract, order)
            
            # Wait for acknowledgment
            await self.ib.sleepAsync(1)
            
            self.logger.info(f"✅ Limit order placed: Order ID {order.orderId}")
            
            return trade
            
        except Exception as e:
            self.logger.error(f"Error placing limit order for {contract.symbol}: {e}")
            return None
    
    async def cancel_order(self, order_id: int) -> bool:
        """
        Cancel an order.
        
        Args:
            order_id: Order ID to cancel
            
        Returns:
            True if successful
        """
        try:
            self.logger.info(f"❌ Canceling order ID: {order_id}")
            
            # Find the order
            for trade in self.active_orders:
                if trade.order.orderId == order_id:
                    self.ib.cancelOrder(trade.order)
                    await self.ib.sleepAsync(1)
                    self.logger.info(f"✅ Order {order_id} canceled")
                    return True
            
            self.logger.warning(f"Order {order_id} not found in active orders")
            return False
            
        except Exception as e:
            self.logger.error(f"Error canceling order {order_id}: {e}")
            return False
    
    def get_open_orders(self) -> List[Trade]:
        """
        Get all open orders.
        
        Returns:
            List of open Trade objects
        """
        try:
            trades = self.ib.openTrades()
            return trades
        except Exception as e:
            self.logger.error(f"Error getting open orders: {e}")
            return []
    
    def get_order_status(self, order_id: int) -> Optional[str]:
        """
        Get status of an order.
        
        Args:
            order_id: Order ID
            
        Returns:
            Order status string or None
        """
        try:
            for trade in self.active_orders:
                if trade.order.orderId == order_id:
                    return trade.orderStatus.status
            return None
        except Exception as e:
            self.logger.error(f"Error getting order status: {e}")
            return None
    
    async def modify_order(self, order_id: int, new_quantity: Optional[int] = None,
                          new_price: Optional[float] = None) -> bool:
        """
        Modify an existing order.
        
        Args:
            order_id: Order ID to modify
            new_quantity: New quantity (optional)
            new_price: New price (optional)
            
        Returns:
            True if successful
        """
        try:
            for trade in self.active_orders:
                if trade.order.orderId == order_id:
                    order = trade.order
                    
                    if new_quantity is not None:
                        order.totalQuantity = new_quantity
                    
                    if new_price is not None and hasattr(order, 'lmtPrice'):
                        order.lmtPrice = round(new_price, 2)
                    
                    self.ib.placeOrder(trade.contract, order)
                    await self.ib.sleepAsync(1)
                    
                    self.logger.info(f"✅ Order {order_id} modified")
                    return True
            
            self.logger.warning(f"Order {order_id} not found")
            return False
            
        except Exception as e:
            self.logger.error(f"Error modifying order {order_id}: {e}")
            return False
    
    def log_order_summary(self):
        """Log summary of all orders."""
        open_trades = self.get_open_orders()
        
        self.logger.info("="*60)
        self.logger.info(f"OPEN ORDERS: {len(open_trades)}")
        self.logger.info("="*60)
        
        for trade in open_trades:
            order = trade.order
            status = trade.orderStatus.status
            symbol = trade.contract.symbol
            
            self.logger.info(f"Order {order.orderId}: {order.action} {order.totalQuantity} "
                           f"{symbol} - Status: {status}")
        
        self.logger.info("="*60)
