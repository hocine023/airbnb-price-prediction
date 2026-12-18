@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 goto echec
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto echec
echo Ouvrir http://127.0.0.1:8000 dans le navigateur.
".venv\Scripts\python.exe" lancer.py web
if errorlevel 1 goto echec
exit /b
:echec
echo Verifier Python 3.12 et les messages ci-dessus.
pause
