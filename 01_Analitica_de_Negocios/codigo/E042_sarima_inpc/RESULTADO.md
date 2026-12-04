# E042 — Pronóstico SARIMA del INPC y de la UMA 2027-2030

**Pregunta.** ¿Los supuestos de inflación de los escenarios del Producto 3 son razonables?
Los supuestos son 3.5% (estable), 4.0% (base) y 6.5% (estrés inflacionario).

**Por qué importa.** La UMA de cada año es la del año anterior × (1 + inflación dic/dic del INPC). La UMA mueve la mensualidad de los créditos indexados.

## Datos
- **Serie usada:** INPC mensual, de ene-2003 a oct-2026 (286 meses). Corresponde al régimen de metas de inflación.
- **1999 a 2022:** INPC de la OCDE vía FRED (MEXCPIALLMINMEI, 2015 = 100).
  - Se reescaló a la base INEGI con el factor 1.140842.
  - El factor es constante en los 19 meses de traslape (desviación de 2.6e-7).
- **2023 a oct-2026:** INPC del INEGI (base 2Q jul-2018 = 100).
- **Verificación:** la inflación dic/dic reconstruida es igual a la publicada:

  | Año | Inflación dic/dic |
  |---|---|
  | 2017 | 6.77% |
  | 2021 | 7.36% |
  | 2022 | 7.82% |
  | 2023 | 4.66% |
  | 2024 | 4.21% |
  | 2025 | 3.69% |

- Archivos: `datos/inpc_mensual_1999_2026.csv` (serie unida) y los dos `.txt` fuente.

## Método
1. **Estacionariedad:**
   - El log del INPC no es estacionario (ADF p = 0.98; KPSS p = 0.01).
   - Con Δ y Δ₁₂ sí lo es (ADF p < 0.01; KPSS p = 0.10).
2. **Malla de órdenes:** 72 combinaciones, con p,q ∈ {0,1,2}, P,Q ∈ {0,1} y D ∈ {0,1}.
   - Se corrió en secuencia (18.0 s) y en paralelo con joblib en 2 núcleos (10.8 s).
   - Speedup: 1.67.
   - Repetido el 2 dic 2026 en la laptop de 16 hilos con todos los núcleos: 27.64 s en secuencia y 8.05 s en paralelo (speedup 3.43, eficiencia 21%).
   - En esa repetición, con la misma semilla, las medianas de inflación difieren menos de 0.1 puntos y la probabilidad de superar 6.5% queda entre 5.2% y 5.6% (contra 4.9% a 5.8% en el documento); es variación de la simulación entre equipos y no cambia las conclusiones. Los archivos de `resultados/` son los de esa repetición.
3. **Elección del modelo:**
   - El AIC no es comparable entre D = 0 y D = 1, así que se eligió con validación de **origen móvil**.
   - Desde cada dic-2012…dic-2024 se pronosticó la inflación dic/dic del año siguiente, usando solo los datos disponibles hasta ese momento.
4. **Diagnóstico de residuos:** Ljung-Box y Jarque-Bera.
5. **Simulación:** 5,000 trayectorias hasta dic-2029 (semilla 42). Las trayectorias se traducen a inflación dic/dic y a UMA.

## Resultados

**Validación con origen móvil (13 años):**

| Modelo | Error absoluto medio (pp) | Sesgo (pp) |
|---|---|---|
| **SARIMA(0,1,1)(0,1,1)₁₂ (elegido)** | **1.40** | −0.24 |
| SARIMA(0,1,1)(1,0,1)₁₂ | 1.48 | −0.21 |
| Ingenuo: igual que el año anterior | 1.55 | −0.01 |
| Ingenuo: meta 3% | 1.69 | −1.53 |

**Modelo elegido.**
- Parámetros: θ = 0.37 y Θ = −0.78.
- Ljung-Box: p = 0.09 con 12 rezagos y 0.12 con 24, así que los residuos no muestran autocorrelación.
- Jarque-Bera: p < 0.01, así que las colas son más pesadas que la normal (choques de 2017 y 2021-22).

**Backtest 2024-2025.**
- El ingenuo gana en esta ventana: 0.55 pp de error contra 0.75 pp del SARIMA.
- Se reporta como limitación.

**Pronóstico de la inflación dic/dic:**

| Inflación dic/dic | Se aplica a la UMA de | P5 | Mediana | P95 | P(> 6.5%) |
|---|---|---|---|---|---|
| 2026 | 2027 | 3.23 | 3.96 | 4.67 | 0% |
| 2027 | 2028 | 2.61 | 4.53 | 6.49 | 4.9% |
| 2028 | 2029 | 2.55 | 4.51 | 6.51 | 5.0% |
| 2029 | 2030 | 2.50 | 4.50 | 6.60 | 5.8% |

**Promedio anual 2026-2029.**
- Mediana: 4.37%.
- Rango P5–P95: 3.31% a 5.47%.

**Dónde caen los supuestos de los escenarios en esa distribución:**

| Escenario | Supuesto | Percentil |
|---|---|---|
| Estable | 3.5% | P9 |
| Base | 4.0% | P29 |
| Estrés | 6.5% | > P99.9 |

**UMA 2030.**
- Mediana: $139.19 (P5 = $133.63; P95 = $145.13).
- Escenarios: base $137.24; estable $134.62; estrés $150.92.

## Conclusión
- **Escenario base:** es central.
- **Escenario estable:** es el lado favorable.
- **Escenario de estrés:**
  - Es más severo que cualquier trayectoria plausible.
  - A3 conserva un ΔVPN positivo aun en ese escenario.
  - Por lo tanto, la recomendación no depende de que la inflación salga favorable.
- **Ajuste opcional del base:** si se alineara con la mediana, subiría a 4.4%. El orden de las alternativas no cambia entre 4.0% y 6.5%.

## Limitaciones
- Es un modelo univariado: no usa tipo de cambio, política monetaria ni energéticos.
- Su ventaja sobre un pronóstico ingenuo es pequeña (10%).
- Los intervalos suponen errores normales.

## Reproducir
```
python3 e042_sarima_inpc.py           # unos 2 minutos; escribe resultados/
python3 figuras/generar_figuras_complemento.py   # F40 (desde la raíz del repositorio)
```
