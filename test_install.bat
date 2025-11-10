@echo off
REM Script de test d'installation
echo ========================================
echo   Test d'Installation
echo ========================================
echo.
echo Activation de l'environnement virtuel...
call venv\Scripts\activate.bat

echo Execution des tests...
echo.
python test_installation.py

echo.
echo ========================================
pause
