# Incidente crítico HPC — escalabilidad del componente de Cómputo Cognitivo

| Archivo | Qué es |
|---|---|
| `HPC_componente_cognitivo.ipynb` | Notebook entregable (celda por celda, ya ejecutado con los resultados del contenedor) |
| `hpc_bench.py` | Etapas E1 (conjunto bootstrap), E2 (puntuar cartera: bucle / vectorizado / núcleo NumPy / procesos), E3 (casos parecidos) |
| `hpc_ejecutar.py` | Corre el benchmark y guarda `resultados/resultados_<equipo>.csv` con verificaciones de igualdad |
| `hpc_analisis.py` | Métricas de la UCA (S, E, T_O, C, f), Amdahl/Gustafson, costo-rentabilidad, scale-up vs scale-out, figuras |
| `construir_notebook.py` | Regenera el notebook desde código |
| `robertuito_laptop.ipynb` | Análisis de sentimientos con RoBERTuito (753 comentarios) en laptop, sin Colab: reproduce las métricas y mide CPU y GPU (XLM-RoBERTa desactivado). Datos en `../../03_Computo_Cognitivo/analisis_sentimientos/datos`; resultados medidos en `resultados_robertuito_laptop/` |

**Datos:** `originales/trabajo/v2/s_v2/fotos_anuales_infonavit_v2.csv` (base sintética oficial v2, SHA 9931922d5630…). Semillas: `SEED + b` por miembro bootstrap; muestras con `random_state` 1, 3 y 5.
**Modelo:** logística v2 (C = 1) + calibración isotónica 2021, igual que el chatbot E007. No modifica v2, el chatbot ni umbrales.

## Correr en la laptop del equipo (Windows 11, Intel Core i7-13620H, 16 hilos)
```
pip install numpy pandas scikit-learn joblib threadpoolctl matplotlib
cd entregables/HPC
python hpc_ejecutar.py --datos ..\..\originales\trabajo\v2\s_v2\fotos_anuales_infonavit_v2.csv --equipo laptop_equipo
```
Tarda unos 3–5 minutos (prueba de 15 s: agregar `--rapido`). Luego abrir el notebook y ejecutar todo: lee todos los `resultados_*.csv` (excepto los de prueba) y compara equipos. Cerrar otros programas al medir y conectar el cargador.

**Colab:** subir la carpeta y el CSV, `!python hpc_ejecutar.py --datos fotos_anuales_infonavit_v2.csv --equipo colab`.

## Resultados (laptop Windows 11, Intel Core i7-13620H: 6 núcleos P + 4 E, 16 hilos, 16 GB RAM, RTX 5060 8 GB)
`resultados_laptop_intel_16hilos.csv` = la corrida del equipo con la etiqueta corregida (el original, `original_resultados_laptop_ryzen5.csv`, se conserva sin cambios; la etiqueta decía Ryzen 5 pero el equipo es un i7-13620H).
- Puntuar 917 mil créditos: en lote, 24.9 s con scikit-learn → 4.1 s con el núcleo NumPy (1 proceso) → 2.2 s (8 procesos). El bucle crédito por crédito (ruta del chatbot) costaría ≈ 25 h, extrapolado de 300 créditos. Todas las verificaciones de igualdad `True`.
- Procesos: S = 4.9 en la versión pesada (scikit-learn, 8 procesos); S = 1.9 en el núcleo NumPy; E1 ingenuo 3.5× más lento.
- Escalamiento débil: el rendimiento se satura en ~1.3 M créditos/s (límite de memoria). P = 12 más lento que P = 8 (CPU híbrido, desbalance).
- Recomendación: 6 procesos en la laptop para simular escenarios; nube innecesaria para la puntuación diaria.
