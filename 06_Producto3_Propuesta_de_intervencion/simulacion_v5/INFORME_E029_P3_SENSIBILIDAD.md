# E029 — Producto 3: criterios de elegibilidad y sensibilidad de la reestructura a los supuestos laborales

Fecha: 22-nov-2026. **Simulación con datos sintéticos.** El notebook original (`originales/trabajo/p3i/producto3_reestructura_infonavit.py`) no se modificó. `experimentos/E029_p3_sensibilidad/p3_param.py` es una copia con parámetros por argumento; con los valores por omisión **reproduce exactamente** los resultados publicados (A3: mora en 2030 de 32.84%, ΔVPN +403.78 mdp).

## 1. Criterios de elegibilidad de la propuesta A3
Universo de Solución Integral en la base (v1, la del Producto 3): 21,228 créditos activos otorgados antes del 21-may-2021, con saldo de 9,447 mdp.

| # | Criterio | Regla | Apoyo | Créditos | % | Monto |
|---|---|---|---|---|---|---|
| 1 | Liquidación (oficial) | Pagó ≥ 2.7 veces el monto | Saldo = 0 | 0 | 0% | — |
| 2a | Reestructura automática (oficial) | 0–1 mensualidades vencidas | Reestructura SI | 15,962 | 75.2% | — |
| 2b | Cobranza social (oficial) | 2 vencidas | En A3 también se reestructura | 739 | 3.5% | — |
| 2c | Cartera vencida (oficial: cobranza judicial social) | ≥ 3 vencidas | En A3 también se reestructura | 4,527 | 21.3% | — |
| 3 | Base A3 | Todo el universo | Tasa según ingreso (tabla 2026), plazo hasta 30 años, pago ≤ 25% del ingreso, recalculado cada año | 21,228 | 100% | — |
| 4 | Prórroga | Sin empleo formal (hoy, y cada vez que lo pierda) | Pago no exigible hasta 12 meses por evento y 24 en total, sin intereses (Art. 41) | 6,780 hoy | 31.9% | — |
| 5 | Vulnerable | Ingreso ≤ 2.6 UMA, o ≥ 60 años, o sin empleo formal | Tope de pago de 20% del ingreso | 10,007 | 47.1% | — |
| 6 | **Condonación parcial** | Vulnerable **y** saldo mayor que el valor presente de lo que puede pagar con el tope de 20% | Se condona solo la diferencia | 1,480 | 7.0% | 292.2 mdp |

- **Condonación parcial:** promedio de $197,451 por crédito, que equivale a 25.3% del saldo de quienes la reciben. Por grupo: sin empleo formal 1,400 créditos (287.1 mdp); 60 años o más, 157 (28.3 mdp); ingreso ≤ 2.6 UMA, 180 (15.2 mdp). Los grupos se traslapan.
- **Diferencia con el programa oficial:** la regla oficial (0–1 atrasos) deja fuera a 5,266 créditos (24.8%) que ya tienen 2 o más atrasos. A3 los reestructura en lugar de mandarlos a cobranza.
- **Papel del modelo de alerta:** marca, 12 meses antes, a quién contactar para ofrecer la reestructura antes de que acumule atrasos. La asignación de apoyos de A3 usa reglas explícitas (ingreso, edad, empleo), no la probabilidad del modelo, para que sea transparente y auditable.
- Con el estado inicial de la v4, la condonación alcanza a 707 créditos (3.4%) y 109.2 mdp, porque hay menos acreditados sin empleo formal en el corte.

## 2. ¿La recomendación se sostiene con los supuestos laborales de la ENOE?
Variantes (escenario económico Base; los escenarios Estable y Estrés en `resultados/E029_p3_sensibilidad/*/p3_infonavit_resultados.csv`):
- **S0:** original (base v1; pérdida 11% y recuperación 22% anual; pago sin empleo 62%).
- **S1:** transiciones de la ENOE (E026) por edad e ingreso; pago sin empleo 62%.
- **S2:** transiciones de la ENOE y pago sin empleo de 35.2%, calibrado en la v4 (E027).
- **S3:** igual que S2, pero el estado inicial de la cartera sale de la v4 (s42).

**Cartera vencida en 2030:**

| Alternativa | S0 | S1 | S2 | S3 |
|---|---|---|---|---|
| A0 Situación actual | 51.6% | 49.6% | 60.4% | 54.0% |
| A1 Pesos al 4% | 44.6% | 36.6% | 56.9% | 51.0% |
| A2 Tasa por ingreso + plazo + pago ≤ 25% | 46.9% | 40.1% | 59.4% | 53.4% |
| **A3 Focalizada** | **32.8%** | **10.9%** | **19.9%** | **17.4%** |
| A4 Recomendación individual | 39.7% | 18.6% | 26.5% | 24.7% |

**ΔVPN para Infonavit frente a la situación actual (mdp):**

| Alternativa | S0 | S1 | S2 | S3 |
|---|---|---|---|---|
| A1 Pesos al 4% | −2,775 | −2,840 | −2,766 | −2,739 |
| A2 | +1,310 | +1,193 | +1,452 | +1,316 |
| **A3 Focalizada** | **+404** | **+97** | **+373** | **+456** |
| A4 | +736 | +352 | +540 | +645 |

En el escenario de estrés inflacionario, A3 queda cerca del punto de equilibrio en todas las variantes: +6.6 (S0), −243 (S1), +8.6 (S2) y +38 (S3) mdp.

**Conclusiones:**
1. **El orden de las alternativas no cambia.** A3 es la que más baja la mora en las 4 variantes y en los 3 escenarios económicos. A1 (pasar a pesos al 4%) es la más cara en todas.
2. **Con datos laborales reales, A3 funciona mejor que en la simulación original:** la mora en 2030 baja de unos 54–60% a unos 17–20%, contra 52% → 33% en el original. La razón es el mecanismo: con la ENOE los periodos sin empleo formal son cortos, y una prórroga de hasta 12 meses alcanza para cubrir la mayoría. La prórroga es el componente más valioso de la propuesta.
3. **Los porcentajes que terminan de pagar sí cambian.** Con A3 terminan de pagar 66–68% en S2–S3, contra 82.6% en el original. Las cifras absolutas dependen de los supuestos; la recomendación no.
4. **El costo para el Infonavit se sostiene:** A3 recupera más que hoy en el escenario base (+97 a +456 mdp) y queda cerca del equilibrio con estrés inflacionario. A2 recupera más dinero, pero deja la mora casi igual que hoy: A3 cambia recuperación por mora más baja.

## Limitaciones
- Una sola semilla de simulación (7), como el original.
- El ingreso sin empleo formal (70% del último salario) sigue siendo un supuesto.
- El grupo de ingreso se fija al inicio.
- Las transiciones ENOE son de 2023–2024.
- S1 combina transiciones ENOE con el pago de 62%: es una prueba de un solo parámetro, no un escenario coherente; S2 y S3 son los coherentes.
