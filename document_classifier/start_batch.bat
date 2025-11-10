@echo off
REM Script de lancement - Traitement Par Lot
echo ========================================
echo   Traitement Par Lot - Documents
echo ========================================
echo.

REM Demander le dossier d'entree
set /p INPUT_FOLDER="Dossier a traiter (ex: C:\Mes_Documents): "

if "%INPUT_FOLDER%"=="" (
    echo ERREUR: Aucun dossier specifie
    pause
    exit /b 1
)

echo.
echo Activation de l'environnement virtuel...
call venv\Scripts\activate.bat

echo Lancement du traitement par lot...
echo Dossier: %INPUT_FOLDER%
echo.
python batch_processor.py --input "%INPUT_FOLDER%"

echo.
echo ========================================
pause
