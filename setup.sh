#!/bin/bash
# NASDAQ Trading System - Setup Script

echo "╔═══════════════════════════════════════════════════════════╗"
echo "║                                                           ║"
echo "║     NASDAQ AUTOMATED TRADING SYSTEM - SETUP              ║"
echo "║                                                           ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""

# Check Python version
echo "🔍 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "   Found: Python $python_version"

if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

# Check pip
echo ""
echo "🔍 Checking pip..."
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is not installed. Installing..."
    sudo apt-get update
    sudo apt-get install -y python3-pip
fi
echo "   ✅ pip3 is available"

# Create virtual environment (optional but recommended)
echo ""
read -p "📦 Create virtual environment? (recommended) (y/n): " create_venv
if [[ $create_venv == "y" || $create_venv == "Y" ]]; then
    echo "   Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    echo "   ✅ Virtual environment created and activated"
fi

# Install Python packages
echo ""
echo "📥 Installing Python packages..."
echo "   This may take a few minutes..."
pip3 install -r requirements.txt
echo "   ✅ Python packages installed"

# Optional: Install TA-Lib
echo ""
read -p "📊 Install TA-Lib for advanced technical analysis? (y/n): " install_talib
if [[ $install_talib == "y" || $install_talib == "Y" ]]; then
    echo "   Installing TA-Lib..."
    
    # Check if on Ubuntu/Debian
    if command -v apt-get &> /dev/null; then
        echo "   Detected Ubuntu/Debian system"
        
        # Install dependencies
        sudo apt-get update
        sudo apt-get install -y build-essential wget
        
        # Download and install TA-Lib
        cd /tmp
        wget http://prdownloads.sourceforge.net/ta-lib/ta-lib-0.4.0-src.tar.gz
        tar -xzf ta-lib-0.4.0-src.tar.gz
        cd ta-lib/
        ./configure --prefix=/usr
        make
        sudo make install
        cd -
        
        # Install Python wrapper
        pip3 install ta-lib
        
        echo "   ✅ TA-Lib installed"
    else
        echo "   ⚠️  Automatic TA-Lib installation only supported on Ubuntu/Debian"
        echo "   Please install manually: https://github.com/mrjbq7/ta-lib"
    fi
fi

# Create necessary directories
echo ""
echo "📁 Creating directories..."
mkdir -p logs
mkdir -p data
mkdir -p reports
echo "   ✅ Directories created"

# Check TWS/Gateway
echo ""
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║              INTERACTIVE BROKERS SETUP                    ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""
echo "⚠️  IMPORTANT: Before running the trading system:"
echo ""
echo "1️⃣  Install TWS or IB Gateway:"
echo "   Download from: https://www.interactivebrokers.com/en/trading/tws.php"
echo ""
echo "2️⃣  Configure API Settings in TWS/Gateway:"
echo "   • Open TWS/Gateway"
echo "   • Go to: Edit → Global Configuration → API → Settings"
echo "   • Enable: 'Enable ActiveX and Socket Clients'"
echo "   • Set Socket Port:"
echo "     - Paper Trading: 7497"
echo "     - Live Trading: 7496"
echo "   • Enable: 'Allow connections from localhost only'"
echo "   • Disable: 'Read-Only API'"
echo "   • Click 'OK' and restart TWS/Gateway"
echo ""
echo "3️⃣  Subscribe to Market Data:"
echo "   • Log into Account Management"
echo "   • Go to: Trade → Market Data Subscriptions"
echo "   • Subscribe to: 'US Securities Snapshot and Futures Value Bundle'"
echo "   • Cost: ~\$1.50/month for real-time NASDAQ data"
echo ""
echo "4️⃣  Paper Trading Account:"
echo "   • If you don't have one, create at:"
echo "   • https://www.interactivebrokers.com/en/trading/trading-demo.php"
echo ""

# Final instructions
echo ""
echo "╔═══════════════════════════════════════════════════════════╗"
echo "║                    SETUP COMPLETE! 🎉                     ║"
echo "╚═══════════════════════════════════════════════════════════╝"
echo ""
echo "📋 Next Steps:"
echo ""
echo "1. Review and customize config.py"
echo "2. Start TWS or IB Gateway"
echo "3. Run: python3 launcher.py"
echo ""
echo "📚 Quick Commands:"
echo "   • Start Trading:  python3 main.py"
echo "   • Run Backtest:   python3 backtest.py"
echo "   • Test Scanner:   python3 scanner.py"
echo "   • Use Launcher:   python3 launcher.py"
echo ""
echo "📖 Read README.md for detailed documentation"
echo ""
echo "⚠️  REMEMBER: Always start with paper trading!"
echo ""
