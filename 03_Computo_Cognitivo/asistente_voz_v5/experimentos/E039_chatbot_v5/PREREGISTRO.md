# E039 — El chatbot usa el modelo oficial v5 (prerregistro)

Escrito ANTES de correr las pruebas. Fecha: 23-nov-2026. Autorizado por el usuario («Hay que trabajar en esto»: el chatbot debe usar el modelo oficial v5).

## Qué cambia
- Hoy el chatbot (E031, Streamlit con voz) calcula el riesgo con el motor v2 (E007): logística entrenada con la base v2 de 152,632 fotos (AUC 0.901 en la prueba 2022-2024 de la v2).
- El modelo oficial del proyecto ya es la logística lineal en la base v5 (E037): AUC 0.884, umbral 0.0599, 27.1% de alertas, 81.9% de sensibilidad.
- Los artefactos del chatbot en v5 ya existen: los generó E036 con la base v5 haciendo de «datos reales» (`resultados/E036_prueba_con_v5/`, mismo formato del v2).

## Cómo (sin modificar el v2)
- `motor_v5.py`: copia de `motor_v2.py` (E007) que solo cambia la carpeta de artefactos a `resultados/E039_chatbot_v5/`. El v2 queda intacto y seleccionable.
- `motor_e031.py` elige el motor con la variable `UMA_MODELO` (`v5` o `v2`). Si la regla se cumple, `v5` pasa a ser el valor por omisión; si no, sigue `v2`.

## Regla (se decide con esto y no se relaja)
1. **Equivalencia con el oficial:** el modelo de los artefactos reproduce E037 s42 en la prueba 2022-2024: AUC dentro de ±0.001 de 0.8845, y alertas y sensibilidad con el umbral de vigilancia dentro de ±0.2 pp de 27.1% y 81.9%.
2. **Funciona en el chatbot:** las 19 pruebas de E031 pasan con el motor v5.
3. **Coherencia del riesgo** en 6 perfiles fijos (escritos abajo, antes de correr): la probabilidad sube al perder el empleo formal y al tener más mensualidades atrasadas, con todo lo demás igual.
   - P1 vs P2: igual, salvo con empleo formal / sin empleo formal → P2 > P1.
   - P3 vs P4: sin atrasos / 2 mensualidades atrasadas → P4 > P3.
   - P5 vs P6: 3 meses sin empleo / 18 meses sin empleo (ambos sin empleo) → se reporta, no decide (la curva de meses sin empleo tiene poco soporte después de 24 meses, E037).
4. **Calibración:** en la prueba 2022-2024, la diferencia media absoluta entre probabilidad calibrada y tasa real por deciles ≤ 1 pp.

- **Si cumple 1, 2, 3 y 4:** el chatbot usa v5 por omisión; v2 queda como opción.
- **Si falla alguna:** se reporta cuál y el chatbot sigue con v2.
