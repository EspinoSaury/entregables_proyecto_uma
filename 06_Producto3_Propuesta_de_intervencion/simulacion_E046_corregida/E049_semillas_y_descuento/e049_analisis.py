# E049: 20 semillas de comportamiento (intervalos) y sensibilidad a la tasa de descuento real (3%, 4.5%, 6%)
import pandas as pd, numpy as np, glob, os, json
from scipy import stats
R = 'resultados/E049_semillas_y_descuento'
U = pd.read_csv('resultados/E046_p3_con_regularizacion/puntaje_universo_p3.csv').set_index('id_credito')
A0, A1, A2, A3, A4 = 'A0 Situación actual', 'A1 Pesos al 4%', 'A2 Tasa por ingreso + plazo + pago ≤ 25%', 'A3 Focalizada', 'A4 Recomendación individual'
def politicas(P):
    out = []
    for esc, d in P.groupby('escenario'):
        w = {a: d[d.alternativa == a].set_index('id_credito').loc[U.index] for a in (A0, A1, A2, A3, A4)}
        vp0 = w[A0].vp_cobro.sum()
        def mezcla(m):  # A3 donde m, A2 en el resto
            v = np.where(m, w[A3].vencida_2030, w[A2].vencida_2030); vp = np.where(m, w[A3].vp_cobro, w[A2].vp_cobro)
            return v.mean() * 100, (vp.sum() - vp0) / 1e6
        res = {'A0 Sin cambios': (w[A0].vencida_2030.mean() * 100, 0.0)}
        for k, a in [('A1 Pesos al 4%', A1), ('A2 Tasa por ingreso', A2), ('A3 Para todos', A3), ('A4 Motor individual', A4)]:
            res[k] = (w[a].vencida_2030.mean() * 100, (w[a].vp_cobro.sum() - vp0) / 1e6)
        res['Solo la regla'] = mezcla(U.vulnerable.values)
        res['Solo el modelo'] = mezcla(U.alerta.values)
        res['A5 Propuesta'] = mezcla((U.vulnerable | U.alerta).values)
        for k, (v, dv) in res.items(): out.append({'escenario': esc, 'politica': k, 'vencida': v, 'dvpn': dv})
    return pd.DataFrame(out)
filas = []
for d in sorted(glob.glob(f'{R}/seed_*')):
    if not os.path.isdir(d): continue
    t = politicas(pd.read_csv(f'{d}/por_credito.csv.gz')); t['seed'] = int(d.split('_')[-1]); filas.append(t)
S = pd.concat(filas); S.to_csv(f'{R}/por_semilla.csv', index=False)
n = S.seed.nunique(); tq = stats.t.ppf(0.975, n - 1)
res = S.groupby(['escenario', 'politica']).agg(vencida=('vencida', 'mean'), vencida_sd=('vencida', 'std'), dvpn=('dvpn', 'mean'), dvpn_sd=('dvpn', 'std')).reset_index()
for c in ('vencida', 'dvpn'):
    res[c + '_ic_lo'] = res[c] - tq * res[c + '_sd'] / np.sqrt(n); res[c + '_ic_hi'] = res[c] + tq * res[c + '_sd'] / np.sqrt(n)
res.round(2).to_csv(f'{R}/resumen_intervalos.csv', index=False)
# Diferencias pareadas (misma semilla)
comp = [('A5 Propuesta', 'A3 Para todos'), ('A5 Propuesta', 'Solo la regla'), ('A5 Propuesta', 'Solo el modelo'), ('Solo el modelo', 'Solo la regla'), ('A5 Propuesta', 'A2 Tasa por ingreso'), ('A5 Propuesta', 'A0 Sin cambios')]
dif = []
for esc in S.escenario.unique():
    W = S[S.escenario == esc].pivot(index='seed', columns='politica')
    for a, b in comp:
        for m in ('vencida', 'dvpn'):
            x = W[m][a] - W[m][b]; se = x.std(ddof=1) / np.sqrt(n)
            dif.append({'escenario': esc, 'comparacion': f'{a} − {b}', 'metrica': 'puntos de cartera vencida' if m == 'vencida' else 'mdp de VPN',
                        'media': x.mean(), 'ic_lo': x.mean() - tq * se, 'ic_hi': x.mean() + tq * se, 'p_valor': stats.ttest_1samp(x, 0).pvalue})
D = pd.DataFrame(dif); D.round(3).to_csv(f'{R}/diferencias_pareadas.csv', index=False)
# Tasa de descuento (semilla 7)
T = []
for tasa in ('0.03', '0.06'):
    t = politicas(pd.read_csv(f'{R}/tasa_{tasa}/por_credito.csv.gz')); t['tasa_real'] = float(tasa); T.append(t)
t7 = politicas(pd.read_csv('resultados/E046_p3_con_regularizacion/final/por_credito.csv.gz')); t7['tasa_real'] = 0.045; T.append(t7)
T = pd.concat(T); T.round(2).to_csv(f'{R}/sensibilidad_tasa.csv', index=False)
print('n semillas', n)
print(res[res.escenario == 'Base'][['politica', 'vencida', 'vencida_ic_lo', 'vencida_ic_hi', 'dvpn', 'dvpn_ic_lo', 'dvpn_ic_hi']].round(2).to_string(index=False))
print(D[D.escenario == 'Base'].round(3).to_string(index=False))
print(T[T.escenario == 'Base'].pivot(index='politica', columns='tasa_real', values='dvpn').round(1).to_string())
print(T[T.escenario == 'Base'].pivot(index='politica', columns='tasa_real', values='vencida').round(2).to_string())
