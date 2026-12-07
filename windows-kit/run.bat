@echo off
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d %~dp0

where py >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python launcher "py" not found.
  echo Install Python 3.11 or 3.12 from https://www.python.org/downloads/
  echo and TICK the box "Add python.exe to PATH" during install. Then rerun this file.
  pause
  exit /b 1
)

if not exist venv (
  echo First run: creating venv and installing packages, please wait...
  py -3 -m venv venv || (echo [ERROR] venv creation failed & pause & exit /b 1)
  call venv\Scripts\activate.bat
  python -m pip install --upgrade pip >nul
  pip install -r requirements.txt || (echo [ERROR] pip install failed & pause & exit /b 1)
) else (
  call venv\Scripts\activate.bat
)

echo Making sure Windows Firewall lets the Linux peer call back on port 8790...
netsh advfirewall firewall delete rule name="A2A-Windows" >nul 2>nul
netsh advfirewall firewall add rule name="A2A-Windows" dir=in action=allow protocol=TCP localport=8790 >nul 2>nul
if errorlevel 1 echo [WARN] Could not add firewall rule. If Jonathan cannot call this PC, right-click run.bat and Run as Administrator once.

echo Starting A2A agent on port 8790. It self-registers to 10.20.11.179:8791. Keep this window open.
python server.py
pause
