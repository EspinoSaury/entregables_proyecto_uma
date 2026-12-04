# Dashboard ejecutivo de la crisis, cifras v5 (E040)

Versión v5 del dashboard entregado (`originales/entregados/app_dashboard.py`, sin modificar). Mismas 4 preguntas para directivos.

```powershell
pip install streamlit pandas plotly
streamlit run app_dashboard_v5.py
```

Qué cambió respecto al entregado:
- Cifras del experimento E040 (modelo oficial v5, prueba 2022-2024, 73,751 cortes anuales de 33,239 créditos, 11,157 moras): sensibilidad 81.9% → 69.0% → 82.1%; 3,460 moras no detectadas (antes 2,014).
- Moras que el sistema dejó fuera (se detectaban con datos limpios): 1,474, con saldo de $697.8 millones. Reemplazan a los 422 excluidos y $224.6 millones del análisis original, que salían de otra base.
- Se quitaron las cifras de las 500 reestructuras: E040 no las simula. Se conserva la regla: nadie pierde una reestructura aprobada.
- Criterio de reactivación: AUC ≥ la de datos limpios menos 0.01 (0.874 en v5); antes 0.93, que el modelo v5 no alcanza ni con datos limpios.
- Costo: $1,255,808, igual que el informe (se quitó el +15% por Python de la tarifa técnica, que daba $1,300,147).

Regenerar las cifras: `python construir_datos.py` (corre e040.py) y después rearmar `app_dashboard_v5.py` desde `plantilla_app.py`.
