# %% [markdown]
# # Base sintética Infonavit CDMX 2017-2025 — versión 4 EXPERIMENTAL (E027), derivada de la v2
# Con las banderas por omisión reproduce la v2 byte a byte (SHA de fotos 9931922d5630).
# Novedad v4 (--transiciones enoe): pérdida y recuperación del empleo formal estimadas con microdatos ENOE
# 2023T4-2024T4 (E026), por edad actual e ingreso actual; y parámetros de pago expuestos para calibración por momentos.
#
# Texto original de la v2:
# # Base sintética Infonavit CDMX 2017-2025 — versión 2 (con historial mensual)
# Parte de la originación de la versión 1 (datos reales del SNIIV + reglas oficiales) y vuelve a simular
# el comportamiento mes a mes con los parámetros finales de la metodología. Mejoras de la v2:
#   1. Guarda el historial mensual de cada crédito y fotos anuales con la variable "vence en 12 meses".
#   2. (opcional) La pérdida de empleo depende también de la originación (edad, ingreso, PTI). Supuesto.
#   4. Brecha individual pago-salario (cuánto creció la mensualidad contra el salario de cada acreditado).
#   6. (opcional) Ingreso exacto con distribución log-normal ajustada a los conteos reales del SNIIV.
# Todo controlado por las banderas de la CELDA 1. Semilla fija: misma semilla = misma base.

# %% CELDA 1 — Configuración
import os, json, argparse
import numpy as np
import pandas as pd
from scipy import stats, optimize

ap = argparse.ArgumentParser()
ap.add_argument('--entrada', default='base_sintetica_infonavit_cdmx_2017_2025.csv')
ap.add_argument('--salida', default='salida_v2')
ap.add_argument('--semilla', type=int, default=42)
ap.add_argument('--efectos_originacion', type=int, default=1)   # mejora 2
ap.add_argument('--ingreso_lognormal', type=int, default=1)     # mejora 6
ap.add_argument('--mult_salida', type=float, default=1.0)       # sensibilidad (mejora 3)
ap.add_argument('--mult_regreso', type=float, default=1.0)
ap.add_argument('--mult_paga_rea', type=float, default=1.0)
ap.add_argument('--guardar_panel', type=int, default=1)
# --- v4 (E027) ---
ap.add_argument('--transiciones', choices=['v2', 'enoe'], default='v2')
ap.add_argument('--p_paga_rea_base', type=float, default=0.62)   # supuesto v2; se calibra en v4
ap.add_argument('--p_omite_roa_base', type=float, default=0.004) # supuesto v2; se calibra en v4
ap.add_argument('--etiqueta', default='v2')
# v5 (E034): modelo mover-stayer. Una fracción de quienes pierden el empleo formal no regresa a él (p. ej., pasan a la
# informalidad de forma permanente). Con 0 reproduce la v4 exactamente (no se hacen sorteos adicionales).
ap.add_argument('--stayer_frac', type=float, default=0.0)
# v5: al volver al empleo formal, el descuento por nómina cubre solo la mensualidad del mes; los atrasos quedan pendientes
# (en la v4 se pagaban 2 mensualidades por mes hasta ponerse al corriente). Con probabilidad p_ponerse_roa se paga 1 extra.
ap.add_argument('--p_ponerse_roa', type=float, default=1.0)   # prob. mensual de pagar una mensualidad extra de atraso (1 = v4)
args, _ = ap.parse_known_args()
rng = np.random.default_rng(args.semilla)
os.makedirs(args.salida, exist_ok=True)

# %% CELDA 2 — Parámetros oficiales (mismos de la v1; fuente en la metodología)
UMA_D = {2016: 73.04, 2017: 75.49, 2018: 80.60, 2019: 84.49, 2020: 86.88, 2021: 89.62,
         2022: 96.22, 2023: 103.74, 2024: 108.57, 2025: 113.14}
SM_D = {2016: 73.04, 2017: 80.04, 2018: 88.36, 2019: 102.68, 2020: 123.22, 2021: 141.70,
        2022: 172.87, 2023: 207.44, 2024: 248.93, 2025: 278.80}
UMI_D = {2017: 75.49, 2018: 78.43, 2019: 82.22, 2020: 84.55, 2021: 87.21, 2022: 91.56,
         2023: 96.32, 2024: 100.81, 2025: 100.81}            # 2025 congelada (DOF 21-feb-2025)
G_PRE = 0.0425                                                 # mensualidad creciente pre-NECP
T2024 = ([2.2] + [round(2.3 + 0.1 * i, 1) for i in range(38)] + [6.1],
         [3.76, 3.96, 4.15, 4.32, 4.49, 4.71, 4.98, 5.31, 5.51, 5.70, 5.88, 6.06, 6.23, 6.39, 6.56,
          6.71, 6.92, 7.07, 7.21, 7.41, 7.55, 7.74, 7.92, 8.05, 8.23, 8.41, 8.58, 8.69, 8.86, 9.03,
          9.19, 9.35, 9.51, 9.67, 9.82, 9.97, 10.12, 10.27, 10.42, 10.45])
T2025 = ([2.4] + [round(2.5 + 0.1 * i, 1) for i in range(36)] + [6.1],
         [4.15, 4.32, 4.49, 4.71, 4.98, 5.31, 5.51, 5.70, 5.88, 6.06, 6.23, 6.39, 6.56, 6.71, 6.92,
          7.07, 7.21, 7.41, 7.55, 7.74, 7.92, 8.05, 8.23, 8.41, 8.58, 8.69, 8.86, 9.03, 9.19, 9.35,
          9.51, 9.67, 9.82, 9.97, 10.12, 10.27, 10.42, 10.45])
TAJUST = ([round(2.6 + 0.1 * i, 1) for i in range(40)] + [6.6],
          [3.69, 3.88, 4.07, 4.26, 4.45, 4.64, 4.83, 5.02, 5.21, 5.40, 5.59, 5.78, 5.96, 6.15, 6.34,
           6.53, 6.72, 6.91, 7.10, 7.29, 7.48, 7.67, 7.86, 8.05, 8.19, 8.33, 8.47, 8.61, 8.76, 8.90,
           9.04, 9.18, 9.32, 9.46, 9.60, 9.74, 9.89, 10.03, 10.17, 10.31, 10.45])
RANGO_ING = {'2.6 o menos': (None, 2.6), '2.61 a 4.00': (2.61, 4.0), '4.01 a 6.00': (4.01, 6.0),
             '6.01 a 9.00': (6.01, 9.0), '9.01 a 12.00': (9.01, 12.0), 'Más de 12': (12.01, 25.0)}

def uma_mensual(anio, mes):
    a = np.where(np.asarray(mes) == 1, np.asarray(anio) - 1, np.asarray(anio))
    return np.vectorize(UMA_D.get)(a) * 30.4

def tasa_pre_necp(sal_uma):
    return np.select([sal_uma <= 2.6, sal_uma <= 4, sal_uma <= 5], [9.28, 11.15, 12.0], 12.0)

def tasa_necp(sal_uma, fecha):
    sal_uma = np.asarray(sal_uma, float); fecha = pd.to_datetime(pd.Series(fecha)).values
    out = np.empty(len(sal_uma))
    for tabla, mask in [(T2024, fecha < np.datetime64('2025-02-01')),
                        (T2025, (fecha >= np.datetime64('2025-02-01')) & (fecha < np.datetime64('2025-05-01'))),
                        (TAJUST, fecha >= np.datetime64('2025-05-01'))]:
        niv, tas = np.array(tabla[0]), np.array(tabla[1])
        idx = np.clip(np.searchsorted(niv, np.round(sal_uma[mask], 1), side='right') - 1, 0, len(niv) - 1)
        out[mask] = tas[idx]
    out = np.where((fecha >= np.datetime64('2025-05-01')) & (sal_uma <= 2.5), 3.50, out)   # Informe 2025
    return out

anualidad = lambda C, r, n: C * r / (1 - (1 + r) ** (-n))

# %% CELDA 3 — Originación de la v1 (datos reales + reglas)
v1 = pd.read_csv(args.entrada, encoding='utf-8-sig')
ORIG = ['id_credito', 'anio_originacion', 'mes_originacion', 'fecha_originacion', 'alcaldia', 'cve_alcaldia',
        'modalidad', 'tipo_financiamiento_sniiv', 'producto', 'esquema_credito', 'denominacion_origen', 'unidad_credito',
        'sexo', 'edad_rango_sniiv', 'edad_originacion', 'ingreso_rango_sniiv', 'salario_uma_originacion',
        'salario_mensual_originacion', 'segmento_vivienda', 'valor_vivienda', 'monto_sniiv', 'saldo_subcuenta_aplicado',
        'monto_credito', 'ltv_originacion', 'supera_monto_maximo', 'tasa_interes_anual', 'plazo_meses',
        'uma_mensual_originacion', 'sm_diario_origen', 'uma_diaria_origen', 'brecha_sm_uma_origen',
        'brecha_acum_sm_uma_a_2025', 'ingreso_hasta_2_6_uma', 'umi_mensual_originacion', 'saldo_inicial_vsm',
        'mensualidad_inicial', 'pti_originacion']
base = v1[ORIG].copy()
n = len(base)
fecha0 = pd.to_datetime(base.fecha_originacion)

# %% CELDA 4 — Mejora 6: ingreso log-normal ajustada a los conteos reales por rango del SNIIV
# La v1 sortea el salario uniforme dentro de cada rango. Aquí se ajusta UNA log-normal (máxima verosimilitud
# con datos agrupados) a cuántos créditos reales hay en cada rango y se sortea dentro del rango con esa forma.
if args.ingreso_lognormal:
    bordes = [(1.0, 2.6), (2.6, 4.0), (4.0, 6.0), (6.0, 9.0), (9.0, 12.0), (12.0, np.inf)]
    etiquetas = list(RANGO_ING)
    conteo = base.ingreso_rango_sniiv.value_counts().reindex(etiquetas).values
    def nll(p):
        mu, ls = p; s = np.exp(ls)
        pr = [stats.lognorm.cdf(b, s, scale=np.exp(mu)) - stats.lognorm.cdf(a, s, scale=np.exp(mu)) for a, b in bordes]
        return -np.sum(conteo * np.log(np.clip(pr, 1e-12, None)))
    fit = optimize.minimize(nll, x0=[np.log(10), np.log(0.6)], method='Nelder-Mead')
    MU, SIG = fit.x[0], np.exp(fit.x[1])
    LOGNORMAL = {'mu': float(MU), 'sigma': float(SIG), 'mediana_uma': float(np.exp(MU))}
    lo_floor = np.array([max(1.0, SM_D[a] / UMA_D[a]) for a in base.anio_originacion])
    lim = base.ingreso_rango_sniiv.map(dict(zip(etiquetas, bordes)))
    a_ = np.maximum(np.array([l for l, h in lim]), lo_floor * (base.ingreso_rango_sniiv == '2.6 o menos'))
    b_ = np.minimum(np.array([h for l, h in lim]), 25.0)
    Fa = stats.lognorm.cdf(a_, SIG, scale=np.exp(MU)); Fb = stats.lognorm.cdf(b_, SIG, scale=np.exp(MU))
    sal_uma = stats.lognorm.ppf(Fa + rng.random(n) * (Fb - Fa), SIG, scale=np.exp(MU))
    sal_uma = np.clip(sal_uma, a_ + 1e-6, b_)
    # Regla de la v1: la mensualidad inicial no puede pasar de 35% del salario
    uma_m = uma_mensual(base.anio_originacion, base.mes_originacion)
    base['salario_uma_originacion'] = sal_uma.round(2)
    base['salario_mensual_originacion'] = (sal_uma * uma_m).round(2)
    # tasa y mensualidad dependen del salario: se recalculan con las reglas oficiales
    esq = base.esquema_credito.values
    r_pre = tasa_pre_necp(sal_uma); r_necp = tasa_necp(sal_uma, fecha0)
    tasa = np.where(esq == 'Pesos pre-NECP creciente', r_pre, np.where(esq == 'VSM (UMI)', 12.0,
                    np.where(base.producto == 'Cofinavit', 10.45, r_necp)))
    base['tasa_interes_anual'] = tasa
    r = tasa / 1200; nper = base.plazo_meses.values
    kk = np.arange(360)
    fac = ((1 + G_PRE) ** (kk // 12))[None, :] / (1 + r[:, None]) ** (kk + 1)[None, :]
    fac = np.where(kk[None, :] < nper[:, None], fac, 0).sum(1)
    pago_pre = base.monto_credito.values / fac
    pago_vsm = anualidad(np.nan_to_num(base.saldo_inicial_vsm.values), r, nper) * base.umi_mensual_originacion.values
    pago_fijo = anualidad(base.monto_credito.values, r, nper)
    base['mensualidad_inicial'] = np.select([esq == 'Pesos pre-NECP creciente', esq == 'VSM (UMI)'],
                                            [pago_pre, pago_vsm], pago_fijo).round(2)
    minimo = base.mensualidad_inicial / 0.35
    sube = base.salario_mensual_originacion < minimo
    base.loc[sube, 'salario_mensual_originacion'] = (minimo[sube] * rng.uniform(1.0, 1.15, sube.sum())).round(2)
    piso = base.anio_originacion.map(SM_D).values * 30.4                      # nunca debajo del salario mínimo de su año
    base['salario_mensual_originacion'] = np.maximum(base.salario_mensual_originacion, piso).round(2)
    base['salario_uma_originacion'] = (base.salario_mensual_originacion / uma_m).round(2)
    base['pti_originacion'] = (base.mensualidad_inicial / base.salario_mensual_originacion).round(4)
    print('Log-normal ajustada al SNIIV:', LOGNORMAL, '| salarios subidos por la regla de 35%:', int(sube.sum()))
else:
    LOGNORMAL = None

# %% CELDA 5 — Supuestos de comportamiento (valores finales de la metodología)
P_SALIDA = 0.11 * args.mult_salida          # anual ROA -> REA (el doble abr-dic 2020)
P_REGRESO = 0.22 * args.mult_regreso        # anual REA -> ROA
P_PRORROGA, P_PRORROGA_COVID, MESES_PRORROGA = 0.40, 0.80, 5
P_PREPAGO = 0.012
P_CONVERSION = {2019: .10, 2020: .10, 2021: .15, 2022: .45, 2023: .40, 2024: .45, 2025: .55}
P_REGULARIZA = 0.10
COVID = (pd.Timestamp('2020-04-01'), pd.Timestamp('2020-12-31'))
def p_omite_roa(pti):
    return np.clip(args.p_omite_roa_base + 0.25 * np.maximum(pti - 0.30, 0), 0, 0.30)
def p_paga_rea(pti, atraso, es_necp):
    return np.clip((args.p_paga_rea_base - 1.2 * np.maximum(pti - 0.20, 0) - 0.22 * (atraso >= 3) + 0.08 * es_necp) * args.mult_paga_rea, 0.03, 0.95)
def mensual(p):
    return 1 - (1 - p) ** (1 / 12)

# Mejora 2 (SUPUESTO declarado): el riesgo de perder el empleo formal es mayor en jóvenes, ingresos bajos y
# cargas de pago altas (dirección consistente con la rotación laboral de la ENOE; magnitud supuesta).
# Los pesos se normalizan a promedio 1, así que la tasa total de salida sigue siendo 11% anual.
if args.efectos_originacion:
    w = np.select([base.edad_originacion < 30, base.edad_originacion < 45], [1.30, 1.00], 0.85)
    w = w * np.select([base.salario_uma_originacion <= 4, base.salario_uma_originacion <= 9], [1.35, 1.10], 0.85)
    w = w * np.where(base.pti_originacion > 0.25, 1.20, 1.0)
    W_SALIDA = w / w.mean()
else:
    W_SALIDA = np.ones(n)

# v4 (E027): tasas ANUALES de la ENOE con filtro de persistencia (resultados/E026_enoe_transiciones/transiciones_enoe.csv).
# Pérdida por edad actual (nacional); multiplicador por ingreso actual (nacional, relativo a la tasa nacional 0.2058).
# Regreso: nacional, perfil 30-59 (0.6817 anual). Sin efecto de PTI (no hay respaldo en la ENOE).
ENOE_PERDIDA_EDAD = ([30, 40, 50, 60], [0.2630, 0.1656, 0.1566, 0.1903, 0.5253])
ENOE_MULT_INGRESO = ([2.6, 5.0, 10.0], [0.2140 / 0.2058, 0.2033 / 0.2058, 0.1630 / 0.2058, 0.1565 / 0.2058])
ENOE_REGRESO = 0.6817
def p_salida_enoe(edad, sal_uma):
    pe = np.array(ENOE_PERDIDA_EDAD[1])[np.searchsorted(ENOE_PERDIDA_EDAD[0], edad, side='right')]
    mi = np.array(ENOE_MULT_INGRESO[1])[np.searchsorted(ENOE_MULT_INGRESO[0], sal_uma, side='right')]
    return np.clip(pe * mi, 0, 0.9)

# %% CELDA 6 — Simulación mensual ene-2017 a dic-2025 (guarda el historial)
meses = pd.period_range('2017-01', '2025-12', freq='M')
t0 = ((base.anio_originacion - 2017) * 12 + base.mes_originacion - 1).values
esq = np.select([base.esquema_credito == 'Pesos pre-NECP creciente', base.esquema_credito == 'VSM (UMI)'], [0, 1], 2)
r = base.tasa_interes_anual.values / 1200; nper = base.plazo_meses.values
saldo = np.where(esq == 1, np.nan_to_num(base.saldo_inicial_vsm.values), base.monto_credito.values).astype(float)
pago = np.where(esq == 1, base.mensualidad_inicial.values / np.where(base.umi_mensual_originacion > 0, base.umi_mensual_originacion, 1),
                base.mensualidad_inicial.values).astype(float)
pago0_pesos = base.mensualidad_inicial.values.astype(float)
rm = r.copy(); salario = base.salario_mensual_originacion.values.astype(float).copy(); sal0 = salario.copy()
regimen = np.zeros(n, int); prorroga_rest = np.zeros(n, int); atraso = np.zeros(n, int)
liquidado = np.zeros(n, bool); convertido = np.zeros(n, bool); fecha_conv = np.full(n, 'No aplica', object)
esperados = np.zeros(n, int); realizados = np.zeros(n, int); omitidos = np.zeros(n, int)
total_pagado = np.zeros(n); meses_rea = np.zeros(n, int); n_prorrogas = np.zeros(n, int)
racha_rea = np.zeros(n, int)
stayer = np.zeros(n, bool)
panel = []

for t, per in enumerate(meses):
    y, mth = per.year, per.month; fecha = per.to_timestamp()
    viva = (t > t0) & ~liquidado
    if mth == 1:
        g = np.clip(rng.normal((UMA_D[y] / UMA_D[y - 1] - 1) - 0.01, 0.03, n), -0.10, 0.20)
        salario = np.where(viva, salario * (1 + g), salario)
    aniv = viva & (esq == 0) & ((t - t0) % 12 == 0) & (y < 2025)
    pago[aniv] *= 1 + G_PRE
    if y in P_CONVERSION:
        cv = viva & (esq == 1) & (rng.random(n) < mensual(P_CONVERSION[y]))
        if cv.any():
            saldo[cv] = saldo[cv] * UMI_D[y] * 30.4
            rm[cv] = 10.45 / 1200                                  # Cofinavit en pesos (portal Infonavit)
            rest = np.maximum(nper[cv] - (t - t0[cv]), 12)
            pago[cv] = anualidad(saldo[cv], rm[cv], rest)
            esq[cv] = 2; convertido[cv] = True; fecha_conv[cv] = str(per)
    covid = COVID[0] <= fecha <= COVID[1]
    u = rng.random(n)
    if args.transiciones == 'enoe':
        p_sal = p_salida_enoe(base.edad_originacion.values + (y - base.anio_originacion.values), salario / (UMA_D[y] * 30.4))
        p_reg = ENOE_REGRESO
    else:
        p_sal = np.clip(P_SALIDA * W_SALIDA, 0, 0.9); p_reg = P_REGRESO
    sale = viva & (regimen == 0) & (u < mensual(p_sal) * (2 if covid else 1))
    pr = sale & (rng.random(n) < (P_PRORROGA_COVID if covid else P_PRORROGA))
    regimen[sale & ~pr] = 1
    regimen[pr] = 2; prorroga_rest[pr] = MESES_PRORROGA; n_prorrogas[pr] += 1
    if args.stayer_frac > 0 and sale.any():
        stayer[sale] = rng.random(int(sale.sum())) < args.stayer_frac
    regresa = viva & (regimen == 1) & ~sale & (u < mensual(p_reg)) & ~stayer
    regimen[regresa] = 0
    en_pr = viva & (regimen == 2); prorroga_rest[en_pr] -= 1
    regimen[en_pr & (prorroga_rest <= 0)] = 1
    meses_rea += viva & (regimen == 1)
    racha_rea = np.where(viva & (regimen == 1), racha_rea + 1, 0)

    umi_m = UMI_D[y] * 30.4
    pago_pesos = np.where(esq == 1, pago * umi_m, pago)
    pti = pago_pesos / salario
    due = viva & (regimen != 2)
    p_pay = np.where(regimen == 0, 1 - p_omite_roa(pti), p_paga_rea(pti, atraso, esq == 2))
    paid = due & (rng.random(n) < p_pay)
    cura = paid & (regimen == 1) & (atraso > 0) & (rng.random(n) < P_REGULARIZA)
    extra_roa = (rng.random(n) < args.p_ponerse_roa) if args.p_ponerse_roa < 1 else np.ones(n, bool)
    k_pag = np.where(cura, 1 + atraso, np.where(paid & (regimen == 0) & (atraso > 0) & extra_roa, 2, 1))
    saldo = np.where(viva, saldo * (1 + rm), saldo)
    saldo = np.where(paid, saldo - k_pag * pago, saldo)
    extra = viva & (regimen == 0) & (esq == 2) & due
    saldo = np.where(extra, saldo - 0.05 * salario, saldo)
    total_pagado += np.where(paid, k_pag * pago_pesos, 0) + np.where(extra, 0.05 * salario, 0)
    atraso = np.where(paid, np.maximum(atraso - (k_pag - 1), 0), np.where(due, atraso + 1, atraso))
    esperados += due; realizados += paid; omitidos += due & ~paid
    pp = viva & (regimen == 0) & (atraso == 0) & (rng.random(n) < mensual(P_PREPAGO))
    total_pagado += np.where(pp, np.where(esq == 1, saldo * umi_m, saldo), 0)
    fin = viva & ((saldo <= 0) | pp)
    liquidado |= fin; saldo[fin] = 0

    if viva.any():
        ix = np.where(viva)[0]
        saldo_p = np.where(esq[ix] == 1, saldo[ix] * umi_m, saldo[ix])
        panel.append(pd.DataFrame({
            'id_credito': base.id_credito.values[ix], 'periodo': str(per), 'anio': y, 'mes': mth,
            'meses_credito': t - t0[ix],
            'regimen': np.where(liquidado[ix], 'Liquidado', np.select([regimen[ix] == 0, regimen[ix] == 1], ['ROA', 'REA'], 'Prórroga')),
            'meses_rea_racha': racha_rea[ix], 'meses_rea_acum': meses_rea[ix],
            'salario_mensual': salario[ix].round(2), 'mensualidad_pesos': np.where(liquidado[ix], 0, pago_pesos[ix]).round(2),
            'pti': np.where(liquidado[ix], 0, pti[ix]).round(4),
            'brecha_pago_salario': np.where(liquidado[ix], np.nan, (pago_pesos[ix] / pago0_pesos[ix]) / (salario[ix] / sal0[ix])).round(4),
            'unidad_vigente': np.select([esq[ix] == 0, esq[ix] == 1], ['Pesos creciente', 'VSM (UMI)'], 'Pesos fijo'),
            'pago_mes': paid[ix].astype(int), 'mensualidades_vencidas': np.where(liquidado[ix], 0, atraso[ix]),
            'saldo_pesos': saldo_p.round(2), 'liquidado': liquidado[ix].astype(int),
        }))
print('Simulación terminada')

# %% CELDA 7 — Base al corte 31-dic-2025 (mismas columnas que la v1 + nuevas)
umi25, uma25 = UMI_D[2025] * 30.4, UMA_D[2025] * 30.4
saldo_pesos = np.where(esq == 1, saldo * umi25, saldo)
pago_final = np.where(esq == 1, pago * umi25, pago)
etapa = np.where(liquidado, 0, np.where(atraso >= 3, 3, np.where(atraso >= 1, 2, 1)))
reg_txt = np.where(liquidado, 'Liquidado', np.select([regimen == 0, regimen == 1], ['ROA', 'REA'], 'Prórroga'))
out = base.copy()
out['unidad_actual'] = np.where(convertido, 'Pesos (convertido de VSM, pago fijo)', base.unidad_credito)
out['convertido_vsm_a_pesos'] = convertido.astype(int); out['periodo_conversion'] = fecha_conv
out['edad_actual'] = base.edad_originacion + (2025 - base.anio_originacion)
out['salario_mensual_actual'] = salario.round(2)
out['tasa_actual'] = (rm * 1200).round(2)
out['mensualidad_actual'] = np.where(liquidado, 0, pago_final).round(2)
out['pti_actual'] = np.where(liquidado, 0, pago_final / salario).round(4)
out['brecha_pago_salario'] = np.where(liquidado, 0, (pago_final / pago0_pesos) / (salario / sal0)).round(4)   # mejora 4
out['saldo_actual'] = saldo_pesos.round(2); out['saldo_actual_umas'] = (saldo_pesos / uma25).round(2)
out['saldo_vs_monto'] = (saldo_pesos / base.monto_credito).round(4)
out['total_pagado'] = total_pagado.round(2); out['veces_pagado_vs_monto'] = (total_pagado / base.monto_credito).round(4)
out['antiguedad_credito_meses'] = np.maximum(len(meses) - 1 - t0, 0)
out['pagos_esperados'] = esperados; out['pagos_realizados'] = realizados; out['pagos_omitidos_acum'] = omitidos
out['mensualidades_vencidas'] = np.where(liquidado, 0, atraso); out['dias_atraso'] = np.where(liquidado, 0, atraso * 30)
out['regimen_actual'] = reg_txt; out['meses_en_rea'] = meses_rea; out['meses_en_rea_racha_actual'] = racha_rea
out['num_prorrogas'] = n_prorrogas; out['etapa_riesgo'] = etapa
out['estatus_credito'] = np.where(liquidado, 'Liquidado', np.where(etapa == 3, 'Vencido', 'Vigente'))
out['cartera_vencida'] = (etapa == 3).astype(int)
out['fecha_corte'] = '2025-12-31'; out['origen_dato'] = 'Sintético calibrado (v2)'
out['version_base'] = 'v2'
out.to_csv(os.path.join(args.salida, f'base_sintetica_infonavit_cdmx_2017_2025_{args.etiqueta}.csv'), index=False, encoding='utf-8-sig')

# %% CELDA 8 — Panel mensual y fotos anuales con variable objetivo a 12 meses
P = pd.concat(panel, ignore_index=True)
P['vencido'] = (P.mensualidades_vencidas >= 3).astype(int)
if args.guardar_panel:
    P.to_parquet(os.path.join(args.salida, f'panel_mensual_infonavit_{args.etiqueta}.parquet'), index=False)
# Foto de cada diciembre (2017-2024) con lo que se sabía ese día; objetivo = cae en vencido en los 12 meses siguientes
dic = P[(P.mes == 12) & (P.liquidado == 0) & (P.anio <= 2024)].copy()
fut = P[['id_credito', 'anio', 'vencido']].copy()
fut = fut.groupby(['id_credito', 'anio']).vencido.max().rename('vencido_en_anio').reset_index()
fut['anio'] -= 1
dic = dic.merge(fut, on=['id_credito', 'anio'], how='left')
dic['vence_12m'] = ((dic.vencido == 0) & (dic.vencido_en_anio == 1)).astype(int)
dic = dic[dic.vencido == 0].drop(columns=['vencido', 'vencido_en_anio'])          # solo los que estaban al corriente
dic = dic.merge(base[['id_credito', 'anio_originacion', 'alcaldia', 'producto', 'esquema_credito', 'sexo',
                      'edad_originacion', 'salario_uma_originacion', 'ltv_originacion', 'pti_originacion',
                      'tasa_interes_anual', 'plazo_meses', 'segmento_vivienda', 'modalidad']], on='id_credito')
dic.rename(columns={'anio': 'anio_foto'}).to_csv(os.path.join(args.salida, f'fotos_anuales_infonavit_{args.etiqueta}.csv'), index=False, encoding='utf-8-sig')

# %% CELDA 9 — Validación rápida contra cifras oficiales y la v1
act = out[out.estatus_credito != 'Liquidado']
res = {
    'semilla': args.semilla, 'efectos_originacion': args.efectos_originacion, 'ingreso_lognormal': args.ingreso_lognormal,
    'mult_salida': args.mult_salida, 'mult_regreso': args.mult_regreso, 'mult_paga_rea': args.mult_paga_rea,
    'vencidos_pct': round(100 * act.cartera_vencida.mean(), 2),
    'imor_saldo_pct': round(100 * act.loc[act.cartera_vencida == 1, 'saldo_actual'].sum() / act.saldo_actual.sum(), 2),
    'mora_roa_pct': round(100 * act[act.regimen_actual == 'ROA'].cartera_vencida.mean(), 2),
    'mora_rea_pct': round(100 * act[act.regimen_actual == 'REA'].cartera_vencida.mean(), 2),
    'saldo_rea_pct': round(100 * act[act.regimen_actual == 'REA'].saldo_actual.sum() / act.saldo_actual.sum(), 2),
    'vsm_convertidos_pct': round(100 * out.loc[out.denominacion_origen == 'VSM', 'convertido_vsm_a_pesos'].mean(), 1),
    'liquidados': int((out.estatus_credito == 'Liquidado').sum()),
    'prorroga_dic2020_pct': round(100 * (P[(P.periodo == '2020-12')].regimen == 'Prórroga').mean(), 2),
    'fotos_filas': int(len(dic)), 'vence_12m_pct': round(100 * dic.vence_12m.mean(), 2),
    'lognormal': LOGNORMAL,
}
# v4: mora en SALDO por régimen (así la reportan los estados financieros) y parámetros usados
for rg in ['ROA', 'REA']:
    a = act[act.regimen_actual == rg]
    res[f'mora_{rg.lower()}_saldo_pct'] = round(100 * a.loc[a.cartera_vencida == 1, 'saldo_actual'].sum() / a.saldo_actual.sum(), 2)
res.update({'transiciones': args.transiciones, 'p_paga_rea_base': args.p_paga_rea_base, 'p_omite_roa_base': args.p_omite_roa_base,
            'creditos_rea_pct': round(100 * (act.regimen_actual == 'REA').mean(), 2)})
# IMOR (saldo) de cada diciembre, para comparar con la serie oficial
imor = {}
for y in range(2017, 2026):
    d = P[(P.periodo == f'{y}-12') & (P.liquidado == 0)]
    imor[y] = round(100 * d.loc[d.vencido == 1, 'saldo_pesos'].sum() / d.saldo_pesos.sum(), 2)
res['imor_anual'] = imor
json.dump(res, open(os.path.join(args.salida, f'validacion_{args.etiqueta}.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
