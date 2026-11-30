@echo off
REM Pulse 7/24 worker - botlar, SL/TP, limit emirleri, alarmlar. Arayuzle ayni klasor.
cd /d "%~dp0..\.."
set PULSE_SHARED=1
if not exist .venv\Scripts\python.exe (
  py -3.11 -m venv .venv || python -m venv .venv
  .venv\Scripts\python -m pip install -r requirements.txt
)
:loop
.venv\Scripts\python worker.py
echo Worker stopped - restarting in 30 s (Ctrl+C to quit) ...
timeout /t 30 /nobreak >nul
goto loop
