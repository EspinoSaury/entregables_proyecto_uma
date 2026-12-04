@echo off
cd /d "%~dp0"
echo Instalando dependencias (numpy, joblib)...
python -m pip install numpy joblib
echo.
echo Midiendo escalamiento fuerte y debil (tarda unos minutos, no usar la laptop mientras corre)...
python escalamiento_debil.py
echo.
echo Listo. El resultado quedo en escalamiento_debil_resultados.csv en esta carpeta.
pause
