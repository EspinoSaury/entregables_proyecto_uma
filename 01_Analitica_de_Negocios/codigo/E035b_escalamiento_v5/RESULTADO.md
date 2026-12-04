# E035b — Escalamiento y valor con el modelo oficial en v5

**Qué cambia:** E035 usaba las métricas de E028 (v2): 18.16% de alertas y 82.2% de sensibilidad. E035b usa las del modelo oficial en v5 (E037, s42, prueba 2022-2024): **27.10% de alertas, 81.95% de sensibilidad y 15.13% de mora a 12 meses**. El resto de los supuestos (salarios, LLM, GPU, contacto, pérdida) no cambia. E035 queda intacto.

No es un experimento con regla de decisión: es la misma cuenta con 3 insumos actualizados.

## Fase F2 (917 mil casos)
| | E035 (v2) | **E035b (v5)** |
|---|---|---|
| Alertas al año | 166,527 | **248,513** |
| Revisores de tiempo completo | 14.5 | **21.6** |
| Costo total al año | $14.79 M | **$17.35 M** |
| Costo por crédito al año | $16.12 | **$18.92** |
| Ahorro por focalizar el contacto | $26.81 M | **$22.97 M** |
| Moras detectadas al año | 108,543 | **113,682** |
| Moras a evitar al año para pagarse | 60.4 | **70.8** |
| ROI a 5 años, solo ahorro operativo | 70.1% | **25.3%** |
| Recupera la inversión (solo ahorro) | 0.41 años (5 meses) | **0.87 años (10 meses)** |
| VPN al 10%, solo ahorro | $40.7 M | **$16.4 M** |
| ROI a 5 años con 1% de moras evitadas | 1,756.5% | 1,544.6% |

Escala nacional (F3): 130.8 revisores (antes 87.6) y $12.30 por crédito al año (antes $9.51).

## Lectura
- **El sistema sigue pagándose solo**, incluso en el escenario pesimista, pero con menos margen: ROI de 25% y 10 meses para recuperar la inversión.
- **La causa es que la v5 alerta a más personas** (27% contra 18%) para detectar lo mismo (82%): la mora real en v5 es más alta y está más concentrada en grupos grandes (sin empleo formal, 60+). Más alertas significan más revisión humana y menos ahorro de contacto.
- **Refuerza la atención por niveles** de E035: la revisión humana es el costo que crece (21.6 revisores en F2).
- La logística con curvas (candidata, E037) alertaría a 24.2% con la misma sensibilidad; no se usa porque la regla prerregistrada la descartó.
