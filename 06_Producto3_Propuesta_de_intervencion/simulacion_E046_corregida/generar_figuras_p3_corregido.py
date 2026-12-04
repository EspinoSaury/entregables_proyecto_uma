# Figuras 6.6 y 6.7 del Producto 3 con el simulador corregido (E046: regularización de atrasos y prórroga vigente)
# y la propuesta A5 (E046b; desde el 28-nov: la regla decide quién recibe A3 y el modelo prioriza el contacto). Reemplaza F07 y F38 de generar_figuras.py / generar_figuras_complemento.py.
# Uso: python figuras/generar_figuras_p3_corregido.py   (desde la raíz del repositorio)
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from generar_figuras import plt, guardar, barras_h, R, AZUL, NARANJA, AQUA, GRIS, GRIS_CLARO, TINTA2

E = R / 'E046_p3_con_regularizacion'
A0, A1, A2, A3, A4 = 'A0 Situación actual', 'A1 Pesos al 4%', 'A2 Tasa por ingreso + plazo + pago ≤ 25%', 'A3 Focalizada', 'A4 Recomendación individual'
P = pd.read_csv(E / 'final/por_credito.csv.gz'); U = pd.read_csv(E / 'puntaje_universo_p3.csv')
b = pd.read_csv(R.parent / 'datos_generados/v5/s42/base_sintetica_infonavit_cdmx_2017_2025_v5.csv', encoding='utf-8-sig',
                usecols=['id_credito', 'regimen_actual', 'ingreso_hasta_2_6_uma', 'edad_actual', 'saldo_actual'])
U = U.merge(b, on='id_credito')
U['grupo'] = np.select([U.regimen_actual != 'ROA', U.ingreso_hasta_2_6_uma == 1, U.edad_actual >= 60],
                       ['Sin empleo formal', 'Ingreso ≤ 2.6 UMA', '60 años o más'], 'Resto')
usa3 = U.vulnerable.set_axis(U.id_credito)   # A5 = la regla decide (A3 a vulnerables, A2 al resto); el modelo solo ordena el contacto

def con_a5(g):
    a2, a3 = g[g.alternativa == A2].set_index('id_credito'), g[g.alternativa == A3].set_index('id_credito')
    m = usa3.loc[a2.index].values[:, None]
    a5 = pd.DataFrame(np.where(m, a3[a2.columns].values, a2.values), index=a2.index, columns=a2.columns).reset_index()
    a5['alternativa'] = 'A5 La regla decide, el modelo prioriza'
    return pd.concat([g, a5], ignore_index=True)
P = pd.concat([con_a5(g) for _, g in P.groupby('escenario', sort=False)], ignore_index=True)
for c in ['vp_cobro', 'quita', 'saldo_liberado', 'pti_inicial', 'pago_inicial']: P[c] = P[c].astype(float)
for c in ['vencida_2030', 'liquida_en_plazo']: P[c] = P[c].astype(str).isin(['True', '1', '1.0'])
ORD = [A0, A1, A2, A3, A4, 'A5 La regla decide, el modelo prioriza']
NOM = ['A0 Situación actual', 'A1 Pesos al 4%', 'A2 Tasa por ingreso', 'A3 Focalizada para todos', 'A4 Recomendación individual', 'A5 Regla + prioridad del modelo']
def tabla(esc):
    g = P[P.escenario == esc]; vp0 = g[g.alternativa == A0].vp_cobro.sum()
    t = g.groupby('alternativa').agg(pti=('pti_inicial', 'median'), mas25=('pti_inicial', lambda x: (x > 0.25).mean()), liquida=('liquida_en_plazo', 'mean'),
                                     vencida=('vencida_2030', 'mean'), vp=('vp_cobro', 'sum'), quita=('quita', 'sum'), liberado=('saldo_liberado', 'sum')).loc[ORD]
    t['dvpn'] = (t.vp - vp0) / 1e6; t[['vp', 'quita', 'liberado']] /= 1e6; t[['pti', 'mas25', 'liquida', 'vencida']] *= 100
    return t
T = {e: tabla(e) for e in ['Base', 'Estable', 'Estrés inflacionario']}
pd.concat(T, names=['escenario']).round(1).to_csv(E / 'resultados_con_A5.csv')
G = P[P.escenario == 'Base'].merge(U[['id_credito', 'grupo']], on='id_credito').groupby(['grupo', 'alternativa']).vencida_2030.mean().unstack() * 100
G.round(1).to_csv(E / 'grupos_con_A5.csv')
print(pd.concat(T, names=['escenario']).round(1).to_string()); print(G.round(1)[ORD].to_string())

# Figura 6.6
t = T['Base']
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.4), gridspec_kw={'wspace': 0.85})
barras_h(a1, NOM, t.vencida.values, 5, '{:.1f}%', (0, 32)); a1.set_title('Cartera vencida en 2030 (menor es mejor)'); a1.set_xlabel('%')
y = np.arange(6)[::-1]; h = 0.26
for k, (e, c) in enumerate(zip(['Base', 'Estable', 'Estrés inflacionario'], [AZUL, AQUA, NARANJA])):
    a2.barh(y + (1 - k) * h, T[e].dvpn.values, h, color=c, label=e, edgecolor='white', linewidth=1.5)
a2.axvline(0, color=TINTA2, lw=0.8); a2.set_yticks(y, NOM); a2.grid(axis='y', visible=False)
a2.set_title('Cambio en valor presente para el Infonavit'); a2.set_xlabel('ΔVPN contra la situación actual (millones de pesos)'); a2.legend(fontsize=8.5, loc='lower left')
fig.suptitle(f'A5 baja la cartera vencida de {t.vencida[A0]:.1f}% a {t.vencida.iloc[5]:.1f}% y le deja {t.dvpn.iloc[5]:+.0f} millones al Infonavit; A2 recupera más valor y A3 baja más la mora',
             x=0.0, ha='left', fontsize=12, fontweight='bold', y=1.04)
guardar(fig, 'F07_producto3_alternativas', 'E046 y E046b (simulador con regularización y prórroga vigente, base v5, 21,482 créditos anteriores a mayo de 2021)')

# Figura 6.7
gr = ['Sin empleo formal', '60 años o más', 'Ingreso ≤ 2.6 UMA', 'Resto']; n = U.grupo.value_counts()
alts = [A0, A1, A2, A3, 'A5 La regla decide, el modelo prioriza']; cols = [GRIS, '#c9c7c0', GRIS_CLARO, NARANJA, AZUL]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.5, 4.3), gridspec_kw={'wspace': 0.3, 'width_ratios': [1.6, 1]})
x = np.arange(4); w = 0.16
for k, (a, c) in enumerate(zip(alts, cols)):
    a1.bar(x + (k - 2) * w, [G.loc[g_, a] for g_ in gr], w, color=c, label=NOM[ORD.index(a)], edgecolor='white')
a1.set_xticks(x, [f'{g_}\n({n[g_]:,} créditos)' for g_ in gr], fontsize=8.5); a1.set(title='Cartera vencida en 2030 por grupo (escenario base)', ylabel='% en cartera vencida')
a1.legend(fontsize=7.5, ncol=3); a1.grid(axis='x', visible=False); a1.set_ylim(0, 45)
q = U.groupby('grupo').apply(lambda d: 100 * d.alerta.mean(), include_groups=False).loc[gr]
a2.barh(range(4)[::-1], q.values, color=[AZUL] * 3 + [NARANJA], edgecolor='white')
for yy, v in zip(range(4)[::-1], q.values): a2.text(v + 1, yy, f'{v:.0f}%', va='center', fontsize=8.5)
a2.set_yticks(range(4)[::-1], gr); a2.set(title='El modelo prioriza: a quién contactar primero', xlabel='% del grupo en alerta del modelo (contacto prioritario)', xlim=(0, 115)); a2.grid(axis='y', visible=False)
fig.suptitle('La regla da A3 a los vulnerables; el modelo decide a quién llamar primero, sobre todo a quien no tiene empleo formal', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.05)
guardar(fig, 'F38_p3_grupos_a4', 'E046b (escenario base): A5 = A3 a vulnerables por regla, A2 al resto; alerta = modelo oficial (umbral de vigilancia)')
