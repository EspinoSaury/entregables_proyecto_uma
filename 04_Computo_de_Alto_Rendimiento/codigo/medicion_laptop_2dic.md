# Mediciones en la laptop del equipo (2 dic 2026, Intel i7-13620H, 16 hilos)

| Proceso | Resultado |
|---|---|
| Generador v5 (entrada: base v5, que trae las 37 columnas que lee de la v1) | mediana de 3 corridas: 9.1 s (8.7 a 9.9); pico de memoria 1,197 MB |
| Búsqueda SARIMA, 72 modelos (e042_sarima_inpc.py) | 27.64 s en serie; 8.05 s con 16 procesos; speedup 3.43; eficiencia 21% |
| Simulador del Producto 3 (p3_paralelo.py, semillas 1 a 4) | serial 122.9 s; paralelo con 4 procesos 33.6 s; speedup 3.66; eficiencia 91%; 12 archivos comparados, idénticos |
| Sentimientos (RoBERTuito, 753 comentarios; medido el 3 dic, Windows 11, Python 3.13, torch 2.11+cu128, preprocesamiento pysentimiento) | CPU: 35.4 ms por comentario en lote (≈ 27 s los 753) y 23.8 ms uno a la vez. GPU RTX 5060: 3.8 ms por comentario en lote (≈ 2.9 s; 9.3× la CPU) y 13.8 ms uno a la vez (1.7×). Mismas predicciones en CPU y GPU: exactitud 0.724, F1 macro 0.632 (IC 95% 0.54 a 0.71), recall de negativos 62%, 6 de 10 positivos. Datos: 03_Computo_Cognitivo/analisis_sentimientos/resultados_robertuito_laptop/. XLM-RoBERTa no se corrió aquí (falla de conversión del tokenizador en transformers 5.25); sus valores son los de Colab. |

Las corridas anteriores a la corrección de rutas y de codificación en Windows dieron tiempos de procesos que se cayeron; no se usan.
