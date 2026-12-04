# E037c — La regla prerregistrada de E037 aplicada a TODOS los modelos (1 de diciembre de 2026)

**Decisión: la logística lineal calibrada (A) sigue como modelo oficial. Ningún candidato cumple las 5 condiciones en las 3 bases.**

## Qué se hizo
- E037 aplicó la regla solo a la logística con curvas (B). Random Forest, XGBoost y las redes eran «referencias» y no compitieron.
- Aquí se aplica la misma regla (condiciones 1, 2, 3 y 5 en cada base; la 4 se evalúa repitiendo en las bases 1 y 2) a todos los modelos.
- Bases: s42, s1 y s2 de la v5. Las bases s1 y s2 se regeneraron con `generador_infonavit_v5.py` y reproducen las huellas SHA-256 de E037 (ac74f76db1ec, 3369dbe0b4e1, ce2fd9020c4d).
  La entrada de originación (`base_sintetica_infonavit_cdmx_2017_2025.csv`) se recuperó del respaldo completo del 19-nov-2026.
- Modelos: B, Random Forest, XGBoost, Red 1 MLP, Red 2 profunda, Red 3 Wide & Deep y Stacking, con 3 semillas de modelo (42, 1, 2) cada uno (salvo B).
- Todos los candidatos se calibran con isotónica en 2021 (igual que A) para que el Brier sea comparable. Bootstrap pareado por crédito, B = 500.
- Verificación: la reconstrucción reproduce A (AUC 0.8845, 19,987 alertas, 11,157 eventos en s42) y el IC de B contra A (+0.0074 a +0.0105 de AUC, frente a +0.0075 a +0.0105 en E037).

## Resultado (corridas que cumplen las condiciones 1, 2, 3 y 5 de un total de 3 bases × 3 semillas del modelo)
| Modelo | Cond. 1 (AUC) | Cond. 2 (sensib.) | Cond. 3 (Brier) | Cond. 5 (equidad) | Cumple todo |
|---|---|---|---|---|---|
| Logística con curvas (3 bases) | 3 | 3 | 1 | 3 | 1 |
| Random Forest | 9 | 9 | 3 | 9 | 3 (solo s42) |
| XGBoost | 4 | 9 | 1 | 9 | 0 |
| Red 3 Wide & Deep | 2 | 9 | 0 | 8 | 0 |
| Stacking | 2 | 9 | 0 | 8 | 0 |
| Red 2 profunda | 0 | 2 | 0 | 7 | 0 |
| Red 1 MLP | 0 | 1 | 0 | 5 | 0 |

## Lectura
- **Random Forest es el competidor serio.** Mejora el AUC en +0.0084 a +0.0103 y la sensibilidad con el mismo número de alertas en 1.2 a 1.6 puntos. Cumple todo en s42 (3 de 3 semillas del modelo).
- **En s1 y s2 no se puede afirmar que su Brier sea mejor:** la diferencia puntual es de -0.0001, pero el límite alto del intervalo es +0.0001 a +0.0002. La condición 3 exige que el intervalo quede por debajo de cero, así que falla.
- **La condición 3 es la que decide, igual que en E037 con B.** La diferencia es de unos 0.0001 a 0.0005 sobre un Brier de 0.062 (menos de 1%).
- **Qué NO es esta decisión:** no demuestra que Random Forest sea peor; demuestra que no se puede probar con estos datos que su calibración sea mejor.
- **Interpretabilidad:** no fue condición de la regla. Se mantiene como argumento adicional (contribución exacta por variable de la logística), pero debe presentarse como tal y no como parte de la regla.
- **Siguiente:** reevaluar con el piloto de datos reales (fase F1) usando la misma regla.

Archivos: `e037c_regla_a_todos.py`, `E037c_s42_resultados.csv`, `E037c_s1_resultados.csv`, `E037c_s2_resultados.csv`, `E037c_todas_las_bases.csv`.
