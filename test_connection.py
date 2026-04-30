"""
Simple TWS/Gateway Connection Test
Run this to verify your IBKR connection works
"""
from ib_insync import IB
import time

print("="*60)
print("TWS/IB Gateway Connection Test")
print("="*60)
print()

# Test configuration
HOST = '127.0.0.1'
PORT = 7497  # Paper trading port
CLIENT_ID = 999

print(f"Attempting to connect to:")
print(f"  Host: {HOST}")
print(f"  Port: {PORT}")
print(f"  Client ID: {CLIENT_ID}")
print()

print("Make sure TWS or IB Gateway is:")
print("  1. Running and logged in")
print("  2. API is enabled (Edit -> Global Configuration -> API)")
print("  3. Port is set to 7497")
print("  4. 'Read-Only API' is UNCHECKED")
print()

input("Press Enter when TWS/Gateway is ready...")
print()

ib = IB()

try:
    print("Connecting...")
    ib.connect(HOST, PORT, clientId=CLIENT_ID, timeout=10)
    
    print()
    print("="*60)
    print("SUCCESS! Connected to IBKR")
    print("="*60)
    print()
    
    # Get account info
    accounts = ib.managedAccounts()
    print(f"Managed Accounts: {accounts}")
    
    # Get account summary
    print()
    print("Getting account summary...")
    time.sleep(2)
    
    account_values = ib.accountValues()
    
    # Find net liquidation value
    for item in account_values:
        if item.tag == 'NetLiquidation' and item.currency == 'USD':
            print(f"Account Value: ${float(item.value):,.2f}")
            break
    
    print()
    print("Connection test PASSED!")
    print("Your IBKR API connection is working correctly.")
    print()
    print("You can now run the trading system:")
    print("  python launcher.py")
    print()
    
    # Disconnect
    time.sleep(1)
    ib.disconnect()
    print("Disconnected successfully")
    
except ConnectionRefusedError as e:
    print()
    print("="*60)
    print("CONNECTION REFUSED")
    print("="*60)
    print()
    print(f"Error: {e}")
    print()
    print("This means TWS/Gateway is either:")
    print("  1. Not running")
    print("  2. API is not enabled")
    print("  3. Wrong port number")
    print()
    print("SOLUTION:")
    print("  1. Make sure TWS or IB Gateway is RUNNING")
    print("  2. In TWS: Edit -> Global Configuration -> API -> Settings")
    print("  3. Check 'Enable ActiveX and Socket Clients'")
    print("  4. Socket Port should be 7497")
    print("  5. UNCHECK 'Read-Only API'")
    print("  6. Click OK and RESTART TWS")
    print()
    print("Then run this test again.")
    print()
    
except TimeoutError as e:
    print()
    print("="*60)
    print("CONNECTION TIMEOUT")
    print("="*60)
    print()
    print("TWS/Gateway didn't respond in time.")
    print()
    print("Possible causes:")
    print("  1. TWS is still loading (wait a bit longer)")
    print("  2. Firewall is blocking the connection")
    print("  3. Wrong port number")
    print()
    
except Exception as e:
    print()
    print("="*60)
    print("CONNECTION ERROR")
    print("="*60)
    print()
    print(f"Error type: {type(e).__name__}")
    print(f"Error message: {e}")
    print()
    print("Check TWS_CONNECTION_HELP.md for troubleshooting steps.")
    print()

finally:
    if ib.isConnected():
        ib.disconnect()

print("="*60)
input("\nPress Enter to exit...")
