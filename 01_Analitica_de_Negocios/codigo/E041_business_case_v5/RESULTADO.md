# E041 — Resultado: Business Case con insumos v5 (solo Infonavit)

Corrida: `python experimentos/E041_business_case_v5/e041.py`. Salidas en `resultados/E041_business_case_v5/`. Base sintética v5; los costos son del Business Case entregado.
**Control:** sin cambiar insumos, el script reproduce el PDF entregado (ROI base 601%, VPN $86.6 M).

## Insumos que cambiaron
| Insumo | Entregado | v5 |
|---|---|---|
| Moras detectadas al año (universo Infonavit CDMX) | 2,897 | 3,636 |
| Mensualidad / saldo medio de quien cae | $4,923 / $490,678 | $5,214 / $488,844 |
| Ahorro por focalización (VPN) | 216.7 mdp (FOVISSSTE: programa vigente − propuesta) | 415.7 mdp (Infonavit: A3 − A0) |
| Evaluaciones al año | 67,451 (Infonavit + FOVISSSTE) | 43,218 (solo Infonavit) |

## Resultados (5 años, tasa 10%)
| Escenario | ROI | VPN | Recupera la inversión | TIR |
|---|---|---|---|---|
| Pesimista | 328% (antes 204%) | $55.8 M | 1.9 años | 183% |
| **Base** | **910% (antes 601%)** | **$131.7 M** | **1.3 años** | 425% |
| Optimista | 1,977% (antes 1,298%) | $273.3 M | 1.1 años | 834% |

Valor anual a plena operación (base): cobranza preservada $22.8 M, focalización $20.3 M, operación $2.3 M; liberación de reservas $96.0 M (margen, no flujo).
Sensibilidad prerregistrada: con 1% de moras evitadas (en vez de 10%), el ROI base es 445%. Prueba de estrés del PDF (costos ×1.2, 50% de automatización, sin focalización): el VPN es positivo si se evita al menos **1.9%** de las moras detectadas (antes 2%).

## De dónde sale el ROI (descomposición adicional, no prerregistrada)
| Escenario base sin… | ROI | VPN |
|---|---|---|
| Completo (oficial) | 910% | $131.7 M |
| …atribuir A3 al sistema | 470% | $67.6 M |
| …A3 y con 1% de prevención | 5% | −$0.7 M (recupera en 5.3 años) |
| …A3 ni prevención (solo ahorro operativo) | −47% | −$8.3 M |

## Conciliación con E035b
| | Business Case v5 | E035b (fase F2) |
|---|---|---|
| Perímetro | Infonavit CDMX (43 mil créditos activos) | 917 mil casos del problema |
| Costo anual en operación | ~$2.8-3.2 M (equipo chico, sin revisores) | $17.4 M (equipo + 21.6 revisores) |
| Beneficios que cuenta | cobranza preservada (10% de moras evitadas) + 50% del valor de A3 + operación | solo ahorro operativo por focalizar el contacto (escenario oficial) |
| ROI | 910% | 25.3% (1,545% si se evita 1% de las moras) |

**Lectura:** no se contradicen. A escala CDMX, el ahorro operativo no alcanza a pagar el sistema (−47%); su valor viene de evitar moras y de hacer posible la reestructura A3. A escala de 917 mil casos, el ahorro operativo por sí solo ya lo paga (25%). El supuesto que más mueve el Business Case es el porcentaje de moras que la intervención temprana evita: basta 1.9% para que el VPN sea positivo en estrés.
