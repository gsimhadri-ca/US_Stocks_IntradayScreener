"""
NASDAQ Market Scanner
Real-time scanner for finding trading candidates based on volume, price action, and momentum.
"""
import logging
from typing import List, Dict, Optional
from ib_insync import IB, ScannerSubscription, Stock
from datetime import datetime

from config import SCANNER_CONFIG, SCANNER_FILTERS, EXCLUDED_SYMBOLS
from utils import setup_logging, LOGGING_CONFIG


class NasdaqScanner:
    """
    Scanner for NASDAQ stocks using IBKR market scanner.
    Filters stocks by price, volume, and momentum criteria.
    """
    
    def __init__(self, ib: IB):
        """
        Initialize the scanner.
        
        Args:
            ib: Connected IB instance
        """
        self.ib = ib
        self.logger = setup_logging('Scanner', LOGGING_CONFIG)
        self.scan_results: List[str] = []
    
    def create_scanner_subscription(self, scan_code: str) -> ScannerSubscription:
        """
        Create a scanner subscription for NASDAQ stocks.
        
        Args:
            scan_code: Scanner code (e.g., 'TOP_PERC_GAIN', 'HIGH_OPEN_GAP')
            
        Returns:
            ScannerSubscription object
        """
        sub = ScannerSubscription(
            instrument=SCANNER_CONFIG['instrument'],
            locationCode=SCANNER_CONFIG['location_code'],
            scanCode=scan_code,
            numberOfRows=SCANNER_CONFIG['num_rows'],
        )
        
        # Add price filter
        sub.abovePrice = SCANNER_CONFIG['price_min']
        sub.belowPrice = SCANNER_CONFIG['price_max']
        
        # Add volume filter (Note: IBKR uses volume in contracts, not shares)
        sub.aboveVolume = int(SCANNER_CONFIG['volume_min'] / 100)  # Convert to contracts
        
        return sub
    
    async def run_scan(self, scan_code: str) -> List[Dict]:
        """
        Run a single scanner subscription.
        
        Args:
            scan_code: Scanner code to use
            
        Returns:
            List of scanner result dictionaries
        """
        try:
            self.logger.info(f"Running scan: {scan_code}")
            
            # Create subscription
            sub = self.create_scanner_subscription(scan_code)
            
            # Request scan data
            scan_data = self.ib.reqScannerData(sub)
            
            # Wait for data
            await self.ib.sleepAsync(2)
            
            # Process results
            results = []
            for item in scan_data:
                result = {
                    'symbol': item.contractDetails.contract.symbol,
                    'contract': item.contractDetails.contract,
                    'rank': item.rank,
                    'distance': item.distance,
                    'benchmark': item.benchmark,
                    'projection': item.projection,
                }
                results.append(result)
            
            # Cancel subscription
            self.ib.cancelScannerSubscription(sub)
            
            self.logger.info(f"Scan '{scan_code}' found {len(results)} results")
            return results
            
        except Exception as e:
            self.logger.error(f"Error in scan '{scan_code}': {e}")
            return []
    
    async def get_stock_details(self, symbol: str) -> Optional[Dict]:
        """
        Get detailed information for a stock.
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dictionary with stock details or None
        """
        try:
            contract = Stock(symbol, 'SMART', 'USD')
            contracts = await self.ib.qualifyContractsAsync(contract)
            
            if not contracts:
                return None
            
            contract = contracts[0]
            
            # Request market data
            ticker = self.ib.reqMktData(contract)
            await self.ib.sleepAsync(2)
            
            # Get details
            details = {
                'symbol': symbol,
                'contract': contract,
                'last_price': ticker.last if ticker.last == ticker.last else ticker.close,
                'volume': ticker.volume if ticker.volume == ticker.volume else 0,
                'bid': ticker.bid,
                'ask': ticker.ask,
                'close': ticker.close,
            }
            
            # Cancel market data
            self.ib.cancelMktData(contract)
            
            return details
            
        except Exception as e:
            self.logger.error(f"Error getting details for {symbol}: {e}")
            return None
    
    def apply_filters(self, results: List[Dict]) -> List[str]:
        """
        Apply additional filters to scanner results.
        
        Args:
            results: List of scanner results
            
        Returns:
            List of symbols that pass all filters
        """
        filtered_symbols = []
        
        for result in results:
            symbol = result['symbol']
            
            # Skip excluded symbols
            if symbol in EXCLUDED_SYMBOLS:
                self.logger.debug(f"Skipping excluded symbol: {symbol}")
                continue
            
            # All scanner results already pass price/volume filters
            # Add any additional custom filters here
            
            filtered_symbols.append(symbol)
        
        return filtered_symbols
    
    async def scan_market(self) -> List[str]:
        """
        Run complete market scan with all configured scanners.
        
        Returns:
            List of unique symbols that pass all filters
        """
        all_symbols = set()
        
        try:
            # Run each configured scan
            for filter_config in SCANNER_FILTERS:
                scan_code = filter_config['scan_code']
                
                # Run scan
                results = await self.run_scan(scan_code)
                
                # Apply filters
                symbols = self.apply_filters(results)
                
                # Add to set
                all_symbols.update(symbols)
            
            # Convert to sorted list
            final_symbols = sorted(list(all_symbols))
            
            self.logger.info(f"✅ Total unique symbols after filtering: {len(final_symbols)}")
            self.logger.info(f"Symbols: {final_symbols}")
            
            self.scan_results = final_symbols
            return final_symbols
            
        except Exception as e:
            self.logger.error(f"Error in market scan: {e}")
            return []
    
    async def validate_symbol(self, symbol: str) -> bool:
        """
        Validate that a symbol meets all criteria in real-time.
        
        Args:
            symbol: Stock symbol to validate
            
        Returns:
            True if symbol passes all checks
        """
        try:
            details = await self.get_stock_details(symbol)
            
            if not details:
                return False
            
            # Check price range
            price = details['last_price']
            if not (SCANNER_CONFIG['price_min'] <= price <= SCANNER_CONFIG['price_max']):
                self.logger.debug(f"{symbol} failed price check: ${price}")
                return False
            
            # Check volume (if available)
            volume = details['volume']
            if volume > 0 and volume < SCANNER_CONFIG['volume_min']:
                self.logger.debug(f"{symbol} failed volume check: {volume}")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error validating {symbol}: {e}")
            return False


# Standalone test function
async def test_scanner():
    """Test the scanner functionality."""
    from ib_insync import IB, util
    
    # Enable IB logging
    util.logToConsole()
    
    # Connect
    ib = IB()
    await ib.connectAsync('127.0.0.1', 7497, clientId=999)
    
    # Create scanner
    scanner = NasdaqScanner(ib)
    
    # Run scan
    symbols = await scanner.scan_market()
    
    print(f"\n{'='*60}")
    print(f"SCAN RESULTS: {len(symbols)} symbols")
    print(f"{'='*60}")
    for symbol in symbols:
        print(f"  • {symbol}")
    print(f"{'='*60}\n")
    
    # Validate first symbol
    if symbols:
        symbol = symbols[0]
        is_valid = await scanner.validate_symbol(symbol)
        print(f"Validation for {symbol}: {'✅ PASS' if is_valid else '❌ FAIL'}")
    
    # Disconnect
    ib.disconnect()


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_scanner())
