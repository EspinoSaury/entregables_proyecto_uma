# Simulación corregida del Producto 3 (E046, 27-nov-2026)

Sustituye a `../simulacion_v5` (E029), que se conserva como antecedente.

**Qué se corrigió.** En E029 nadie se ponía al corriente después de atrasarse, y la prórroga vigente no estaba en A0–A2. Por eso la cartera vencida de 2030 sin cambios salía en 67.1%, contra 21.7% de mora real hoy. Ahora, igual que en el generador v5:
- quien paga con REA se pone al corriente con probabilidad 0.10 al mes, y quien paga con ROA paga una mensualidad extra con probabilidad 0.1562;
- la prórroga vigente (A0–A2) la toma 40% de quien pierde el empleo, por 5 meses sin intereses; en A3 es automática (12 meses por evento, 24 en total).

**Resultado (escenario base).** A0 27.0% · A1 20.6% (−$3,106 mdp) · A2 21.8% (+$767) · A3 17.6% (−$205) · A4 19.7% (+$75) · **A5 19.3% (+$21)**, con A5 = la regla decide (A3 a vulnerables, A2 al resto) y el modelo solo prioriza el contacto. La variante anterior, «regla o modelo» (A3 también a quien alerta el modelo), daba 18.8% (−$29) y queda en `*_regla_o_modelo.csv`.

**A5** = A3 para vulnerables (sin empleo formal, ≤ 2.6 UMA o 60 años o más) o para quien alerta el modelo (ya vencido o puntaje ≥ 0.0599, 6.3% calibrado); A2 para el resto. 62.7% de los créditos reciben A3.

| Archivo | Qué es |
|---|---|
| `p3_cura.py` | Simulador (copia de `p3_param.py` con `--cura`, `--p_regulariza`, `--p_ponerse_roa`, `--prorroga_actual`) |
| `e046b_focalizar_con_modelo.py` | Entrena el modelo oficial (E037), puntúa el universo a dic-2025 y compara las políticas de focalización |
| `generar_figuras_p3_corregido.py` | Arma A5 crédito por crédito y regenera F07 y F38 |
| `final/` | Corrida oficial (resultados, impacto por grupo, trayectoria de la cartera vencida entre vivos) |
| `escenarios_S0_S3/` | Robustez: A3 siempre da la menor mora, A1 siempre es la más cara, A2 siempre la que más valor da |
| `resultados_con_A5.csv`, `grupos_con_A5.csv` | Tablas finales con A5 |
| `casos_por_persona.csv` | Cinco casos tipo, 300 simulaciones cada uno |

Comando de la corrida oficial:
`python3 p3_cura.py --base v5 --stayer_frac 0.386 --transiciones enoe --p_paga_sin 0.5703 --a4 1 --cura 1 --prorroga_actual 1 --salida resultados/E046_p3_con_regularizacion/final`
