# E040 — Incidente crítico de Analítica recreado con el modelo oficial v5 (prerregistro)

Fecha: 23-nov-2026, antes de correr. Decisión del equipo (23-nov): repetir E030 en v5 completo. E030 no se modifica.

## Datos
- Fotos: `datos_generados/v5/s42/fotos_anuales_infonavit_v5.csv` (MD5 6f7910e9…, SHA-256 ac74f76db1ec…), la misma base de E037.
- Panel mensual: `datos_generados/v5_panel/s42/panel_mensual_infonavit_v5.parquet` (MD5 2e6dca45…). Se regeneró con el generador v5
  sin cambios (SHA 59ec0de60893), semilla 42, `--stayer_frac 0.386 --p_paga_rea_base 0.5703 --p_ponerse_roa 0.156 --transiciones enoe`.
  **Verificación de identidad:** con esos parámetros la base, las fotos y `validacion_v5.json` salen idénticos byte por byte a la v5 oficial,
  así que el panel es el de la misma simulación.
  **Hallazgo de reproducibilidad:** la v5 oficial se generó con `stayer_frac` y `p_ponerse_roa` redondeados (0.386 y 0.156);
  `parametros_calibrados.json` registra 0.3859 y 0.1562, que dan otra base. Se documenta aquí y en `regenerar_panel.sh`.

## Modelo (idéntico al oficial, E037)
Logística lineal (pipe A de E037): entrenamiento ≤2020, calibración isotónica y umbral con 2021 (cuantil 20% de los eventos = 80% de sensibilidad), prueba 2022-2024.
**Condición de validez:** el escenario A (datos limpios) debe reproducir E037: AUC 0.8845, alertas 27.10%, sensibilidad 81.95%, umbral 0.0599 (tolerancia ±0.001). Si no, se detiene y se reporta.

## Daños (mismo mecanismo y mismos parámetros de E030; no se recalibran)
1. Ingreso faltante no al azar: 62% en ingreso ≤2.6 UMA y 28.5% en el resto; 2% con ingreso $0; 18% sin historial laboral (`meses_rea_racha`).
2. Datos externos con 6 meses de atraso: salario, régimen y racha de **junio** del mismo año (panel v5), no de diciembre.
3. Sistema actual: faltantes e imposibles se convierten en 0.
Correcciones: C1 = validación ($0 = faltante) + MICE entrenado solo con 2017-2020; C2 = C1 + empleo y salario actualizados con la fuente de cotización.
Semilla 42. Como la distribución de ingreso de la v5 es distinta, el faltante global puede no ser 30%; se reporta tal cual.

## Preguntas y criterios (fijos antes de correr)
| # | Pregunta | Se cumple si |
|---|---|---|
| P1 | ¿La crisis se reproduce en v5? | Sensibilidad B ≤ sensibilidad A − 5 pp |
| P2 | ¿La corrección completa la recupera? | AUC C2 ≥ AUC A − 0.01 **y** sensibilidad C2 ≥ sensibilidad A − 2 pp |
| P3 | ¿El daño principal sigue siendo el empleo desactualizado? | La caída de sensibilidad con "solo datos de hace 6 meses" es mayor que con "solo faltantes/ceros" |
| P4 | ¿Las familias de ≤2.6 UMA pierden más protección? | El aumento de casos que se escapan (B − A) es mayor en ≤2.6 UMA que en >2.6 UMA |

Cada respuesta se reporta como Sí o No, sin cambiar los criterios. Si P1 no se cumple, el informe dice que en v5 la crisis es menor y por qué.
