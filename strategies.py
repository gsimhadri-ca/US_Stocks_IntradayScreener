"""
Trading Strategies: ORB and VWAP Mean Reversion
Implementation of Opening Range Breakout and VWAP Mean Reversion strategies.
"""
import logging
from typing import Optional, Dict, List
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
from ib_insync import IB, Contract, Ticker, Position

from config import (
    ORB_CONFIG, VWAP_CONFIG, RISK_CONFIG, TRADING_HOURS, LOGGING_CONFIG
)
from utils import setup_logging, get_est_time
from data_manager import DataManager
from order_manager import OrderManager
from risk_manager import RiskManager


class BaseStrategy:
    """Base class for all trading strategies."""
    
    def __init__(self, ib: IB, data_manager: DataManager, 
                 order_manager: OrderManager, risk_manager: RiskManager):
        """
        Initialize base strategy.
        
        Args:
            ib: Connected IB instance
            data_manager: Data manager for historical data
            order_manager: Order manager for trade execution
            risk_manager: Risk manager for position sizing
        """
        self.ib = ib
        self.data_manager = data_manager
        self.order_manager = order_manager
        self.risk_manager = risk_manager
        self.logger = setup_logging(self.__class__.__name__, LOGGING_CONFIG)
        
        self.enabled = True
        self.positions: Dict[str, Dict] = {}  # Track strategy-specific positions
    
    async def evaluate(self, contract: Contract, ticker: Ticker):
        """
        Evaluate the strategy for a given symbol.
        Must be implemented by child classes.
        """
        raise NotImplementedError
    
    async def manage_position(self, position: Position):
        """
        Manage existing positions.
        Must be implemented by child classes.
        """
        raise NotImplementedError


class ORBStrategy(BaseStrategy):
    """
    Opening Range Breakout (ORB) Strategy
    
    Logic:
    1. Define the opening range (first 15 minutes of trading)
    2. Wait for a 5-minute candle to close above the high (or below the low)
    3. Enter on breakout with bracket order (stop loss + take profit)
    4. Risk:Reward = 1:2
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.enabled = ORB_CONFIG['enabled']
        self.orb_ranges: Dict[str, Dict] = {}  # Store OR high/low for each symbol
        
    def calculate_opening_range(self, bars: pd.DataFrame) -> Optional[Dict]:
        """
        Calculate the opening range from bar data.
        
        Args:
            bars: DataFrame with OHLC data
            
        Returns:
            Dictionary with 'high', 'low', 'range_size' or None
        """
        try:
            # Get market open time
            market_open = TRADING_HOURS['market_open']
            orb_period = ORB_CONFIG['orb_period_minutes']
            
            # Filter bars for the opening range period
            bars['time'] = pd.to_datetime(bars['date'])
            
            # Get today's date
            today = get_est_time().date()
            
            # Filter for today and opening period
            opening_bars = bars[
                (bars['time'].dt.date == today) &
                (bars['time'].dt.time >= market_open) &
                (bars['time'].dt.time < (datetime.combine(today, market_open) + 
                                         timedelta(minutes=orb_period)).time())
            ]
            
            if len(opening_bars) == 0:
                return None
            
            # Calculate range
            or_high = opening_bars['high'].max()
            or_low = opening_bars['low'].min()
            or_mid = (or_high + or_low) / 2
            range_size = (or_high - or_low) / or_mid  # Percentage range
            
            # Check if range is within acceptable limits
            if range_size < ORB_CONFIG['min_range_size']:
                self.logger.debug(f"Range too small: {range_size:.4f}")
                return None
            
            if range_size > ORB_CONFIG['max_range_size']:
                self.logger.debug(f"Range too large: {range_size:.4f}")
                return None
            
            return {
                'high': or_high,
                'low': or_low,
                'mid': or_mid,
                'range_size': range_size,
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating opening range: {e}")
            return None
    
    async def check_breakout(self, symbol: str, current_price: float, 
                            bars: pd.DataFrame) -> Optional[str]:
        """
        Check if there's a valid breakout signal.
        
        Args:
            symbol: Stock symbol
            current_price: Current market price
            bars: Recent bar data
            
        Returns:
            'LONG' or 'SHORT' or None
        """
        try:
            # Get opening range
            if symbol not in self.orb_ranges:
                or_range = self.calculate_opening_range(bars)
                if or_range:
                    self.orb_ranges[symbol] = or_range
                    self.logger.info(f"{symbol} ORB: High=${or_range['high']:.2f}, "
                                   f"Low=${or_range['low']:.2f}, "
                                   f"Range={or_range['range_size']*100:.2f}%")
                else:
                    return None
            
            or_range = self.orb_ranges[symbol]
            
            # Check if enough time has passed since opening
            current_time = get_est_time()
            market_open = TRADING_HOURS['market_open']
            orb_period = ORB_CONFIG['orb_period_minutes']
            
            open_datetime = datetime.combine(current_time.date(), market_open)
            orb_end = open_datetime + timedelta(minutes=orb_period)
            
            if current_time < orb_end:
                return None
            
            # Get last completed 5-minute bar
            last_bar = bars.iloc[-2] if len(bars) >= 2 else None
            if last_bar is None:
                return None
            
            # Check for breakout
            # Long signal: 5-min candle closes above OR high
            if last_bar['close'] > or_range['high']:
                # Confirm current price is still above
                if current_price > or_range['high']:
                    return 'LONG'
            
            # Short signal: 5-min candle closes below OR low
            elif last_bar['close'] < or_range['low']:
                # Confirm current price is still below
                if current_price < or_range['low']:
                    return 'SHORT'
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error checking breakout for {symbol}: {e}")
            return None
    
    async def evaluate(self, contract: Contract, ticker: Ticker):
        """
        Evaluate ORB strategy for a contract.
        
        Args:
            contract: Stock contract
            ticker: Market data ticker
        """
        try:
            symbol = contract.symbol
            
            # Skip if already have position
            if symbol in self.positions:
                return
            
            # Get current price
            current_price = ticker.last if ticker.last == ticker.last else ticker.close
            if not current_price or current_price <= 0:
                return
            
            # Get historical bars (5-minute)
            bars = await self.data_manager.get_bars(
                contract, 
                bar_size='5 mins',
                duration='1 D'
            )
            
            if bars is None or len(bars) < 5:
                return
            
            # Check for breakout signal
            signal = await self.check_breakout(symbol, current_price, bars)
            
            if signal:
                self.logger.info(f"🎯 {symbol} ORB {signal} signal at ${current_price:.2f}")
                
                # Calculate position size and levels
                or_range = self.orb_ranges[symbol]
                
                if signal == 'LONG':
                    entry_price = current_price
                    stop_loss = or_range['mid']  # Stop at midpoint
                    risk = entry_price - stop_loss
                    take_profit = entry_price + (risk * RISK_CONFIG['reward_to_risk_ratio'])
                    action = 'BUY'
                    
                else:  # SHORT
                    entry_price = current_price
                    stop_loss = or_range['mid']
                    risk = stop_loss - entry_price
                    take_profit = entry_price - (risk * RISK_CONFIG['reward_to_risk_ratio'])
                    action = 'SELL'
                
                # Calculate quantity based on risk
                quantity = self.risk_manager.calculate_position_size(
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    max_risk=RISK_CONFIG['max_risk_per_trade_usd']
                )
                
                if quantity > 0:
                    # Place bracket order
                    order = await self.order_manager.place_bracket_order(
                        contract=contract,
                        action=action,
                        quantity=quantity,
                        entry_price=entry_price,
                        stop_loss=stop_loss,
                        take_profit=take_profit,
                        strategy="ORB"
                    )
                    
                    if order:
                        # Track position
                        self.positions[symbol] = {
                            'signal': signal,
                            'entry_price': entry_price,
                            'stop_loss': stop_loss,
                            'take_profit': take_profit,
                            'quantity': quantity,
                            'timestamp': datetime.now()
                        }
                        
                        self.logger.info(f"✅ {symbol} ORB order placed: {action} {quantity} @ "
                                       f"${entry_price:.2f}, SL=${stop_loss:.2f}, "
                                       f"TP=${take_profit:.2f}")
            
        except Exception as e:
            self.logger.error(f"Error evaluating ORB for {contract.symbol}: {e}")
    
    async def manage_position(self, position: Position):
        """
        Manage existing ORB positions.
        
        Args:
            position: IB Position object
        """
        try:
            symbol = position.contract.symbol
            
            # Check if this is our position
            if symbol not in self.positions:
                return
            
            # Position management is handled by bracket orders
            # Just monitor for any issues
            
        except Exception as e:
            self.logger.error(f"Error managing ORB position {symbol}: {e}")


class VWAPMeanReversionStrategy(BaseStrategy):
    """
    VWAP Mean Reversion Strategy
    
    Logic:
    1. Calculate VWAP with standard deviation bands (1.0, 2.0, 3.0)
    2. Enter when price touches 3.0 SD band with reversal candle
    3. Exit 50% at 1.0 SD band
    4. Exit remaining 50% at VWAP (0.0 SD)
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.enabled = VWAP_CONFIG['enabled']
        self.vwap_data: Dict[str, Dict] = {}
    
    def calculate_vwap(self, bars: pd.DataFrame) -> Optional[Dict]:
        """
        Calculate VWAP and standard deviation bands.
        
        Args:
            bars: DataFrame with OHLC data
            
        Returns:
            Dictionary with VWAP and bands
        """
        try:
            # Calculate typical price
            bars['typical_price'] = (bars['high'] + bars['low'] + bars['close']) / 3
            
            # Calculate VWAP
            bars['vwap'] = (bars['typical_price'] * bars['volume']).cumsum() / bars['volume'].cumsum()
            
            # Calculate standard deviation
            bars['vwap_dev'] = (bars['typical_price'] - bars['vwap']) ** 2
            bars['vwap_var'] = (bars['vwap_dev'] * bars['volume']).cumsum() / bars['volume'].cumsum()
            bars['vwap_std'] = np.sqrt(bars['vwap_var'])
            
            # Get latest values
            latest = bars.iloc[-1]
            vwap = latest['vwap']
            std = latest['vwap_std']
            
            return {
                'vwap': vwap,
                'std': std,
                'band_1': vwap + std,
                'band_2': vwap + (2 * std),
                'band_3': vwap + (3 * std),
                'band_neg_1': vwap - std,
                'band_neg_2': vwap - (2 * std),
                'band_neg_3': vwap - (3 * std),
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating VWAP: {e}")
            return None
    
    def is_reversal_candle(self, bar: pd.Series) -> bool:
        """
        Check if the bar shows a reversal pattern.
        
        Args:
            bar: Single bar data
            
        Returns:
            True if reversal pattern detected
        """
        try:
            # Calculate candle metrics
            body = abs(bar['close'] - bar['open'])
            total_range = bar['high'] - bar['low']
            
            if total_range == 0:
                return False
            
            # Long reversal patterns (bullish)
            # Hammer: small body at top, long lower wick
            lower_wick = min(bar['open'], bar['close']) - bar['low']
            upper_wick = bar['high'] - max(bar['open'], bar['close'])
            
            # Hammer pattern
            if (lower_wick > 2 * body and upper_wick < body):
                return True
            
            # Doji pattern
            if body < total_range * 0.1:
                return True
            
            # Bullish engulfing (requires previous bar - skip for now)
            
            return False
            
        except Exception as e:
            return False
    
    async def check_mean_reversion_signal(self, symbol: str, current_price: float,
                                         bars: pd.DataFrame) -> Optional[Dict]:
        """
        Check for mean reversion entry signal.
        
        Args:
            symbol: Stock symbol
            current_price: Current market price
            bars: Recent bar data
            
        Returns:
            Dictionary with signal details or None
        """
        try:
            # Calculate VWAP
            vwap_data = self.calculate_vwap(bars)
            if not vwap_data:
                return None
            
            # Store VWAP data
            self.vwap_data[symbol] = vwap_data
            
            # Get last completed bar
            last_bar = bars.iloc[-2] if len(bars) >= 2 else None
            if last_bar is None:
                return None
            
            # Check if price touched 3.0 SD band
            touched_upper = last_bar['high'] >= vwap_data['band_3']
            touched_lower = last_bar['low'] <= vwap_data['band_neg_3']
            
            # Check for reversal candle if required
            has_reversal = True
            if VWAP_CONFIG['reversal_candle_required']:
                has_reversal = self.is_reversal_candle(last_bar)
            
            # Long signal: touched lower band and reversing up
            if touched_lower and has_reversal and current_price > vwap_data['band_neg_3']:
                return {
                    'direction': 'LONG',
                    'entry_price': current_price,
                    'stop_loss': vwap_data['band_neg_3'] * 0.99,  # Slightly below band
                    'target_1': vwap_data['band_neg_1'],  # 1.0 SD
                    'target_2': vwap_data['vwap'],  # VWAP
                    'vwap': vwap_data['vwap']
                }
            
            # Short signal: touched upper band and reversing down
            elif touched_upper and has_reversal and current_price < vwap_data['band_3']:
                return {
                    'direction': 'SHORT',
                    'entry_price': current_price,
                    'stop_loss': vwap_data['band_3'] * 1.01,  # Slightly above band
                    'target_1': vwap_data['band_1'],  # 1.0 SD
                    'target_2': vwap_data['vwap'],  # VWAP
                    'vwap': vwap_data['vwap']
                }
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error checking VWAP signal for {symbol}: {e}")
            return None
    
    async def evaluate(self, contract: Contract, ticker: Ticker):
        """
        Evaluate VWAP mean reversion strategy.
        
        Args:
            contract: Stock contract
            ticker: Market data ticker
        """
        try:
            symbol = contract.symbol
            
            # Skip if already have position
            if symbol in self.positions:
                return
            
            # Get current price
            current_price = ticker.last if ticker.last == ticker.last else ticker.close
            if not current_price or current_price <= 0:
                return
            
            # Get historical bars (5-minute)
            bars = await self.data_manager.get_bars(
                contract,
                bar_size='5 mins',
                duration='1 D'
            )
            
            if bars is None or len(bars) < 20:  # Need enough data for VWAP
                return
            
            # Check for signal
            signal = await self.check_mean_reversion_signal(symbol, current_price, bars)
            
            if signal:
                direction = signal['direction']
                self.logger.info(f"🎯 {symbol} VWAP {direction} signal at ${current_price:.2f}")
                
                # Calculate position size
                entry_price = signal['entry_price']
                stop_loss = signal['stop_loss']
                risk = abs(entry_price - stop_loss)
                
                quantity = self.risk_manager.calculate_position_size(
                    entry_price=entry_price,
                    stop_loss=stop_loss,
                    max_risk=RISK_CONFIG['max_risk_per_trade_usd']
                )
                
                if quantity > 0:
                    action = 'BUY' if direction == 'LONG' else 'SELL'
                    
                    # For VWAP, we'll use a modified bracket order
                    # Entry at market, stop loss, take profit at target_2
                    order = await self.order_manager.place_bracket_order(
                        contract=contract,
                        action=action,
                        quantity=quantity,
                        entry_price=entry_price,
                        stop_loss=stop_loss,
                        take_profit=signal['target_2'],
                        strategy="VWAP"
                    )
                    
                    if order:
                        # Track position
                        self.positions[symbol] = {
                            'direction': direction,
                            'entry_price': entry_price,
                            'stop_loss': stop_loss,
                            'target_1': signal['target_1'],
                            'target_2': signal['target_2'],
                            'quantity': quantity,
                            'partial_exit_done': False,
                            'timestamp': datetime.now()
                        }
                        
                        self.logger.info(f"✅ {symbol} VWAP order placed: {action} {quantity} @ "
                                       f"${entry_price:.2f}, SL=${stop_loss:.2f}, "
                                       f"T1=${signal['target_1']:.2f}, T2=${signal['target_2']:.2f}")
            
        except Exception as e:
            self.logger.error(f"Error evaluating VWAP for {contract.symbol}: {e}")
    
    async def manage_position(self, position: Position):
        """
        Manage VWAP positions with partial exits.
        
        Args:
            position: IB Position object
        """
        try:
            symbol = position.contract.symbol
            
            # Check if this is our position
            if symbol not in self.positions:
                return
            
            pos_data = self.positions[symbol]
            
            # Check for partial exit at target_1
            if not pos_data['partial_exit_done']:
                # Get current price
                ticker = self.ib.reqMktData(position.contract)
                await self.ib.sleepAsync(1)
                current_price = ticker.last if ticker.last == ticker.last else ticker.close
                
                # Check if reached target_1
                if pos_data['direction'] == 'LONG':
                    if current_price >= pos_data['target_1']:
                        # Exit 50%
                        partial_qty = int(pos_data['quantity'] * VWAP_CONFIG['partial_exit_percentage'])
                        if partial_qty > 0:
                            await self.order_manager.place_market_order(
                                contract=position.contract,
                                action='SELL',
                                quantity=partial_qty,
                                reason=f"VWAP Partial Exit at Target 1"
                            )
                            pos_data['partial_exit_done'] = True
                            self.logger.info(f"📊 {symbol} VWAP partial exit: {partial_qty} shares")
                
                else:  # SHORT
                    if current_price <= pos_data['target_1']:
                        # Exit 50%
                        partial_qty = int(pos_data['quantity'] * VWAP_CONFIG['partial_exit_percentage'])
                        if partial_qty > 0:
                            await self.order_manager.place_market_order(
                                contract=position.contract,
                                action='BUY',
                                quantity=partial_qty,
                                reason=f"VWAP Partial Exit at Target 1"
                            )
                            pos_data['partial_exit_done'] = True
                            self.logger.info(f"📊 {symbol} VWAP partial exit: {partial_qty} shares")
                
                self.ib.cancelMktData(position.contract)
            
        except Exception as e:
            self.logger.error(f"Error managing VWAP position {symbol}: {e}")
