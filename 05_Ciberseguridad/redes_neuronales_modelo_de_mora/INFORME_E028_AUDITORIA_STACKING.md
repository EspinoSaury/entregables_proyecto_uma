# E028 — Auditoría del stacking de redes contra la logística v2 oficial

Fecha: 22-nov-2026. Prerregistro: `experimentos/E028_auditoria_stacking/PREREGISTRO.md`, escrito antes de correr. **Datos sintéticos.** No se modificó el chatbot, el modelo oficial ni los umbrales. Cierra el hallazgo M10.

## Decisión
**La logística v2 sigue como modelo oficial.** En la base v2 el stacking de 3 redes no cumple ninguna de las condiciones de la regla, con ninguna de las 3 semillas. Las tres redes quedan documentadas como la comparación que pidió la UCA de Ciberseguridad. Todas predicen `vence_12m` con MLP importado de librería y redes Keras, con la variable objetivo explícita.

## Base v2 (oficial): prueba 2022–2024, 81,821 fotos, 8,861 eventos
Presupuesto de alertas k = 14,861 (18.2%): lo que marca la política oficial con su umbral de 0.0456.

| Modelo (media de 3 semillas) | AUC | PR-AUC | Brier | ECE | Sensibilidad con k | Precisión con k |
|---|---|---|---|---|---|---|
| **Oficial: logística + isotónica** | **0.901** | **0.715** | **0.0451** | 0.0066 | 82.2% | 49.0% |
| Stacking (3 redes + logística) | 0.899 | 0.703 | 0.0457 | 0.0065 | 82.3% | 49.1% |
| Red 3 Wide & Deep | 0.897 | 0.693 | 0.0466 | 0.0130 | 82.2% | 49.0% |
| XGBoost | 0.896 | 0.704 | 0.0458 | 0.0108 | 82.1% | 48.9% |
| Red 1 MLP | 0.895 | 0.699 | 0.0464 | 0.0124 | 81.8% | 48.8% |
| Red 2 profunda | 0.893 | 0.693 | 0.0459 | 0.0138 | 81.7% | 48.7% |

**Diferencias stacking − oficial**, con IC de 95% por bootstrap pareado por crédito (B = 1,000 en la semilla 42; 300 en las otras):

| Semilla | ΔAUC | ΔSensibilidad con k | ΔBrier | Cumple la regla |
|---|---|---|---|---|
| 42 | −0.0017 [−0.0028, −0.0006] | +0.0009 [−0.0018, +0.0037] | +0.0006 [+0.0005, +0.0007] | No |
| 1 | −0.0019 [−0.0034, −0.0006] | +0.0003 [−0.0026, +0.0026] | +0.0004 [+0.0002, +0.0005] | No |
| 2 | −0.0032 [−0.0053, −0.0010] | +0.0008 [−0.0026, +0.0030] | +0.0007 [+0.0005, +0.0008] | No |

**Lectura:**
- El stacking es ligeramente **peor** en AUC y en Brier, con intervalos que excluyen el cero. Con el mismo número de alertas detecta lo mismo.
- Ninguna red sola supera a la logística.
- La explicación es la del diagnóstico de la v2: el generador produce una relación casi aditiva, que la logística ya captura, y las redes no tienen nada extra que aprender.
- **Equidad (semilla 42, presupuesto k):** sensibilidad por sexo de 82.0% contra 82.5% (oficial) y 82.1% contra 82.5% (stacking). Las diferencias entre grupos son iguales en los dos modelos. Con empleo formal, los dos detectan solo 13–14% de los eventos: es el límite que ya se conocía.

## Sensibilidad: base v4 experimental (E027, s42), misma proporción de alertas (18.2%)
El umbral de 0.0456 no se transfiere a la v4: allí marca 99.8% de las fotos. Por eso se fijó la misma proporción de alertas que en la v2.

| Modelo | AUC | PR-AUC | Brier | Sensibilidad con 18.2% |
|---|---|---|---|---|
| Oficial: logística + isotónica | 0.766 | 0.522 | 0.0704 | 57.6% |
| Stacking | 0.777 | 0.530 | 0.0700 | 60.8% |
| XGBoost | 0.784 | 0.539 | 0.0699 | 62.0% |
| *Logística con splines en edad (exploratorio, no prerregistrado)* | *0.787* | — | — | *61.6%* |

- En la v4 el stacking sí cumple la regla: ΔAUC +0.011 [+0.007, +0.015]; Δsensibilidad +3.2 pp [+2.6, +3.8]; ΔBrier −0.0003.
- **Pero la ventaja viene de un solo patrón no lineal.** En la v4, la pérdida de empleo por edad tiene forma de U (ENOE: 60–66 años, 52.5% anual). La logística con edad lineal no puede representarla: con 60 años o más detecta 74.6% de los eventos contra 95.4% del stacking.
- Una **logística con splines en edad**, que sigue siendo interpretable, iguala o supera al stacking y a XGBoost (AUC 0.787). En la v2 los splines no cambian nada (0.901).
- **Conclusión de la sensibilidad:** si algún día se adoptara la v4, la mejora indicada es agregar la forma de la edad a la logística, no cambiar a redes.

## Costo de cómputo (CPU de 2 núcleos, para el informe HPC)
- Logística: 1–2 s. MLP: 0.4–0.7 s. XGBoost: 0.5–0.9 s.
- Red profunda: 6–16 s. Wide & Deep: 6–19 s.
- Más tiempo y menos interpretabilidad, sin ganancia en la v2.

## Archivos
- `experimentos/E028_auditoria_stacking/`: prerregistro, `e028.py` y logs.
- `resultados/E028_auditoria_stacking/{v2, v4, v4_kfrac}/`: métricas por semilla, resumen con IC, equidad y calibración por deciles.
- La carpeta `v4/` usa el umbral de la v2 (presupuesto degenerado, 99.8%) y se conserva solo como registro; la válida es `v4_kfrac/`.

## Pendientes derivados
- En la propuesta (Producto 3) y en el documento: decir «modelo oficial: logística; redes como comparación», y que el AUC de 0.901 depende del supuesto de recuperación laboral de la v2 (E027: 0.77 en la v4).
- Corregir la tabla de materias de la propuesta: Ciberseguridad no usa las redes para detectar registros alterados.
