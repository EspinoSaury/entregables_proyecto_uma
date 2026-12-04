# E040 — Resultado: la crisis de Analítica en v5

Corrida: `python experimentos/E040_crisis_analitica_v5/e040.py` (semilla 42, 3.5 s). Salidas en `resultados/E040_crisis_analitica_v5/`.
Prueba 2022-2024: 73,751 fotos y 11,157 eventos. Base sintética v5; no son datos reales.

**Validez:** el escenario A reproduce exactamente al modelo oficial E037 (AUC 0.8845, alertas 27.10%, sensibilidad 81.95%, umbral 0.0599). Cumple.

## Escenarios (umbral oficial 0.0599)
| Escenario | AUC | Sensibilidad | Alertas | Moras que se escapan |
|---|---|---|---|---|
| A. Datos limpios | 0.885 | 81.9% | 27.1% | 2,014 |
| B. Sistema actual (faltante = 0, datos de junio) | 0.820 | 69.0% | 22.2% | 3,460 |
| C1. Validación + MICE (empleo aún de junio) | 0.823 | 71.7% | 25.5% | 3,162 |
| C2. Validación + MICE + empleo actualizado | 0.885 | 82.1% | 27.5% | 1,999 |

Aislamiento de daños: solo faltantes/ceros → sensibilidad 80.4% (−1.5 pp); solo datos de hace 6 meses → 71.4% (−10.5 pp).
Calidad: 29.6% sin ingreso (62.9% en ≤2.6 UMA, 28.4% en el resto), 1,051 ingresos en $0, 18% sin historial; 6,331 fotos con empleo desactualizado
(4,052 perdieron el empleo y siguen figurando como empleados). MICE: error mediano 3.1% contra 30.0% de la mediana por producto.

## Reglas prerregistradas
| # | Pregunta | Resultado | ¿Se cumple? |
|---|---|---|---|
| P1 | ¿La crisis se reproduce? (caída ≥5 pp) | 81.9% → 69.0% (−13.0 pp) | Sí |
| P2 | ¿C2 la recupera? (AUC −0.01, sens −2 pp) | AUC 0.885; sens 82.1% | Sí |
| P3 | ¿El daño principal es el empleo desactualizado? | −10.5 pp contra −1.5 pp | Sí |
| P4 | ¿≤2.6 UMA pierde más protección? | Se escapan 12.4% → 33.4% (+21.0 pp) contra 18.3% → 30.9% (+12.6 pp) | Sí |

## Comparación con E030 (v2)
| | E030 (v2) | E040 (v5) |
|---|---|---|
| AUC limpio → con crisis | 0.901 → 0.827 | 0.885 → 0.820 |
| Sensibilidad limpio → con crisis | 82.2% → 66.0% | 81.9% → 69.0% |
| Recuperación con C2 | 0.901; 82.3% | 0.885; 82.1% |
| Se escapan en ≤2.6 UMA (A → B) | 12.5% → 33.6% | 12.4% → 33.4% |

Conclusión: la crisis y su solución son las mismas con el modelo oficial v5. El daño que más pesa es usar datos de empleo de hace 6 meses; la validación con MICE no basta sin actualizar el empleo con la fuente de cotización.
Nota: en v5 solo 2,443 fotos de prueba tienen ingreso ≤2.6 UMA (437 eventos), así que esa cifra por grupo es menos precisa.
