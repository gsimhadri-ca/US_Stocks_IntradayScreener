#!/usr/bin/env python3
"""
NASDAQ Trading System Launcher
Simple menu interface for running different components.
"""
import sys
import asyncio
from typing import Optional


def print_banner():
    """Print system banner."""
    banner = """
    ╔═══════════════════════════════════════════════════════════╗
    ║                                                           ║
    ║        NASDAQ AUTOMATED TRADING SYSTEM                    ║
    ║        Interactive Brokers Integration                    ║
    ║                                                           ║
    ╚═══════════════════════════════════════════════════════════╝
    """
    print(banner)


def print_menu():
    """Print main menu."""
    menu = """
    ┌───────────────────────────────────────────────────────────┐
    │                      MAIN MENU                            │
    ├───────────────────────────────────────────────────────────┤
    │                                                           │
    │  1. 🚀 Start Trading System (Paper Trading)              │
    │  2. ⚠️  Start Trading System (LIVE Trading)              │
    │  3. 📊 Run Backtest                                       │
    │  4. 🔍 Test Market Scanner                               │
    │  5. 📈 View Configuration                                │
    │  6. 📝 View Recent Logs                                  │
    │  7. ❌ Exit                                              │
    │                                                           │
    └───────────────────────────────────────────────────────────┘
    """
    print(menu)


async def start_trading_system(paper_trading: bool = True):
    """Start the main trading system."""
    from main import TradingSystem
    
    mode = "PAPER TRADING" if paper_trading else "LIVE TRADING ⚠️"
    print(f"\n{'='*60}")
    print(f"Starting Trading System - {mode}")
    print(f"{'='*60}\n")
    
    if not paper_trading:
        confirm = input("\n⚠️  WARNING: You are about to start LIVE TRADING!\n"
                       "This will use real money. Are you absolutely sure? (yes/no): ")
        if confirm.lower() != 'yes':
            print("❌ Live trading cancelled.")
            return
    
    system = TradingSystem(paper_trading=paper_trading)
    await system.run()


async def run_backtest():
    """Run the backtesting module."""
    from backtest import run_backtest_standalone
    
    print(f"\n{'='*60}")
    print("Starting Backtest")
    print(f"{'='*60}\n")
    
    await run_backtest_standalone()


async def test_scanner():
    """Test the market scanner."""
    from ib_insync import IB
    from scanner import NasdaqScanner
    
    print(f"\n{'='*60}")
    print("Testing Market Scanner")
    print(f"{'='*60}\n")
    
    print("Connecting to IBKR...")
    ib = IB()
    try:
        await ib.connectAsync('127.0.0.1', 7497, clientId=999)
        print("✅ Connected to IBKR\n")
        
        scanner = NasdaqScanner(ib)
        symbols = await scanner.scan_market()
        
        print(f"\n{'='*60}")
        print(f"Scanner Results: {len(symbols)} symbols found")
        print(f"{'='*60}")
        
        if symbols:
            for i, symbol in enumerate(symbols, 1):
                print(f"  {i}. {symbol}")
        else:
            print("  No symbols found. This is normal if:")
            print("  - Market is closed")
            print("  - No stocks meet the criteria")
            print("  - Scanner filters are too restrictive")
        
        print(f"{'='*60}\n")
        
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        if ib.isConnected():
            ib.disconnect()
            print("Disconnected from IBKR")


def view_config():
    """Display current configuration."""
    import config
    
    print(f"\n{'='*60}")
    print("Current Configuration")
    print(f"{'='*60}\n")
    
    print("SCANNER SETTINGS:")
    print(f"  Price Range: ${config.SCANNER_CONFIG['price_min']} - ${config.SCANNER_CONFIG['price_max']}")
    print(f"  Min Volume: {config.SCANNER_CONFIG['volume_min']:,}")
    print(f"  Scan Duration: {config.SCANNER_CONFIG['scan_duration_minutes']} minutes")
    
    print("\nRISK SETTINGS:")
    print(f"  Max Position Size: ${config.RISK_CONFIG['max_position_size_usd']:,}")
    print(f"  Max Total Exposure: ${config.RISK_CONFIG['max_total_exposure_usd']:,}")
    print(f"  Max Positions: {config.RISK_CONFIG['max_positions']}")
    print(f"  Max Risk/Trade: ${config.RISK_CONFIG['max_risk_per_trade_usd']}")
    print(f"  Daily Loss Limit: ${config.RISK_CONFIG['max_daily_loss_usd']}")
    print(f"  R:R Ratio: {config.RISK_CONFIG['reward_to_risk_ratio']}:1")
    
    print("\nSTRATEGY SETTINGS:")
    print(f"  ORB Enabled: {'✅' if config.ORB_CONFIG['enabled'] else '❌'}")
    print(f"  ORB Period: {config.ORB_CONFIG['orb_period_minutes']} minutes")
    print(f"  VWAP Enabled: {'✅' if config.VWAP_CONFIG['enabled'] else '❌'}")
    print(f"  VWAP Entry SD: {config.VWAP_CONFIG['std_dev_entry']}σ")
    
    print("\nWATCHLIST:")
    for symbol in config.WATCHLIST:
        print(f"  • {symbol}")
    
    print(f"\n{'='*60}\n")


def view_logs():
    """Display recent log entries."""
    import os
    
    log_file = 'trading_system.log'
    
    print(f"\n{'='*60}")
    print("Recent Log Entries (Last 30 lines)")
    print(f"{'='*60}\n")
    
    if not os.path.exists(log_file):
        print("⚠️  No log file found. System hasn't been run yet.")
    else:
        with open(log_file, 'r') as f:
            lines = f.readlines()
            recent_lines = lines[-30:] if len(lines) > 30 else lines
            for line in recent_lines:
                print(line.rstrip())
    
    print(f"\n{'='*60}\n")


async def main():
    """Main launcher function."""
    print_banner()
    
    while True:
        print_menu()
        
        try:
            choice = input("Enter your choice (1-7): ").strip()
            
            if choice == '1':
                await start_trading_system(paper_trading=True)
            
            elif choice == '2':
                await start_trading_system(paper_trading=False)
            
            elif choice == '3':
                await run_backtest()
            
            elif choice == '4':
                await test_scanner()
            
            elif choice == '5':
                view_config()
            
            elif choice == '6':
                view_logs()
            
            elif choice == '7':
                print("\n👋 Goodbye! Trade safely!\n")
                sys.exit(0)
            
            else:
                print("\n❌ Invalid choice. Please enter 1-7.\n")
            
            input("\nPress Enter to continue...")
            print("\n" * 2)  # Clear screen effect
            
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye! Trade safely!\n")
            sys.exit(0)
        except Exception as e:
            print(f"\n❌ Error: {e}\n")
            input("Press Enter to continue...")


if __name__ == "__main__":
    asyncio.run(main())
