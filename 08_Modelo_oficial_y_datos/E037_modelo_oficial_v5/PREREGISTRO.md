# E037 — Modelo oficial sobre la base v5: logística con edad en curva contra la logística lineal (prerregistro)

Escrito ANTES de correr esta evaluación. Fecha: 22-nov-2026. Autorizado por el usuario el 22-nov-2026 («me parece bien»).

**Transparencia:** este prerregistro NO es ciego. E032 (v5) y E036 ya mostraron estimaciones puntuales
(AUC 0.885 lineal contra 0.893 con curvas; 27.1% contra 24.2% de alertas con la regla de 80% de sensibilidad).
Por eso se usa la MISMA regla de E028 (fijada antes de ver cualquier resultado de curvas) y se agregan dos
condiciones que E032/E036 no midieron: robustez en otras semillas de datos y equidad.

## Qué se compara
- **Base:** `datos_generados/v5/s42/fotos_anuales_infonavit_v5.csv` (SHA ac74f76db1ec), generador v5 (SHA 59ec0de60893, E034).
  Objetivo `vence_12m`. Entrenar 2017–2020, calibrar/umbral 2021, probar 2022–2024 (igual que el oficial v2).
- **Actual (A):** logística C=1 lineal, 9 variables, isotónica en 2021 — idéntica al oficial v2 pero reentrenada en v5.
- **Candidato (B):** la misma logística y las mismas 9 variables, con `edad` y `meses_rea_racha` en B-splines
  (5 nudos, grado 3). Las otras 7 variables siguen lineales. Isotónica en 2021.
- **Referencias (no compiten por la regla):** Random Forest de E032 (9 variables), XGBoost y las 3 redes + stacking
  del notebook original del equipo, sin cambios de arquitectura (igual que E028), semillas 42, 1 y 2.

## Umbral (misma regla que E002/E036)
Cada modelo fija su umbral de vigilancia con 2021: el puntaje que da **80% de sensibilidad** en el año de calibración.
Se reportan alertas, sensibilidad y precisión de cada modelo con SU umbral en la prueba.

## Métricas (prueba 2022–2024)
- AUC, PR-AUC, Brier, log loss, ECE (10 deciles).
- **Mismo presupuesto de alertas:** k = fotos de prueba que A marca con su umbral; cada modelo marca sus k de mayor riesgo.
- IC 95% por **bootstrap pareado por crédito** (B = 1000 en s42; 300 en s1 y s2).
- Equidad con presupuesto k: sensibilidad por sexo, situación laboral, tipo de crédito, edad (<30, 30–59, 60+) e ingreso (≤2.6 UMA).

## Regla de decisión (B reemplaza a A como modelo oficial v5 solo si cumple TODO)
1. Límite inferior del IC 95% de ΔAUC (B − A) > **+0.005**.
2. Límite inferior del IC 95% de Δsensibilidad con presupuesto k > **0**.
3. Límite superior del IC 95% de ΔBrier ≤ **0**.
4. Las condiciones 1–3 se mantienen en las semillas de datos **s1 y s2** (bases v5 SHA 3369dbe0b4e1 y ce2fd9020c4d).
5. Ningún grupo de equidad pierde más de **5 puntos** de sensibilidad con B respecto de A.

**Si no se cumple:** la logística lineal sigue como oficial también en v5. **Si se cumple:** B pasa a ser el modelo oficial v5.
En ambos casos el chatbot v2 (E007) y los umbrales v2 no se modifican; cualquier cambio al chatbot se presenta como propuesta.

## Interpretabilidad (se verifica, no compite)
Con B el logit sigue siendo una suma de términos por variable, así que la contribución de cada variable a un caso es exacta
(suma de coeficiente × base spline centrada). Se verifica numéricamente que las contribuciones por variable suman el logit
y se grafica la curva de efecto de la edad y de los meses sin empleo.
