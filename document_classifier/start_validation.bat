@echo off
REM Script de lancement - Interface Validation
echo ========================================
echo   Interface Validation Manuelle
echo ========================================
echo.
echo Activation de l'environnement virtuel...
call venv\Scripts\activate.bat

echo Lancement de l'interface web...
echo.
echo L'interface s'ouvrira dans votre navigateur
echo URL: http://localhost:8501
echo.
echo CTRL+C pour arreter
echo.
streamlit run validation_ui.py

pause
