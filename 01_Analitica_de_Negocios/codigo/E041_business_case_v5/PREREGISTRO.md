# E041 — Business Case con insumos v5, solo Infonavit (prerregistro)

Fecha: 23-nov-2026, antes de correr. Decisiones del equipo (23-nov): hacer un Business Case v5 sin tocar el PDF entregado; FOVISSSTE queda como trabajo futuro.
Modelo financiero: `originales/entregados/modelo_business_case.py` **sin modificar**; E041 lo importa y solo reemplaza los insumos de abajo.

## Qué cambia (y nada más)
| Insumo | Business Case entregado | E041 (v5) | Fuente |
|---|---|---|---|
| Moras detectadas en prueba (3 años) | 7,285 (v2) | 9,143 | E037/E040, escenario A |
| Mensualidad media de quien cae | $4,923 | $5,214 | fotos v5, prueba 2022-2024, `vence_12m = 1` (mismo método; con v2 reproduce $4,923) |
| Saldo medio de quien cae | $490,678 | $488,844 | ídem ($490,678 con v2) |
| Ahorro por focalización (VPN) | 216.7 mdp: programa vigente FOVISSSTE − propuesta | **415.73 mdp: ΔVPN de A3 contra A0**, Infonavit, escenario base (E029 S4) | Producto 3 v5 |
| Evaluaciones anuales | 67,451 (43,000 Infonavit + 24,451 FOVISSSTE) | 43,218 (créditos activos Infonavit, base v5) | FOVISSSTE sale del perímetro |

Sin cambio: costos (talento, infraestructura, licencias, mantenimiento, contingencia), tipo de cambio, tasa de descuento, factor de universo (53,687/45,000),
reservas, anualidad (8.5%, 25 años) y los tres escenarios (pesimista, base, optimista) con sus supuestos de prevención (5/10/20%), atribución y automatización.

## Qué se reporta
1. ROI, VPN, TIR y punto de equilibrio de los tres escenarios.
2. Sensibilidad a la prevención: escenario base con 1% (el supuesto conservador de E035b) y el % mínimo de moras evitadas que hace VPN ≥ 0
   con la prueba de estrés del PDF (costos ×1.2, 50% de automatización, sin focalización).
3. Tabla de conciliación con E035b (perímetro, costos, beneficios incluidos, ROI).

No hay regla de aceptación: es una actualización de insumos. Las cifras se reportan como salgan; no se ajustan supuestos después de ver el resultado.
