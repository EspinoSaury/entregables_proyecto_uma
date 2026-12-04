# E037 — Resultado y decisión

**Decisión (por la regla prerregistrada): la logística lineal (A) sigue siendo el modelo oficial, también en la base v5.**
La logística con curvas (B) cumple todo en s42, pero falla la condición 4: su Brier no es mejor en s1 ni en s2.

## Datos
- Base v5, generador SHA 59ec0de60893.
- Semillas de datos: s42 (ac74f76db1ec), s1 (3369dbe0b4e1) y s2 (ce2fd9020c4d).
- Partición: entrenar 2017–2020, calibrar 2021, probar 2022–2024. En s42 la prueba tiene 73,751 fotos y 11,157 eventos.

## Regla, condición por condición

| Condición | s42 (B = 1000) | s1 (B = 300) | s2 (B = 300) |
|---|---|---|---|
| 1. ΔAUC, límite inferior > 0.005 | ✔ [0.0075, 0.0105] | ✔ [0.0072, 0.0103] | ✔ [0.0066, 0.0092] |
| 2. Δsensibilidad con k, límite inferior > 0 | ✔ [0.009, 0.016] | ✔ [0.010, 0.016] | ✔ [0.009, 0.015] |
| 3. ΔBrier, límite superior ≤ 0 | ✔ [−0.00058, −0.00022] | **✖ [+0.00007, +0.00043]** | **✖ [−0.00023, +0.00011]** |
| 5. Ningún grupo pierde > 5 pp | ✔ (peor: ≤2.6 UMA, −3.0) | ✔ | ✔ |

## Métricas en s42 (cada modelo con su propio umbral de 80% de sensibilidad en 2021)

| Modelo | AUC | Brier | Alertas | Sensibilidad | Precisión |
|---|---|---|---|---|---|
| A. Logística lineal (oficial) | 0.884 | 0.0618 | 27.1% | 81.9% | 45.7% |
| B. Logística con curvas | 0.893 | 0.0614 | 24.2% | 81.7% | 51.2% |
| Random Forest | 0.893 | 0.0613 | 26.1% | 83.1% | 48.2% |
| XGBoost* | 0.891 | 0.0616 | 25.6% | 82.6% | 48.8% |
| Stacking de 3 redes* | 0.890 | 0.0619 | 27.8% | 82.7% | 45.2% |
| Red 3 Wide & Deep* | 0.890 | 0.0622 | 27.6% | 82.8% | 45.5% |
| Red 1 MLP* | 0.883 | 0.0628 | 29.9% | 82.4% | 43.8% |
| Red 2 profunda* | 0.885 | 0.0629 | 35.1% | 84.3% | 36.6% |

\* Promedio de las semillas 42, 1 y 2.

## Lectura
- **B ordena mejor a las personas de forma consistente en las 3 bases.** Su AUC es 0.8 a 0.9 puntos mayor y genera 2 a 3 puntos menos de alertas.
- **Su calibración no es consistentemente mejor.** La diferencia de Brier es de ±0.0004 sobre 0.062, menos de 1%, pero la regla exige que no sea peor y en s1 lo es.
- **La regla no se relaja después de ver los resultados.**
- **Con la v5, las redes siguen sin superar a la logística con curvas ni al Random Forest.** El stacking queda cerca de la logística lineal en AUC, pero con peor calibración (ECE de 0.008 contra 0.007).
- **Interpretabilidad de B:** las contribuciones por variable son exactas, con error de aditividad de 1.8e-15. La curva de la edad muestra la U: el riesgo baja de 1.2× a los 20 años a 0.9× entre los 30 y los 50, y sube a 2.8× después de los 65.
- **La curva de los meses sin empleo después de los 24 meses tiene poco soporte.** Solo 0.3% de las fotos de entrenamiento superan 24 meses y el máximo es 44 meses. A partir de ahí la curva es constante por extrapolación.
- **Equidad de B:** con el mismo número de alertas, B alerta a 92.6% de las personas de 60 años o más, contra 62.7% con A. Su mora real es de 39.1%. El grupo con ingreso ≤2.6 UMA pierde 3.0 pp de sensibilidad.

## Qué sigue
La migración de los entregables a la v5 continúa con el **modelo A**. Sus cifras en v5 (s42) son: AUC 0.884 (0.8845), umbral 0.0599 (probabilidad calibrada 6.3%), 27.1% de alertas, sensibilidad 81.9% y precisión 45.7%.

La forma de U de la edad se reporta como hallazgo de E032/E037 y como mejora candidata para cuando haya datos reales (E036 ya compara ambos modelos).

> **Corrección de redondeo (23-nov-2026):** la AUC del modelo oficial en v5 es 0.8845. Con tres decimales es **0.884**, no 0.885, y la sensibilidad es **81.9%** (0.8195), no 82.0%. Las cifras de los demás modelos no cambian.
