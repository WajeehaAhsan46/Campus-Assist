@echo off
cd /d "%~dp0"
py -c "import pymongo" 2>nul || py -m pip install -r requirements.txt
py main.py
if errorlevel 1 pause
