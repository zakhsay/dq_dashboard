@echo off
REM Exécution planifiée du moteur DQ (snapshot du jour + export CSV).
REM Planification quotidienne à 06:00 :
REM   schtasks /Create /TN "DQ_Referentiel" /TR "\"%~f0\"" /SC DAILY /ST 06:00
cd /d "%~dp0.."
if not exist logs mkdir logs
python -m dq_engine run --export >> "logs\dq_%date:~-4%%date:~3,2%%date:~0,2%.log" 2>&1
exit /b %errorlevel%
