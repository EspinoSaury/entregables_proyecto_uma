"""E046 · Igual que E029 (p3_param.py) más la regularización de atrasos del generador v5 (E034):
quien paga sin empleo formal se pone al corriente con prob. 10% al mes y quien paga con empleo formal abona
una mensualidad extra de atraso con prob. 15.62% al mes. Sin esto, un atraso nunca se cura y la mora solo puede subir.
Además (--prorroga_actual 1), las alternativas A0-A2 conservan la prórroga que ya existe hoy, con la misma
frecuencia que el generador: 40% de quienes pierden el empleo la piden, por 5 meses sin intereses. A3 la hace automática.
Copia parametrizada de originales/trabajo/p3i/producto3_reestructura_infonavit.py (Producto 3) para análisis de sensibilidad.
Con --base v1 --transiciones v2 --p_paga_sin 0.62 reproduce el original. No modifica el original."""
import argparse, os, json
ap = argparse.ArgumentParser()
ap.add_argument('--base', choices=['v1', 'v4', 'v5'], default='v1'); ap.add_argument('--stayer_frac', type=float, default=0.0); ap.add_argument('--transiciones', choices=['v2', 'enoe'], default='v2')
ap.add_argument('--p_paga_sin', type=float, default=0.62); ap.add_argument('--escenarios', default='Estable,Base,Estrés inflacionario')
ap.add_argument('--a4', type=int, default=1); ap.add_argument('--cura', type=int, default=1); ap.add_argument('--prorroga_actual', type=int, default=1); ap.add_argument('--p_regulariza', type=float, default=0.10); ap.add_argument('--p_ponerse_roa', type=float, default=0.1562); ap.add_argument('--salida', default='salida'); ap.add_argument('--seed', type=int, default=7); ap.add_argument('--tasa_real', type=float, default=0.045)
args = ap.parse_args(); os.makedirs(args.salida, exist_ok=True)
import sys; sys.stdout.reconfigure(encoding='utf-8', errors='replace')   # Windows con salida redirigida usa cp1252 y no puede imprimir 'Δ'
import matplotlib; matplotlib.use('Agg')

# CELDA 1 · Librerías, archivo y parámetros reales de Infonavit
import numpy as np, pandas as pd, matplotlib.pyplot as plt, time
pd.set_option("display.width", 220)
_R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')
ARCHIVO = {'v1': f'{_R}/originales/trabajo/p3i/base_sintetica_infonavit_cdmx_2017_2025.csv',
           'v4': f'{_R}/datos_generados/v4/s42/base_sintetica_infonavit_cdmx_2017_2025_v4.csv',
           'v5': f'{_R}/datos_generados/v5/s42/base_sintetica_infonavit_cdmx_2017_2025_v5.csv'}[args.base]
if not os.path.exists(ARCHIVO):   # carpeta de entregables: la base v5 vive en 08_Modelo_oficial_y_datos/datos_v5_s42/
    ARCHIVO = os.path.join(_R, '..', '08_Modelo_oficial_y_datos', 'datos_v5_s42', 'base_sintetica_infonavit_cdmx_2017_2025_v5.csv')
ARCHIVO = os.path.normpath(ARCHIVO)           # resuelve los '..': en Windows la ruta sin resolver pasa del límite de 260 caracteres
UMA_M_2026 = 117.31 * 30.4                       # UMA mensual 2026 (INEGI)
# Tabla oficial de tasas diferenciadas 2026 (Infonavit): ingreso en UMA -> tasa anual
TABLA_UMA = [2.6, 2.7, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.6]
TABLA_TASA = [3.69, 3.88, 4.45, 5.40, 6.34, 7.29, 8.19, 8.90, 9.60, 10.45]
TASA_PAGA_LO_JUSTO = 0.04                        # Paga lo Justo: 4% fija
UMBRAL_LIQUIDACION = 2.7                         # Solución Integral: liquida con 2.7 veces pagado
PLAZO_MAX = 360                                  # Ley Infonavit: plazo máximo de 30 años (Art. 41: saldo liberado)
PRORROGA_EVENTO, PRORROGA_TOTAL = 12, 24        # Art. 41: prórroga de hasta 12 meses cada una y 24 en total, sin intereses ordinarios
TOPE_NOMINA = 0.30                               # descuento máximo por nómina usado en la simulación
# Dinámica laboral calibrada en la base (metodología): ROA→REA 11% anual, REA→ROA 22% anual
P_PIERDE = 1 - (1 - 0.11) ** (1 / 12); P_RECUPERA = 1 - (1 - 0.22) ** (1 / 12)
ING_SIN_EMPLEO = 0.70                            # supuesto: sin empleo formal el ingreso es 70% del último salario
ESCENARIOS = {"Estable": {"pi": 0.035, "g": 0.025}, "Base": {"pi": 0.040, "g": 0.030},
              "Estrés inflacionario": {"pi": 0.065, "g": 0.040}}
ESCENARIOS = {k: v for k, v in ESCENARIOS.items() if k in args.escenarios.split(',')}
# E029: transiciones ENOE (E026), iguales a las del generador v4: pérdida por edad actual × multiplicador por ingreso; regreso 68.17% anual
ENOE_PERDIDA_EDAD = ([30, 40, 50, 60], [0.2630, 0.1656, 0.1566, 0.1903, 0.5253])
ENOE_MULT_INGRESO = ([2.6, 5.0, 10.0], [0.2140 / 0.2058, 0.2033 / 0.2058, 0.1630 / 0.2058, 0.1565 / 0.2058])
mens = lambda a_: 1 - (1 - a_) ** (1 / 12)
TASA_REAL_DESCUENTO = args.tasa_real                      # VPN: inflación + 4.5% real

# CELDA 2 · Población objetivo: universo de Solución Integral en la base
b = pd.read_csv(ARCHIVO, encoding="utf-8-sig")
a = b[b.regimen_actual != "Liquidado"]
p = a[pd.to_datetime(a.fecha_originacion) < "2021-05-21"].reset_index(drop=True)
liquida_si = p.veces_pagado_vs_monto >= UMBRAL_LIQUIDACION
print(f"Créditos activos: {len(a):,} | universo SI (antes de may-2021): {len(p):,} | saldo ${p.saldo_actual.sum()/1e9:,.2f} mil millones")
print(f"Liquidados por la regla de 2.7 veces: {int(liquida_si.sum())} (máximo en la base: {p.veces_pagado_vs_monto.max():.2f} veces)")
p["sin_empleo"] = p.regimen_actual != "ROA"
p["ingreso_uma"] = p.salario_mensual_actual / UMA_M_2026
p["g_bajo_ingreso"] = p.ingreso_hasta_2_6_uma == 1
p["g_adulto_mayor"] = p.edad_actual >= 60
p["vulnerable"] = p.g_bajo_ingreso | p.g_adulto_mayor | p.sin_empleo
p["meses_rest"] = np.maximum(p.plazo_meses - p.pagos_esperados, 12).astype(int)
p["meses_max"] = np.maximum(PLAZO_MAX - p.pagos_esperados, p.meses_rest).astype(int)
p["tasa_tabla"] = np.interp(p.ingreso_uma, TABLA_UMA, TABLA_TASA) / 100
print(p.unidad_actual.value_counts().to_string())
print(f"Sin empleo formal: {p.sin_empleo.mean():.1%} | vulnerables: {p.vulnerable.mean():.1%} | cartera vencida hoy: {p.cartera_vencida.mean():.1%}")

# CELDA 3 · Motor de simulación mensual (vectorizado)
ALTS = ["A0 Situación actual", "A1 Pesos al 4%", "A2 Tasa por ingreso + plazo + pago ≤ 25%", "A3 Focalizada"]

def anualidad(saldo, rm, n):
    return np.where(rm > 0, saldo * rm / (1 - (1 + rm) ** -np.maximum(n, 1)), saldo / np.maximum(n, 1))

def simular(alt, esc, d=p, seed=7):
    rng = np.random.default_rng(seed); e = ESCENARIOS[esc]; N = len(d)
    salario0 = d.salario_mensual_actual.values * (1 + e["g"])
    sin_emp = d.sin_empleo.values.copy(); vul = d.vulnerable.values
    saldo = d.saldo_actual.values.astype(float).copy(); atraso = d.mensualidades_vencidas.values.astype(float).copy()
    quita = np.zeros(N); tope = np.full(N, 0.25); recalcula = False
    if alt == ALTS[0]:
        r = d.tasa_actual.values / 100; n = d.meses_max.values.copy(); pago = d.mensualidad_actual.values.astype(float)   # cobra hasta 30 años
    elif alt == ALTS[1]:
        r = np.full(N, TASA_PAGA_LO_JUSTO); atraso[:] = 0
        pago = anualidad(saldo, r / 12, d.meses_rest.values)          # pago fijo calculado en el plazo vigente
        n = d.meses_max.values.copy()                                  # se cobra hasta 30 años, como las demás
    else:
        r = d.tasa_tabla.values.copy(); n = d.meses_max.values.copy(); atraso[:] = 0; recalcula = True
        if alt == ALTS[3]:
            tope = np.where(vul, 0.20, 0.25)
            ing_ref = salario0 * np.where(sin_emp, ING_SIN_EMPLEO, 1)
            rm_, gm = r / 12, (1 + e["g"]) ** (1 / 12) - 1
            vp_capacidad = tope * ing_ref * (1 - ((1 + gm) / (1 + rm_)) ** n) / (rm_ - gm)
            quita = np.where(vul, np.maximum(0, saldo - vp_capacidad), 0); saldo = saldo - quita
        pago = np.zeros(N)
    prorroga = alt == ALTS[3]; pr_evento = np.zeros(N); pr_total = np.zeros(N); pr_rest = np.zeros(N)
    if args.transiciones == 'enoe':
        edad0 = d.edad_actual.values; mi = np.array(ENOE_MULT_INGRESO[1])[np.searchsorted(ENOE_MULT_INGRESO[0], d.ingreso_uma.values, side='right')]
        p_rec = mens(0.6817)
        stay = (rng.random(N) < args.stayer_frac) & sin_emp if args.stayer_frac > 0 else np.zeros(N, bool)   # E034: no regresan
    rm = r / 12; T = int(n.max()) + PRORROGA_TOTAL; dfac = (1 + e["pi"] + TASA_REAL_DESCUENTO) ** (-1 / 12)
    vp_cobro = np.zeros(N); pagado = np.zeros(N); exig_tot = np.zeros(N); vivo = np.ones(N, bool)
    vencida_2030 = np.zeros(N, bool); pago_ini = None; pti_ini = None; venc_anual = {}
    for t in range(T):
        if t > 0:                                                    # transiciones de empleo
            u = rng.random(N)
            if args.transiciones == 'enoe':
                pe = np.array(ENOE_PERDIDA_EDAD[1])[np.searchsorted(ENOE_PERDIDA_EDAD[0], edad0 + t // 12, side='right')]
                pierde = ~sin_emp & (u < mens(np.clip(pe * mi, 0, 0.9)))
                if args.stayer_frac > 0: stay = np.where(pierde, rng.random(N) < args.stayer_frac, stay)
                sin_emp = np.where(sin_emp, ~((u < p_rec) & ~stay), pierde)
                if args.prorroga_actual and not prorroga:                # prórroga vigente: la pide 40%, dura 5 meses (generador v5)
                    pr_rest = np.where(pierde & (rng.random(N) < 0.40), 5, pr_rest)
            else:
                sin_emp = np.where(sin_emp, ~(u < P_RECUPERA), u < P_PIERDE)
        ingreso = salario0 * (1 + e["g"]) ** (t // 12) * np.where(sin_emp, ING_SIN_EMPLEO, 1)
        act = vivo & (t < n)
        if recalcula and t % 12 == 0:
            pago = np.minimum(anualidad(saldo, rm, n - t), tope * ingreso)
        exig = np.where(act, np.minimum(pago, saldo * (1 + rm)), 0)
        pti = exig / ingreso
        if t == 0: pago_ini, pti_ini = exig.copy(), pti.copy()
        if prorroga:                                                 # sin empleo: pago no exigible, el plazo se recorre
            en_pr = act & sin_emp & (pr_evento < PRORROGA_EVENTO) & (pr_total < PRORROGA_TOTAL)
            pr_evento = np.where(sin_emp, pr_evento + en_pr, 0); pr_total += en_pr; n = n + en_pr
            exig = np.where(en_pr, 0, exig)
        elif args.prorroga_actual:
            en_pr = act & sin_emp & (pr_rest > 0); pr_rest = np.where(sin_emp, pr_rest - en_pr, 0); n = n + en_pr
            exig = np.where(en_pr, 0, exig)
        else:
            en_pr = np.zeros(N, bool)
        p_pago = np.where(sin_emp, np.clip(args.p_paga_sin - 1.0 * (pti - 0.30), 0.20, 0.90),
                          np.clip(0.996 - 0.5 * np.maximum(pti - TOPE_NOMINA, 0), 0.5, 0.996))
        paga = rng.random(N) < p_pago
        cobro = np.where(act & paga, exig, 0)
        if args.cura:                                                # E046: regularización (misma regla que el generador v5)
            uc = rng.random(N)
            cura = act & paga & sin_emp & (atraso > 0) & (exig > 0) & (uc < args.p_regulariza)
            extra = act & paga & ~sin_emp & (atraso > 0) & (exig > 0) & ~cura & (uc < args.p_ponerse_roa)
            cobro = cobro + np.where(cura, atraso * exig, 0) + np.where(extra, exig, 0)
            atraso = np.where(cura, 0, np.where(extra, atraso - 1, atraso))
        atraso = np.where(act & ~paga & (exig > 0), atraso + 1, atraso)
        act_fin = act
        if t == 59: vencida_2030 = act & (atraso >= 3)
        if t % 12 == 11 and t < 60: venc_anual[2026 + t // 12] = float((act & (atraso >= 3)).sum() / max(act.sum(), 1))
        saldo = np.where(act, saldo * (1 + np.where(en_pr, 0, rm)) - cobro, saldo)   # en prórroga no hay intereses (Art. 41)
        vivo &= saldo > 1.0
        vp_cobro += cobro * dfac ** t; pagado += cobro; exig_tot += exig
    resto = np.maximum(saldo, 0)
    return pd.DataFrame({"id_credito": d.id_credito.values, "alternativa": alt, "escenario": esc, "quita": quita,
                         "pago_inicial": pago_ini, "pti_inicial": pti_ini, "tope": tope, "vp_cobro": vp_cobro,
                         "total_pagado": pagado, "saldo_liberado": resto, "liquida_en_plazo": resto <= 3 * np.maximum(pago_ini, 1),
                         "vencida_2030": vencida_2030}).assign(**{f"venc_vivos_{k}": v for k, v in venc_anual.items()})
t0 = time.time(); prueba = simular(ALTS[0], "Base"); print(f"Una corrida: {time.time() - t0:.1f} s")

# CELDA 4 · Corridas de decisión y regla de recomendación
def recomendar(esc, semillas=(101, 202, 303)):
    vp = np.zeros((len(p), len(ALTS))); pv = np.zeros((len(p), len(ALTS))); pti = np.zeros((len(p), len(ALTS))); tope = np.zeros((len(p), len(ALTS)))
    for j, alt in enumerate(ALTS):
        corr = [simular(alt, esc, seed=s) for s in semillas]
        vp[:, j] = np.mean([c.vp_cobro.values for c in corr], axis=0)
        pv[:, j] = np.mean([c.vencida_2030.values for c in corr], axis=0)   # probabilidad de caer en mora
        pti[:, j] = corr[0].pti_inicial.values; tope[:, j] = corr[0].tope.values
    tope_i = np.where(p.vulnerable.values, 0.20, 0.25)[:, None]
    asequible = pti <= tope_i + 1e-9
    # Primero: menor probabilidad de caer en mora; entre las que empatan, mayor valor presente para Infonavit
    puntaje = np.where(asequible, -pv * 1e12 + vp, -np.inf)
    eleccion = np.where(asequible.any(1), puntaje.argmax(1), len(ALTS) - 1)
    return eleccion

# CELDA 5 · Corrida de las 5 alternativas × 3 escenarios
res = []
for esc in ESCENARIOS:
    corridas = {alt: simular(alt, esc, seed=args.seed) for alt in ALTS}
    for alt in ALTS: res.append(corridas[alt])
    if not args.a4: continue
    eleccion = recomendar(esc)
    filas = np.stack([corridas[alt].to_numpy() for alt in ALTS])          # (alternativa, crédito, columna)
    a4 = pd.DataFrame(filas[eleccion, np.arange(len(p))], columns=corridas[ALTS[0]].columns)
    a4["opcion_elegida"] = np.array(ALTS)[eleccion]; a4["alternativa"] = "A4 Recomendación individual"
    res.append(a4)
R = pd.concat(res, ignore_index=True)
for c in ["quita", "pago_inicial", "pti_inicial", "tope", "vp_cobro", "total_pagado", "saldo_liberado"]: R[c] = R[c].astype(float)
for c in ["liquida_en_plazo", "vencida_2030"]: R[c] = R[c].astype(bool)
R = R.merge(p[["id_credito", "sin_empleo", "g_bajo_ingreso", "g_adulto_mayor", "vulnerable", "sexo", "saldo_actual"]], on="id_credito")
print("Filas simuladas:", len(R))
R[["id_credito", "escenario", "alternativa", "vp_cobro", "vencida_2030", "quita", "liquida_en_plazo", "saldo_liberado", "pti_inicial", "pago_inicial"]].to_csv(os.path.join(args.salida, "por_credito.csv.gz"), index=False)

# CELDA 6 · Resultados: acreditado e institución (escenario por escenario)
def resumen(g):
    return pd.Series({"PTI inicial mediano %": 100 * g.pti_inicial.median(),
                      "Pago > 25% del ingreso %": 100 * (g.pti_inicial > 0.25).mean(),
                      "Liquidan en plazo %": 100 * g.liquida_en_plazo.mean(),
                      "Cartera vencida 2030 %": 100 * g.vencida_2030.mean(),
                      "VP cobranza (mdp)": g.vp_cobro.sum() / 1e6, "Quita (mdp)": g.quita.sum() / 1e6,
                      "Saldo liberado al final (mdp)": g.saldo_liberado.sum() / 1e6})
orden = ALTS + (["A4 Recomendación individual"] if args.a4 else [])
tab = R.groupby(["escenario", "alternativa"]).apply(resumen, include_groups=False)
base_vp = tab.xs(ALTS[0], level="alternativa")["VP cobranza (mdp)"]
tab["ΔVPN vs actual (mdp)"] = tab["VP cobranza (mdp)"] - tab.index.get_level_values(0).map(base_vp).values
tab["Costo por crédito ($)"] = -tab["ΔVPN vs actual (mdp)"] * 1e6 / len(p)
for esc in ESCENARIOS:
    print(f"\n=== Escenario {esc} ===")
    print(tab.xs(esc, level="escenario").loc[orden].round(1).to_string())

# CELDA 7 · ¿Qué opción recomienda A4 y a quién? (escenario base)
B = R[R.escenario == "Base"]
a4 = B[B.alternativa == "A4 Recomendación individual"]
if not args.a4: a4 = B[B.alternativa == ALTS[3]].assign(opcion_elegida=ALTS[3])
print("Opción elegida por la recomendación individual:")
print(a4.opcion_elegida.value_counts().rename("créditos").to_frame().assign(pct=lambda x: (100 * x.créditos / len(a4)).round(1)).to_string())
print("\nOpción elegida según situación laboral (%):")
print((pd.crosstab(a4.sin_empleo.map({False: "Con empleo formal (ROA)", True: "Sin empleo formal"}), a4.opcion_elegida, normalize="index") * 100).round(1).to_string())

# CELDA 8 · Impacto por grupo (escenario base)
B = B.assign(grupo=np.select([B.sin_empleo, B.g_bajo_ingreso, B.g_adulto_mayor], ["Sin empleo formal", "Ingreso ≤ 2.6 UMA", "60 años o más"], "Resto"))
imp = B.groupby(["grupo", "alternativa"]).agg(creditos=("id_credito", "size"), pti=("pti_inicial", "median"),
                                              liquida=("liquida_en_plazo", "mean"), vencida=("vencida_2030", "mean")).reset_index()
imp[["pti", "liquida", "vencida"]] *= 100
print(imp.pivot(index="grupo", columns="alternativa", values="vencida")[orden].round(1).to_string())
print("\n(valores: % en cartera vencida en 2030)")
print("\nPTI inicial mediano por sexo (%):")
print((B.groupby(["sexo", "alternativa"]).pti_inicial.median().unstack()[orden] * 100).round(1).to_string())

# CELDA 9 · Gráficas (escenario base)
t = tab.xs("Base", level="escenario").loc[orden]
fig, ax = plt.subplots(1, 3, figsize=(17, 4.5))
etiquetas = ["A0", "A1", "A2", "A3", "A4"][:len(orden)]
ax[0].bar(etiquetas, t["Liquidan en plazo %"], color=(["#9AA1AB"] * 3 + ["#2E6FB7", "#9AA1AB"])[:len(orden)]); ax[0].set(title="Liquidan en plazo (%)")
ax[1].bar(etiquetas, t["Cartera vencida 2030 %"], color=(["#9AA1AB"] * 3 + ["#2E6FB7", "#9AA1AB"])[:len(orden)]); ax[1].set(title="Cartera vencida en 2030 (%)")
ax[2].bar(etiquetas, t["ΔVPN vs actual (mdp)"], color=(["#9AA1AB"] * 3 + ["#2E6FB7", "#9AA1AB"])[:len(orden)]); ax[2].axhline(0, color="k", lw=.8)
ax[2].set(title="Costo para Infonavit: ΔVPN vs situación actual (mdp)")
for a_, col in zip(ax, ["Liquidan en plazo %", "Cartera vencida 2030 %", "ΔVPN vs actual (mdp)"]):
    for i, v in enumerate(t[col]): a_.text(i, v, f"{v:,.1f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=9)
plt.tight_layout(); plt.savefig(os.path.join(args.salida, "fig.png"), dpi=130)

# CELDA 10 · Guardar resultados
tab.round(2).to_csv(os.path.join(args.salida, "p3_infonavit_resultados.csv"))
_vc = [c for c in R.columns if c.startswith("venc_vivos_")]
(R.groupby(["escenario", "alternativa"], sort=False)[_vc].first() * 100).round(1).to_csv(os.path.join(args.salida, "trayectoria_cartera_vencida_vivos.csv"))
print((R.groupby(["escenario", "alternativa"], sort=False)[_vc].first() * 100).round(1).to_string())
imp.round(2).to_csv(os.path.join(args.salida, "p3_infonavit_impacto_grupo.csv"), index=False)
json.dump(vars(args), open(os.path.join(args.salida, "argumentos.json"), "w"))
print("Guardado: p3_infonavit_resultados.csv, p3_infonavit_impacto_grupo.csv, p3_infonavit_simulacion_base.csv")
