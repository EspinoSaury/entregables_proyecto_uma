@echo off
cd /d "%~dp0"
python -m pip install numpy joblib scikit-learn
python medir_procesos_laptop.py
echo.
echo Listo. Resultado en medir_procesos_laptop_resultados.csv
pause
