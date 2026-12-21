@echo off
title AI Opportunity Assistant
cd /d "%~dp0"
echo ============================================
echo   AI Opportunity Assistant - starting...
echo ============================================
echo.
if not exist "venv\Scripts\python.exe" (
    echo First time setup: creating environment...
    py -m venv venv
    if errorlevel 1 (
        echo.
        echo Python nahi mila. Pehle python.org se Python install karein,
        echo install ke waqt "Add Python to PATH" par tick zaroor karein.
        pause
        exit /b 1
    )
)
call venv\Scripts\activate.bat
echo Installing / checking packages...
pip install -r requirements.txt
echo Preparing database...
python manage.py migrate
python manage.py seed_opportunities
echo.
echo Browser khul raha hai: http://127.0.0.1:8000
echo Band karne ke liye is window mein Ctrl+C dabayein.
echo.
start "" http://127.0.0.1:8000
python manage.py runserver
pause
