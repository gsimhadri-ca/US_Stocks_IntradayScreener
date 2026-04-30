@echo off
REM NASDAQ Trading System - Windows Setup Script
COLOR 0A

echo ===============================================================
echo.
echo     NASDAQ AUTOMATED TRADING SYSTEM - SETUP (Windows)
echo.
echo ===============================================================
echo.

REM Check Python installation
echo [1/5] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo.
    echo Please install Python 3.8 or higher from:
    echo https://www.python.org/downloads/
    echo.
    echo Make sure to check "Add Python to PATH" during installation!
    pause
    exit /b 1
)

python --version
echo [OK] Python is installed
echo.

REM Check pip
echo [2/5] Checking pip...
python -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] pip is not available
    echo Installing pip...
    python -m ensurepip --upgrade
)
echo [OK] pip is available
echo.

REM Create virtual environment
echo [3/5] Would you like to create a virtual environment? (Recommended)
set /p CREATE_VENV="Create virtual environment? (y/n): "
if /i "%CREATE_VENV%"=="y" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
    echo [OK] Virtual environment created and activated
) else (
    echo Skipping virtual environment creation
)
echo.

REM Upgrade pip
echo [4/5] Upgrading pip...
python -m pip install --upgrade pip
echo.

REM Install requirements
echo [5/5] Installing required packages...
echo This may take a few minutes...
echo.

python -m pip install ib_insync==0.9.86
python -m pip install pandas==2.0.3
python -m pip install numpy==1.24.3
python -m pip install vectorbt==0.26.1
python -m pip install pytz==2023.3
python -m pip install python-dateutil==2.8.2
python -m pip install matplotlib==3.7.2
python -m pip install plotly==5.16.1

echo.
echo [OK] Core packages installed
echo.

REM Optional TA-Lib (more complex on Windows)
echo ===============================================================
echo Optional: TA-Lib Installation
echo ===============================================================
echo.
echo TA-Lib installation on Windows requires pre-built binaries.
echo.
set /p INSTALL_TALIB="Install TA-Lib? (y/n): "
if /i "%INSTALL_TALIB%"=="y" (
    echo.
    echo Installing TA-Lib...
    echo Note: If this fails, you'll need to install manually.
    echo.
    python -m pip install TA-Lib
    if errorlevel 1 (
        echo.
        echo [WARNING] TA-Lib installation failed
        echo.
        echo Manual installation steps:
        echo 1. Download the appropriate .whl file from:
        echo    https://github.com/cgohlke/talib-build/releases
        echo 2. Install with: pip install downloaded_file.whl
        echo.
        echo The system will work without TA-Lib.
        echo.
    ) else (
        echo [OK] TA-Lib installed successfully
    )
)
echo.

REM Create necessary directories
echo Creating project directories...
if not exist "logs" mkdir logs
if not exist "data" mkdir data
if not exist "reports" mkdir reports
echo [OK] Directories created
echo.

REM Setup complete
echo ===============================================================
echo                    SETUP COMPLETE!
echo ===============================================================
echo.
echo ===============================================================
echo              INTERACTIVE BROKERS SETUP
echo ===============================================================
echo.
echo IMPORTANT: Before running the trading system:
echo.
echo 1. Install TWS or IB Gateway:
echo    Download from: https://www.interactivebrokers.com/en/trading/tws.php
echo.
echo 2. Configure API Settings in TWS/Gateway:
echo    - Open TWS/Gateway
echo    - Go to: Edit -^> Global Configuration -^> API -^> Settings
echo    - Enable: "Enable ActiveX and Socket Clients"
echo    - Set Socket Port:
echo      * Paper Trading: 7497
echo      * Live Trading: 7496
echo    - Enable: "Allow connections from localhost only"
echo    - Disable: "Read-Only API"
echo    - Click "OK" and restart TWS/Gateway
echo.
echo 3. Subscribe to Market Data:
echo    - Log into Account Management
echo    - Go to: Trade -^> Market Data Subscriptions
echo    - Subscribe to: "US Securities Snapshot and Futures Value Bundle"
echo    - Cost: ~$1.50/month for real-time NASDAQ data
echo.
echo 4. Paper Trading Account:
echo    - If you don't have one, create at:
echo    - https://www.interactivebrokers.com/en/trading/trading-demo.php
echo.
echo ===============================================================
echo                    NEXT STEPS
echo ===============================================================
echo.
echo 1. Review and customize config.py
echo 2. Start TWS or IB Gateway
echo 3. Run: python launcher.py
echo.
echo Quick Commands:
echo   - Start Trading:  python main.py
echo   - Run Backtest:   python backtest.py
echo   - Test Scanner:   python scanner.py
echo   - Use Launcher:   python launcher.py
echo.
echo Read README.md for detailed documentation
echo.
echo WARNING: Always start with paper trading!
echo.
echo ===============================================================

if /i "%CREATE_VENV%"=="y" (
    echo.
    echo NOTE: Virtual environment is activated.
    echo To activate it in future sessions, run:
    echo   venv\Scripts\activate.bat
    echo.
)

pause
