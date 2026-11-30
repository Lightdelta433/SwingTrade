@echo off
REM Pulse arayuzu (Streamlit) - bu pencere acik kaldikca calisir.
cd /d "%~dp0..\.."
set PULSE_SHARED=1
if not exist .venv\Scripts\python.exe (
  echo Ilk kurulum: sanal ortam ve paketler ...
  py -3.11 -m venv .venv || python -m venv .venv
  .venv\Scripts\python -m pip install -r requirements.txt
)
.venv\Scripts\python -m streamlit run app.py --server.headless true
pause
