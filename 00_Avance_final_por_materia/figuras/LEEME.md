# Figuras del avance final

`generar_figuras.py` genera las 18 gráficas de `png/` a partir de los archivos de resultados del repositorio
(`resultados/E0xx_*`). Se corre desde la raíz del repositorio:

    python figuras/generar_figuras.py

Cada figura imprime su fuente al pie. Ninguna cifra se escribe a mano, salvo dos:
- las del análisis de sentimientos (notebook 08);
- las de valor ganado (plan de recuperación, corte del 9 de octubre).

| Figura | Qué muestra | Documento |
|---|---|---|
| F01 | AUC y alertas de los 8 modelos (E037) | 00, 01, 05 |
| F02 | Curvas ROC y precisión-sensibilidad del modelo oficial | 00, 03 |
| F03 | Calibración por deciles (E039) | 03 |
| F04 | Coeficientes de la logística oficial | 00 |
| F05 | Mora por edad, observada contra predicha | 01, 06 |
| F06 | Crisis de Analítica en v5 (E040) | 01 |
| F07 | Producto 3: alternativas A0-A4 (E029) | 01 |
| F08 | Flujo del escalamiento a 917 mil casos (E035b) | 01 |
| F09 | Base v5 contra Infonavit real (E034) | 00, 06 |
| F10 | IMOR anual de la base v5 | 06 |
| F11 | Extracción: reglas contra LLM ajustado (E038) | 03 |
| F12 | LLM por lotes en la GPU (E038b) | 03, 04 |
| F13 | «Qué pasaría si» con el asistente completo | 03 |
| F14 | Sentimiento y temas en 753 comentarios reales | 03 |
| F15 | SISD, SIMD y MIMD; escalamiento fuerte (HPC) | 04 |
| F16 | Whisper en CPU y GPU | 04 |
| F17 | Detector de integridad: 3 redes, 4 ataques | 00, 05 |
| F18 | Valor ganado al 9 de octubre | 02 |

## Construcción de la base (generar_figuras_base.py)

| Figura | Qué muestra | Documento |
|---|---|---|
| F19 | Lognormal ajustada por máxima verosimilitud a los rangos reales de ingreso del SNIIV | 06 |
| F20 | Qué hace quien pierde el empleo formal y pérdida por edad (ENOE, E048 y E026); script `generar_figura_f20_decision.py` | Documento final, figura 3.2 |
| F21 | Calibración de los 3 parámetros libres contra la cartera real (E034) | 06 |
| F22 | Tres créditos de la base mes a mes (panel mensual) | 06 |

`generar_figuras_diagnostico.py` genera F23 a F28 del capítulo 4 del documento final ("Diagnóstico basado en datos")
a partir de la base v5 (semilla 42) y su panel mensual:

    python figuras/generar_figuras_diagnostico.py

| Figura | Qué muestra | Documento |
|---|---|---|
| F23 | Brecha SM-UMA: crecimiento desde 2017, brecha acumulada y situación por año de otorgamiento | Documento final, 4.5 |
| F24 | Comportamiento de la cartera cada diciembre de 2017 a 2025 | Documento final, 4.6 |
| F25 | Distribuciones de edad, salario, PTI y saldo entre monto | Documento final, 4.3 |
| F26 | Mora a 12 meses por decil de cada variable y por meses sin empleo | Documento final, 4.3 |
| F27 | Correlaciones de Spearman con la mora | Documento final, 4.3 |
| F28 | Mora por empleo y edad, y curva de ganancia del modelo oficial | Documento final, 4.7 |

`generar_figuras_eda_extra.py` agrega al EDA (sección 4.3) gráficas de otros tipos:

    python figuras/generar_figuras_eda_extra.py

| Figura | Qué muestra | Tipo | Documento |
|---|---|---|---|
| F29 | Saldo/monto por esquema, PTI por estado y veces pagado por año | Caja y violín | Documento final, figura 4.2 |
| F30 | Monto prestado contra saldo actual por esquema | Dispersión | Documento final, figura 4.3 |
| F31 | Créditos en dos componentes principales y cargas de cada variable | PCA (dispersión y biplot) | Documento final, figura 4.6 |

Desde que se agregaron estas figuras, los números del capítulo 4 cambiaron: F26 es la 4.4, F27 la 4.5, F23 la 4.7, F24 la 4.8 y F28 la 4.9.

`generar_figuras_complemento.py` agrega las gráficas de los resultados que se incorporaron al documento al final (capítulos 6 y 8):

    python figuras/generar_figuras_complemento.py

| Figura | Qué muestra | Documento |
|---|---|---|
| F32 | Matriz de decisión ponderada de herramientas (D1 a D5), con la opción adoptada y la sensibilidad con pesos iguales | Documento final, figura 8.3 |
| F33 | Speedup y eficiencia de las cuatro pruebas de HPC y escalamiento horizontal de 1,000 escenarios | Documento final, figura 6.13 |
| F34 | AUC de la logística y las redes (v2 y v5) y cartera en alerta para 80% de detección | Documento final, figura 6.18 |
| F35 | Presupuesto valorizado por rubro: línea base y ajustado | Documento final, figura 8.1 |
| F36 | Robustez: más variables (E032), reforma de 2025 (E020) y datos mínimos para recalibrar (E022) | Documento final, figura 6.19 |
| F37 | Validación externa: mora con y sin empleo y saldo en REA, real contra v2, v4 y v5 (E033) | Documento final, figura 6.20 |
| F38 | Cartera vencida 2030 por grupo y alternativa, y qué elige A4 (E029, S4 v5) | Documento final, figura 6.7 |
| F39 | Capacidad y costo del asistente de voz en AWS: fórmula de clase contra cola M/M/c, y tiempo de respuesta según la carga (usa entregables/HPC/capacidad_voz.py) | Documento final, figura 6.15 |
| F40 | Inflación observada y abanico del pronóstico SARIMA(0,1,1)(0,1,1)12 a dic-2029 con los supuestos de los escenarios, y validación con origen móvil contra pronósticos ingenuos (usa los resultados de E042) | Documento final, figura 6.21 |
| F41 | Modelo roofline del i7-13620H, la RTX 5060 Laptop y la A10G con el Rmax medido, y aceleración de la GPU que predicen el cálculo y la memoria contra la medida con Whisper (usa entregables/HPC/rpeak_roofline.py) | Documento final, figura 6.16 |

Con estas figuras, la numeración cambió: en el capítulo 6, las antiguas 6.7 a 6.11 pasan a 6.8 a 6.12, la 6.12 pasa a 6.14 y la 6.13 (redes en ciberseguridad) a 6.17, porque la 6.16 es el roofline (F41) y la 6.21 el SARIMA (F40); en el capítulo 8, el valor ganado pasa a ser la figura 8.2.


## Cambio del 27-nov-2026: cada figura apoya una decisión
Todas las figuras llevan un título que dice la conclusión y, debajo, la línea «→ Decisión: …» (diccionario `DECISION` en `generar_figuras.py`). Orden para regenerar: `generar_figuras.py`, `generar_figuras_base.py`, `generar_figuras_diagnostico.py`, `generar_figuras_eda_extra.py`, `generar_figuras_complemento.py`, `generar_figuras_p3_corregido.py` y al final `generar_figura_f20_decision.py` (los dos últimos sobrescriben F07, F38 y F20). F42 es la captura del tablero.
