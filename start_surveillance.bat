@echo off
REM Script de lancement - Surveillance Continue
echo ========================================
echo   Surveillance Continue - Documents
echo ========================================
echo.
echo Activation de l'environnement virtuel...
call venv\Scripts\activate.bat

echo Lancement de la surveillance...
echo.
echo CTRL+C pour arreter
echo.
python main.py

pause
