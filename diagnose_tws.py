"""
TWS Connection Diagnostic Tool
Identifies exactly why the connection is failing
"""
import asyncio
from ib_insync import IB
import socket
import sys

print("="*60)
print("TWS/IB Gateway Connection Diagnostic")
print("="*60)
print()

# Test 1: Check if port is open
print("[TEST 1] Checking if port 7497 is open...")
try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    result = sock.connect_ex(('127.0.0.1', 7497))
    sock.close()
    
    if result == 0:
        print("  ✅ Port 7497 is open and listening")
    else:
        print("  ❌ Port 7497 is CLOSED")
        print()
        print("  This means either:")
        print("  1. TWS/IB Gateway is not running")
        print("  2. API is not enabled in TWS")
        print("  3. Wrong port number (should be 7497 for paper)")
        print()
        print("  SOLUTION:")
        print("  - Make sure TWS or IB Gateway is RUNNING")
        print("  - Check you're logged in")
        print("  - Go to: Edit → Global Configuration → API → Settings")
        print("  - Verify Socket Port is 7497")
        sys.exit(1)
except Exception as e:
    print(f"  ❌ Error checking port: {e}")
    sys.exit(1)

print()

# Test 2: Check TWS is responding
print("[TEST 2] Checking TWS/Gateway is responding...")
print("  Attempting connection with 10 second timeout...")
print()

async def test_connection():
    ib = IB()
    
    try:
        # Try to connect
        await ib.connectAsync(
            host='127.0.0.1',
            port=7497,
            clientId=999,
            timeout=10
        )
        
        print("  ✅ CONNECTION SUCCESSFUL!")
        print()
        
        # Get account info
        print("[TEST 3] Getting account information...")
        accounts = ib.managedAccounts()
        print(f"  ✅ Connected to account(s): {accounts}")
        print()
        
        # Test data access
        print("[TEST 4] Testing market data access...")
        from ib_insync import Stock
        
        contract = Stock('AAPL', 'SMART', 'USD')
        await ib.qualifyContractsAsync(contract)
        print(f"  ✅ Successfully qualified contract for AAPL")
        
        ticker = ib.reqMktData(contract)
        await asyncio.sleep(2)
        
        if ticker.last or ticker.close:
            price = ticker.last if ticker.last == ticker.last else ticker.close
            print(f"  ✅ Received market data: AAPL = ${price:.2f}")
        else:
            print("  ⚠️  No market data received (market might be closed)")
        
        ib.cancelMktData(contract)
        print()
        
        # Test historical data
        print("[TEST 5] Testing historical data access...")
        try:
            bars = await ib.reqHistoricalDataAsync(
                contract=contract,
                endDateTime='',
                durationStr='1 D',
                barSizeSetting='1 hour',
                whatToShow='TRADES',
                useRTH=True,
                formatDate=1
            )
            
            if bars:
                print(f"  ✅ Received {len(bars)} historical bars")
            else:
                print("  ⚠️  No historical data (might need data subscription)")
        except Exception as e:
            print(f"  ⚠️  Historical data error: {e}")
        
        print()
        print("="*60)
        print("ALL TESTS PASSED!")
        print("="*60)
        print()
        print("Your TWS connection is working correctly.")
        print("You can now run any of the trading scripts.")
        print()
        
        # Disconnect
        ib.disconnect()
        
    except ConnectionRefusedError:
        print("  ❌ CONNECTION REFUSED")
        print()
        print("  TWS/Gateway is running but refusing connections.")
        print()
        print("  COMMON CAUSES:")
        print("  1. API is not enabled in TWS")
        print("  2. 'Read-Only API' is checked (must be UNCHECKED)")
        print("  3. Wrong port (paper = 7497, live = 7496)")
        print("  4. TWS needs to be restarted after changing settings")
        print()
        print("  FIX:")
        print("  1. In TWS: Edit → Global Configuration → API → Settings")
        print("  2. Check ✅ 'Enable ActiveX and Socket Clients'")
        print("  3. Socket Port: 7497")
        print("  4. UNCHECK ❌ 'Read-Only API'")
        print("  5. Click OK")
        print("  6. CLOSE and RESTART TWS completely")
        print("  7. Run this test again")
        
    except TimeoutError:
        print("  ❌ CONNECTION TIMEOUT")
        print()
        print("  TWS is not responding in time.")
        print()
        print("  POSSIBLE CAUSES:")
        print("  1. TWS is still loading/starting up")
        print("  2. TWS is frozen or hung")
        print("  3. Firewall is blocking the connection")
        print()
        print("  FIX:")
        print("  1. Wait for TWS to fully load (can take 1-2 minutes)")
        print("  2. Restart TWS if it seems frozen")
        print("  3. Temporarily disable Windows Firewall to test")
        
    except Exception as e:
        print(f"  ❌ UNEXPECTED ERROR: {type(e).__name__}")
        print(f"  {e}")
        print()
        print("  This is an unusual error. Please:")
        print("  1. Restart TWS completely")
        print("  2. Check TWS error logs")
        print("  3. Try IB Gateway instead of TWS")

try:
    asyncio.run(test_connection())
except KeyboardInterrupt:
    print("\n\nTest interrupted by user")
except Exception as e:
    print(f"\n\nFatal error: {e}")

print()
input("Press Enter to exit...")
