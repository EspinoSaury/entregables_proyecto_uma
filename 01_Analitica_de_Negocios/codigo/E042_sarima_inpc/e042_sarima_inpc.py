"""E042 - SARIMA del INPC mensual para proyectar la UMA 2027-2030.

Objetivo: dar respaldo empírico a los supuestos de inflación de los escenarios
del Producto 3 (Estable 3.5%, Base 4.0%, Estrés inflacionario 6.5% anual).

Regla de la UMA (DOF 2016, Ley para Determinar el Valor de la UMA, art. 4):
UMA(t) = UMA(t-1) * (1 + inflación anual de diciembre de t-1 (dic/dic, INPC)).

Datos:
- 1999-01 a 2022-12: INPC de la OCDE vía FRED (MEXCPIALLMINMEI, 2015=100),
  reescalado a la base INEGI (2Q jul-2018=100) con el factor común 1.140842
  (constante en los 19 meses de traslape ene-2023 a jul-2024, desv. 2.6e-7).
- 2023-01 a 2026-10: INPC de INEGI (base 2Q jul-2018=100).
Verificación: la inflación dic/dic reconstruida coincide con la publicada
(2017 6.77, 2021 7.36, 2022 7.82, 2023 4.66, 2024 4.21, 2025 3.69).

Uso: python3 e042_sarima_inpc.py   (escribe en ./resultados)
"""
import json, time, warnings, itertools
from pathlib import Path
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.stattools import adfuller, kpss
from statsmodels.stats.diagnostic import acorr_ljungbox
from scipy import stats

warnings.filterwarnings("ignore")
import os; os.environ["PYTHONWARNINGS"] = "ignore"
AQUI = Path(__file__).parent
OUT = AQUI / "resultados"; OUT.mkdir(exist_ok=True)
SEED = 42
INICIO = "2003-01"          # régimen de metas de inflación (3% ±1) desde 2003
CORTE_BACKTEST = "2023-12"  # entrenar hasta aquí, evaluar 2024-01..2025-12
UMA_2026 = 117.31
ESCENARIOS = {"Estable": 3.5, "Base": 4.0, "Estrés inflacionario": 6.5}

s = pd.read_csv(AQUI / "datos" / "inpc_mensual_1999_2026.csv", index_col=0)["inpc"]
s.index = pd.PeriodIndex(s.index, freq="M")
y = np.log(s[INICIO:])


def dicdic(serie):
    d = serie[serie.index.month == 12]
    return (d / d.shift(1) - 1).dropna() * 100


# ---------- 1. Estacionariedad ----------
pruebas = {}
for nombre, z in {"log INPC": y,
                  "Δ log INPC": y.diff().dropna(),
                  "Δ Δ12 log INPC": y.diff().diff(12).dropna()}.items():
    adf_p = adfuller(z, autolag="AIC")[1]
    kpss_p = kpss(z, regression="c", nlags="auto")[1]
    pruebas[nombre] = {"ADF_p": round(adf_p, 4), "KPSS_p": round(kpss_p, 4)}

# ---------- 2. Búsqueda de órdenes (AIC) — secuencial vs paralela ----------
ORDENES = [((p, 1, q), (P, D, Q, 12))
           for p, q, P, Q, D in itertools.product(range(3), range(3), range(2), range(2), (0, 1))]
y_tr = y[:CORTE_BACKTEST]


def ajustar(orden, estac):
    try:
        r = SARIMAX(y_tr, order=orden, seasonal_order=estac,
                    trend="c" if estac[1] == 0 else "n",
                    enforce_stationarity=True, enforce_invertibility=True).fit(disp=False)
        return {"orden": str(orden), "estacional": str(estac), "aic": r.aic, "bic": r.bic}
    except Exception:
        return {"orden": str(orden), "estacional": str(estac), "aic": np.inf, "bic": np.inf}


t0 = time.perf_counter(); grid_seq = [ajustar(o, e) for o, e in ORDENES]; t_seq = time.perf_counter() - t0
t0 = time.perf_counter(); grid_par = Parallel(n_jobs=-1)(delayed(ajustar)(o, e) for o, e in ORDENES); t_par = time.perf_counter() - t0
grid = pd.DataFrame(grid_seq).sort_values("aic").reset_index(drop=True)
grid["D"] = grid["estacional"].map(lambda t: eval(t)[1])
grid.to_csv(OUT / "grid_ordenes_aic.csv", index=False)

# ---------- 2b. Validación cruzada con origen móvil ----------
# El AIC no es comparable entre D=0 y D=1 (distinta diferenciación), así que la
# elección final se hace fuera de muestra: desde cada diciembre 2012..2024 se
# pronostica la inflación dic/dic del año siguiente (12 pasos) y se mide el error.
CANDIDATOS = pd.concat([grid[grid.D == 0].head(3), grid[grid.D == 1].head(3)])
ORIGENES = [f"{a}-12" for a in range(2012, 2025)]


def cv_modelo(o_str, e_str):
    o, e = eval(o_str), eval(e_str)
    errs = []
    for org in ORIGENES:
        r = SARIMAX(y[:org], order=o, seasonal_order=e, trend="c" if e[1] == 0 else "n",
                    enforce_stationarity=True, enforce_invertibility=True).fit(disp=False)
        p = float(np.exp(r.get_forecast(12).predicted_mean.iloc[-1]))
        base = s[org]; anio = pd.Period(org, "M") + 12
        errs.append(float((p / base - 1) * 100 - (s[anio] / base - 1) * 100))
    return {"orden": o_str, "estacional": e_str, "MAE_pp": float(np.mean(np.abs(errs))),
            "sesgo_pp": float(np.mean(errs)), "errores": [round(x, 2) for x in errs]}


cv = Parallel(n_jobs=-1)(delayed(cv_modelo)(r.orden, r.estacional) for r in CANDIDATOS.itertuples())
# Referencias: inflación del año siguiente = la de este año (paseo aleatorio, Atkeson y Ohanian, 2001)
e_rw = [float(((s[org] / s[pd.Period(org, "M") - 12]) - (s[pd.Period(org, "M") + 12] / s[org])) * 100) for org in ORIGENES]
cv.append({"orden": "Ingenuo: igual que el año anterior", "estacional": "-", "MAE_pp": float(np.mean(np.abs(e_rw))),
           "sesgo_pp": float(np.mean(e_rw)), "errores": [round(x, 2) for x in e_rw]})
e_meta = [float(3.0 - (s[pd.Period(org, "M") + 12] / s[org] - 1) * 100) for org in ORIGENES]
cv.append({"orden": "Ingenuo: meta de Banxico 3%", "estacional": "-", "MAE_pp": float(np.mean(np.abs(e_meta))),
           "sesgo_pp": float(np.mean(e_meta)), "errores": [round(x, 2) for x in e_meta]})
cv = pd.DataFrame(cv).sort_values("MAE_pp").reset_index(drop=True)
cv.to_csv(OUT / "validacion_cruzada_origen_movil.csv", index=False)
mejor = cv[cv.estacional != "-"].iloc[0]
orden, estac = eval(mejor["orden"]), eval(mejor["estacional"])
tendencia = "c" if estac[1] == 0 else "n"


def modelo(datos):
    return SARIMAX(datos, order=orden, seasonal_order=estac, trend=tendencia,
                   enforce_stationarity=True, enforce_invertibility=True).fit(disp=False)


# ---------- 3. Backtest 2024-2025 contra referencias ingenuas ----------
res_tr = modelo(y_tr)
h = 24
pred = np.exp(res_tr.get_forecast(h).predicted_mean)
real = s["2024-01":"2025-12"]
pred.index = real.index
# Ingenuo 1: el nivel crece con la inflación mensual promedio de los últimos 12 meses
g = (s[CORTE_BACKTEST] / s[pd.Period(CORTE_BACKTEST, "M") - 12]) ** (1 / 12)
ing1 = pd.Series(s[CORTE_BACKTEST] * g ** np.arange(1, h + 1), index=real.index)
# Ingenuo 2: estacional — repite el cambio mensual del mismo mes del año anterior
ing2 = []
ult = s[:CORTE_BACKTEST].copy()
for per in real.index:
    v = ult.iloc[-1] * (ult[per - 12] / ult[per - 13])
    ult.loc[per] = v; ing2.append(v)
ing2 = pd.Series(ing2, index=real.index)


def inf_anual(nivel):  # inflación anual (12 meses) en %
    base = pd.concat([s[:CORTE_BACKTEST], nivel])
    return (base / base.shift(12) - 1).loc[real.index] * 100


inf_real = inf_anual(real)
backtest = {}
for nombre, p in {"SARIMA": pred, "Ingenuo tendencia 12m": ing1, "Ingenuo estacional": ing2}.items():
    err = inf_anual(p) - inf_real
    backtest[nombre] = {
        "MAPE_nivel_%": round(float((abs(p - real) / real).mean() * 100), 3),
        "MAE_inflacion_anual_pp": round(float(err.abs().mean()), 3),
        "error_dic2024_pp": round(float(err.loc["2024-12"]), 3),
        "error_dic2025_pp": round(float(err.loc["2025-12"]), 3),
    }
bt = pd.DataFrame({"real": real, "SARIMA": pred, "ingenuo_tendencia": ing1, "ingenuo_estacional": ing2,
                   "inf_real": inf_real, "inf_SARIMA": inf_anual(pred)})
bt.index = bt.index.astype(str); bt.round(3).to_csv(OUT / "backtest_2024_2025.csv")

# ---------- 4. Modelo final con todos los datos y diagnóstico ----------
res = modelo(y)
resid = res.resid[13:]
lb = acorr_ljungbox(resid, lags=[12, 24], return_df=True)
jb_p = stats.jarque_bera(resid)[1]

# ---------- 5. Pronóstico y simulación hasta dic-2029 ----------
ultimo = y.index[-1]                       # 2026-10
pasos = (pd.Period("2029-12", "M") - ultimo).n
fc = res.get_forecast(pasos)
media = np.exp(fc.predicted_mean); ic = np.exp(fc.conf_int(alpha=0.10))
idx_fc = pd.period_range(ultimo + 1, periods=pasos, freq="M")
media.index = idx_fc; ic.index = idx_fc

N = 5000

sim = res.simulate(pasos, repetitions=N, anchor="end", rng=np.random.default_rng(SEED))
sim = np.exp(np.asarray(sim).reshape(pasos, N)); sim = pd.DataFrame(sim, index=idx_fc)
dic_obs = {2025: s["2025-12"]}
filas = []
for anio in (2026, 2027, 2028, 2029):
    num = sim.loc[pd.Period(f"{anio}-12", "M")]
    den = dic_obs[2025] if anio == 2026 else sim.loc[pd.Period(f"{anio-1}-12", "M")]
    infl = (num / den - 1) * 100
    filas.append({"inflacion_dic_dic": anio, "aplica_a_UMA": anio + 1,
                  "p05": infl.quantile(.05), "p50": infl.median(), "p95": infl.quantile(.95),
                  "prob_mayor_6.5": (infl > 6.5).mean() * 100})
tab = pd.DataFrame(filas)

# Inflación anual (12 meses) mes a mes: observada + abanico simulado (para la figura)
niv = pd.concat([pd.DataFrame(np.repeat(s.values[:, None], N, axis=1), index=s.index), sim])
inf12 = (niv / niv.shift(12) - 1).loc[idx_fc] * 100
pd.DataFrame({"mes": idx_fc.astype(str), "p05": inf12.quantile(.05, axis=1).values,
              "p25": inf12.quantile(.25, axis=1).values, "p50": inf12.median(axis=1).values,
              "p75": inf12.quantile(.75, axis=1).values, "p95": inf12.quantile(.95, axis=1).values})\
    .round(3).to_csv(OUT / "abanico_inflacion_12m.csv", index=False)

# UMA proyectada (mediana e intervalo, acumulando trayectorias simuladas)
uma = {2026: np.full(N, UMA_2026)}
for anio in (2026, 2027, 2028, 2029):
    num = sim.loc[pd.Period(f"{anio}-12", "M")].values
    den = np.full(N, dic_obs[2025]) if anio == 2026 else sim.loc[pd.Period(f"{anio-1}-12", "M")].values
    uma[anio + 1] = uma[anio] * num / den
uma_tab = pd.DataFrame({"anio": list(uma), "uma_p05": [np.quantile(v, .05) for v in uma.values()],
                        "uma_p50": [np.median(v) for v in uma.values()],
                        "uma_p95": [np.quantile(v, .95) for v in uma.values()]})
for esc, tasa in ESCENARIOS.items():
    uma_tab[f"uma_{esc}"] = [UMA_2026 * (1 + tasa / 100) ** (a - 2026) for a in uma_tab["anio"]]
uma_tab.round(2).to_csv(OUT / "uma_proyectada_2026_2030.csv", index=False)

# Promedio anual 2026-2029 (comparable con los supuestos constantes de los escenarios)
prom = []
for k in range(N):
    v = [(sim.iloc[:, k][pd.Period(f"{a}-12", "M")] /
          (dic_obs[2025] if a == 2026 else sim.iloc[:, k][pd.Period(f"{a-1}-12", "M")]) - 1) for a in (2026, 2027, 2028, 2029)]
    prom.append((np.prod([1 + x for x in v]) ** 0.25 - 1) * 100)
prom = pd.Series(prom)
comparacion = {esc: {"supuesto_%": t, "percentil_en_distribucion_SARIMA": round(float((prom <= t).mean() * 100), 1)}
               for esc, t in ESCENARIOS.items()}

tab.round(2).to_csv(OUT / "inflacion_dic_dic_2026_2029.csv", index=False)
pd.DataFrame({"mes": idx_fc.astype(str), "inpc_media": media.values,
              "ic90_inf": ic.iloc[:, 0].values, "ic90_sup": ic.iloc[:, 1].values}).round(3)\
    .to_csv(OUT / "pronostico_inpc_mensual.csv", index=False)

resumen = {
    "datos": {"inicio_modelo": INICIO, "fin": str(ultimo), "n_meses": int(len(y))},
    "estacionariedad": pruebas,
    "modelo": {"orden": str(orden), "estacional": str(estac), "tendencia": tendencia,
               "aic": round(float(res.aic), 2), "parametros": {k: round(float(v), 4) for k, v in res.params.items()}},
    "busqueda": {"modelos": len(ORDENES), "segundos_secuencial": round(t_seq, 2),
                 "segundos_paralelo": round(t_par, 2), "nucleos": __import__("os").cpu_count(),
                 "speedup": round(t_seq / t_par, 2), "top5": grid.head(5).round(2).to_dict("records")},
    "diagnostico": {"LjungBox_p_lag12": round(float(lb["lb_pvalue"].iloc[0]), 4),
                    "LjungBox_p_lag24": round(float(lb["lb_pvalue"].iloc[1]), 4),
                    "JarqueBera_p": round(float(jb_p), 4)},
    "validacion_cruzada": cv.drop(columns="errores").round(3).to_dict("records"),
    "backtest_2024_2025": backtest,
    "inflacion_dic_dic": tab.round(2).to_dict("records"),
    "promedio_anual_2026_2029": {"p05": round(float(prom.quantile(.05)), 2), "p50": round(float(prom.median()), 2),
                                 "p95": round(float(prom.quantile(.95)), 2)},
    "escenarios_vs_SARIMA": comparacion,
    "uma": uma_tab.round(2).to_dict("records"),
}
(OUT / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(resumen, ensure_ascii=False, indent=1))
