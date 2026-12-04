# E039 — Resultado: el chatbot pasa al modelo oficial v5

**Decisión (regla prerregistrada): se cumple todo. El chatbot de Streamlit (E031, con voz) usa el modelo oficial v5 por omisión; el v2 queda como opción (`UMA_MODELO=v2`).**

| Condición | Resultado | ¿Cumple? |
|---|---|---|
| 1. Equivalencia con E037 s42 (prueba 2022-2024, 73,751 fotos, 11,157 eventos) | AUC 0.8845 · 27.10% de alertas · 81.95% de sensibilidad · umbral 0.0599 (idénticos a E037) | ✔ |
| 2. Las 19 pruebas de E031 con el motor v5 | 19/19 (y las reglas puntuales) | ✔ |
| 3. Coherencia del riesgo | Con empleo 6.3% → sin empleo 69.9%; sin atrasos 6.3% → 2 atrasos 11.5% | ✔ |
| 4. Calibración por deciles (≤ 1 pp) | 0.67 pp | ✔ |

Descriptivo (no decide): sin empleo 3 meses 69.9% y 18 meses 79.4%.

## Qué cambió
- `experimentos/E039_chatbot_v5/motor_v5.py`: copia de `E007/motor_v2.py`; solo cambia la carpeta de artefactos.
- `resultados/E039_chatbot_v5/`: artefactos del modelo oficial v5 (los generó E036 con la base v5; SHA `d8aea072e249`). Guardados con scikit-learn 1.9.1.
- `motor_e031.py`: elige el motor con `UMA_MODELO` (`v5` por omisión).
- `app_voz.py`: usa v5 y lo muestra en la barra lateral; «v2: solo riesgo» queda como modelo anterior.

## Lo que significa para la persona
- El umbral de vigilancia sube de 4.0% (v2) a 6.3% (v5): la v5 tiene más mora de fondo, calibrada a la cartera real de dic-2025.
- La pérdida del empleo formal sigue siendo lo que más cambia el riesgo.

## Conteo de fotos de la v2 (aclaración)
- Las 7 copias de `fotos_anuales_infonavit_v2.csv` del repositorio (incluida la entregada y la que subió el usuario) son el mismo archivo: **152,632 fotos** (MD5 `4bc40298`). Con él se entrenó el modelo v2 del chatbot de Streamlit (49,846 + 20,965 + 81,821 = 152,632; AUC 0.901) y se hicieron E001 a E030.
- **157,234** (52,341 + 21,510 + 83,383; AUC 0.897) es otra corrida, de un prototipo anterior (notebook `09a`), que no respalda ningún resultado. Ese archivo no está en el repositorio.
