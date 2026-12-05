@echo off
REM ============================================================
REM DBA AI Assistant - Quick Setup Script
REM ============================================================
REM This script automates the initial setup process
REM ============================================================

echo.
echo ============================================================
echo   DBA AI Assistant - Setup Script
echo ============================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.12+ from https://www.python.org/
    pause
    exit /b 1
)

echo [OK] Python is installed
echo.

REM Check Python version
python -c "import sys; exit(0 if sys.version_info >= (3, 12) else 1)"
if errorlevel 1 (
    echo [WARNING] Python 3.12+ is recommended
    echo Current version may work but is not tested
    echo.
)

REM Create virtual environment
echo [1/6] Creating virtual environment...
if not exist venv (
    python -m venv venv
    echo [OK] Virtual environment created
) else (
    echo [OK] Virtual environment already exists
)
echo.

REM Activate virtual environment
echo [2/6] Activating virtual environment...
call venv\Scripts\activate.bat
echo [OK] Virtual environment activated
echo.

REM Install dependencies
echo [3/6] Installing Python dependencies...
echo This may take a few minutes...
pip install --upgrade pip >nul 2>&1
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)
echo [OK] Dependencies installed successfully
echo.

REM Create .env file if it doesn't exist
echo [4/6] Setting up environment configuration...
if not exist .env (
    echo [INFO] Creating .env file from template...
    copy .env.example .env >nul
    echo [OK] .env file created
    echo.
    echo ============================================================
    echo   IMPORTANT: Configure your .env file!
    echo ============================================================
    echo.
    echo Please edit .env file and configure:
    echo   1. Generate SECRET_KEY and JWT_SECRET_KEY
    echo   2. Set database credentials
    echo   3. Add AI API key (Claude or OpenAI)
    echo   4. Set default admin password
    echo.
    echo Use this command to generate secure keys:
    echo   python -c "import secrets; print(secrets.token_hex(32))"
    echo.
    echo ============================================================
) else (
    echo [OK] .env file already exists
)
echo.

REM Create logs directory
echo [5/6] Creating logs directory...
if not exist logs (
    mkdir logs
    echo [OK] Logs directory created
) else (
    echo [OK] Logs directory already exists
)
echo.

REM Generate security keys helper
echo [6/6] Generating sample security keys...
echo.
echo ============================================================
echo   Sample Security Keys (Copy to .env file)
echo ============================================================
python -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))"
python -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_hex(32))"
echo ============================================================
echo.

REM Setup complete
echo.
echo ============================================================
echo   Setup Complete!
echo ============================================================
echo.
echo Next steps:
echo   1. Edit .env file with your configuration
echo   2. Run the database initialization script:
echo      database\init_assistant_db.sql
echo   3. Start the application:
echo      python run.py
echo.
echo For detailed instructions, see README.md
echo ============================================================
echo.

pause
