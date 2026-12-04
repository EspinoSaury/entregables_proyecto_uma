# Diagnóstico basado en datos (base v5, semilla 42). Uso: python figuras/generar_figuras_diagnostico.py
# Genera F23-F29 e imprime las tablas de indicadores que usa el documento.
import json
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from generar_figuras import RAIZ, R, guardar, AZUL, NARANJA, AQUA, GRIS, GRIS_CLARO, TINTA, TINTA2, _datos_prueba_v5

B = RAIZ / 'datos_generados/v5/s42'
SM = {2016: 73.04, 2017: 80.04, 2018: 88.36, 2019: 102.68, 2020: 123.22, 2021: 141.70, 2022: 172.87, 2023: 207.44, 2024: 248.93, 2025: 278.80}
UMA = {2016: 73.04, 2017: 75.49, 2018: 80.60, 2019: 84.49, 2020: 86.88, 2021: 89.62, 2022: 96.22, 2023: 103.74, 2024: 108.57, 2025: 113.14}
UMI = {2017: 75.49, 2018: 78.43, 2019: 82.22, 2020: 84.55, 2021: 87.21, 2022: 91.56, 2023: 96.32, 2024: 100.81, 2025: 100.81}
UMA_M = {k: v for k, v in UMA.items() if k >= 2017}


def cargar():
    b = pd.read_csv(B / 'base_sintetica_infonavit_cdmx_2017_2025_v5.csv', encoding='utf-8-sig', low_memory=False)
    f = pd.read_csv(B / 'fotos_anuales_infonavit_v5.csv', encoding='utf-8-sig')
    f['edad'] = f.edad_originacion + (f.anio_foto - f.anio_originacion)
    f['antiguedad'] = f.meses_credito / 12
    f['ingreso_umas'] = f.salario_mensual / (f.anio_foto.map(UMA_M) * 30.4)
    return b, f


def indicadores(b):
    a = b[b.regimen_actual != 'Liquidado']; s = a.saldo_actual; v = a.cartera_vencida == 1
    ind = {'creditos_activos': len(a), 'saldo_total_mdp': s.sum() / 1e6,
           'pct_vencidos': v.mean() * 100, 'imor_saldo': s[v].sum() / s.sum() * 100,
           'saldo_rea_pct': s[a.regimen_actual == 'REA'].sum() / s.sum() * 100,
           'mora_saldo_roa': s[v & (a.regimen_actual == 'ROA')].sum() / s[a.regimen_actual == 'ROA'].sum() * 100,
           'mora_saldo_rea': s[v & (a.regimen_actual == 'REA')].sum() / s[a.regimen_actual == 'REA'].sum() * 100,
           'pti_mediana': a.pti_actual.median() * 100, 'pct_pti_mayor_30': (a.pti_actual > 0.30).mean() * 100,
           'pct_deben_mas_que_prestado': (a.saldo_vs_monto > 1).mean() * 100,
           'veces_pagado_mediana': a.veces_pagado_vs_monto.median(),
           'vsm_convertidos': int(b.convertido_vsm_a_pesos.sum()), 'vsm_originados': int((b.esquema_credito == 'VSM (UMI)').sum())}
    print(json.dumps({k: round(float(x), 2) for k, x in ind.items()}, indent=1))
    por = a.groupby('esquema_credito').agg(creditos=('id_credito', 'size'), vencido=('cartera_vencida', 'mean'),
                                           deben_mas=('saldo_vs_monto', lambda x: (x > 1).mean()),
                                           pti=('pti_actual', 'median'), brecha_pago_salario=('brecha_pago_salario', 'median'),
                                           brecha_acum=('brecha_acum_sm_uma_a_2025', 'median'))
    print(por.round(3).to_string())
    return ind


def f_brecha(b):
    a = b[b.regimen_actual != 'Liquidado']
    anios = list(range(2017, 2026))
    fig, axs = plt.subplots(1, 3, figsize=(13, 4), gridspec_kw={'wspace': 0.35})
    for serie, c, n in [(SM, NARANJA, 'Salario mínimo'), (UMA, AZUL, 'UMA'), (UMI, AQUA, 'UMI (créditos VSM)')]:
        y = [serie[t] / serie[2017] for t in anios]
        axs[0].plot(anios, y, marker='o', ms=3.5, color=c, lw=1.8, label=n); axs[0].text(2025.15, y[-1], f'{y[-1]:.2f}×', va='center', fontsize=8.5)
    axs[0].set(title='Crecimiento desde 2017 (2017 = 1)', xlabel='Año'); axs[0].legend(fontsize=8.5, loc='upper left'); axs[0].set_xlim(2016.7, 2025.9)
    g = a.groupby('anio_originacion').agg(br=('brecha_acum_sm_uma_a_2025', 'median'), mas=('saldo_vs_monto', lambda x: (x > 1).mean() * 100),
                                          ven=('cartera_vencida', lambda x: x.mean() * 100))
    axs[1].bar(g.index, g.br, color=AZUL, width=0.65, edgecolor='white', linewidth=2)
    for x, v in zip(g.index, g.br): axs[1].text(x, v + 0.03, f'{v:.2f}', ha='center', fontsize=8)
    axs[1].axhline(1, color=TINTA2, lw=0.8, ls=':'); axs[1].grid(axis='x', visible=False)
    axs[1].set(title='Brecha SM-UMA acumulada a 2025', xlabel='Año de otorgamiento', ylabel='Crecimiento SM / crecimiento UMA')
    axs[2].plot(g.index, g.mas, marker='o', color=NARANJA, lw=1.8, label='Deben más de lo que recibieron')
    axs[2].plot(g.index, g.ven, marker='o', color=GRIS, lw=1.8, label='En cartera vencida')
    axs[2].set(title='Situación al 31-dic-2025 por año de otorgamiento', xlabel='Año de otorgamiento', ylabel='% de créditos activos', ylim=(0, 75))
    axs[2].legend(fontsize=8.5, loc='upper right')
    fig.suptitle('Desde 2017 el salario mínimo creció 3.5 veces y la UMA 1.5: la brecha es mayor en los créditos más antiguos', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.05)
    guardar(fig, 'F23_brecha_sm_uma', 'INEGI/CONASAMI (UMA y salario mínimo), Infonavit (UMI); base v5 s42, 43,218 créditos activos al 31-dic-2025')


def f_cartera():
    p = pd.read_parquet(RAIZ / 'datos_generados/v5_panel/s42/panel_mensual_infonavit_v5.parquet',
                        columns=['id_credito', 'anio', 'mes', 'regimen', 'unidad_vigente', 'mensualidades_vencidas', 'saldo_pesos', 'liquidado'])
    d = p[(p.mes == 12) & (p.liquidado == 0)]
    v = d.mensualidades_vencidas >= 3
    g = d.assign(v=v, sv=d.saldo_pesos * v, rea=d.saldo_pesos * (d.regimen == 'REA')).groupby('anio').agg(
        n=('id_credito', 'size'), saldo=('saldo_pesos', 'sum'), sv=('sv', 'sum'), rea=('rea', 'sum'), venc=('v', 'mean'))
    g['imor'] = g.sv / g.saldo * 100; g['rea_pct'] = g.rea / g.saldo * 100
    u = d.groupby(['anio', 'unidad_vigente']).size().unstack(fill_value=0)
    liq = p[p.liquidado == 1].groupby('id_credito').anio.min().value_counts().sort_index().cumsum()
    fig, axs = plt.subplots(2, 2, figsize=(11.5, 7), gridspec_kw={'hspace': 0.45, 'wspace': 0.28})
    a = axs[0, 0]; a.bar(g.index, g.n / 1000, color=AZUL, width=0.65, edgecolor='white', linewidth=2)
    for x, y, s in zip(g.index, g.n / 1000, g.saldo / 1e9): a.text(x, y + 0.6, f'${s:.1f} mmdp', ha='center', fontsize=7.5)
    a.set(title='Créditos vivos (miles) y saldo total', ylabel='Miles de créditos'); a.grid(axis='x', visible=False)
    a = axs[0, 1]
    a.plot(g.index, g.imor, marker='o', color=NARANJA, lw=1.8, label='IMOR (saldo vencido / saldo total)')
    a.plot(g.index, g.venc * 100, marker='o', color=GRIS, lw=1.8, label='Créditos con 3+ vencidas')
    a.set(title='Morosidad', ylabel='%', ylim=(0, 30)); a.legend(fontsize=8.5, loc='lower right')
    a = axs[1, 0]; a.plot(g.index, g.rea_pct, marker='o', color=AZUL, lw=1.8)
    for x, y in zip(g.index, g.rea_pct): a.text(x, y + 0.8, f'{y:.1f}', ha='center', fontsize=7.5)
    a.set(title='Saldo en créditos sin empleo formal (REA)', ylabel='% del saldo', ylim=(0, 32))
    a = axs[1, 1]
    for col, c, n in [('VSM (UMI)', NARANJA, 'En VSM'), ('Pesos creciente', GRIS, 'Pesos, mensualidad creciente'), ('Pesos fijo', AZUL, 'Pesos, pago fijo (incluye convertidos)')]:
        if col in u: a.plot(u.index, u[col] / 1000, marker='o', ms=3.5, color=c, lw=1.8, label=n)
    a.set(title='Créditos vivos por unidad', ylabel='Miles de créditos'); a.legend(fontsize=8, loc='upper left')
    fig.suptitle('La mora saltó con la pandemia (IMOR 0.8% en 2017, 22.3% en 2022) y no ha vuelto a bajar', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=0.99)
    guardar(fig, 'F24_comportamiento_cartera', 'Panel mensual de la base v5 s42, foto de diciembre de cada año; créditos vivos no liquidados')
    out = g[['n', 'saldo', 'imor', 'venc', 'rea_pct']].copy(); out['saldo'] = out.saldo / 1e6; out['venc'] *= 100
    print(out.round(1).to_string()); print(u.to_string()); print('liquidados acumulados', liq.to_dict())


def f_distribuciones(b):
    a = b[b.regimen_actual != 'Liquidado']
    cfg = [('edad_actual', 'Edad al 31-dic-2025', (18, 90), 1), ('salario_mensual_actual', 'Salario mensual (miles de pesos)', (0, 130), 1e3),
           ('pti_actual', 'Pago / ingreso (PTI)', (0, 0.6), 1), ('saldo_vs_monto', 'Saldo / monto prestado', (0, 2.5), 1)]
    fig, axs = plt.subplots(1, 4, figsize=(13, 3.4), gridspec_kw={'wspace': 0.35})
    for ax, (c, t, rg, k) in zip(axs, cfg):
        x = a[c] / k; ax.hist(x.clip(*rg), bins=40, range=rg, color=AZUL, alpha=0.85, edgecolor='white', linewidth=0.4)
        ax.axvline(x.median(), color=NARANJA, ls='--', lw=1.3); ax.set_title(t, fontsize=10)
        ax.text(0.97, 0.92, f'mediana {x.median():.2f}' if k == 1 and x.median() < 5 else f'mediana {x.median():.0f}', transform=ax.transAxes, ha='right', fontsize=8.5)
    axs[2].axvline(0.30, color=TINTA2, lw=0.8, ls=':'); axs[2].text(0.31, axs[2].get_ylim()[1] * 0.75, '30%', fontsize=8)
    axs[3].axvline(1, color=TINTA2, lw=0.8, ls=':'); axs[3].text(1.03, axs[3].get_ylim()[1] * 0.75, 'debe lo\nmismo que\nrecibió', fontsize=7.5)
    axs[0].set_ylabel('Créditos')
    fig.suptitle('El acreditado típico tiene 47 años y destina 14% de su salario a la mensualidad; la mayoría paga menos de 30%', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.07)
    guardar(fig, 'F25_eda_distribuciones', 'Base v5 s42 al 31-dic-2025; la línea naranja es la mediana')


def f_mora_por_variable(f):
    cfg = [('pti', 'Pago / ingreso (decil)'), ('ingreso_umas', 'Ingreso en UMA (decil)'), ('antiguedad', 'Antigüedad en años (decil)')]
    fig, axs = plt.subplots(1, 4, figsize=(13.5, 3.6), gridspec_kw={'wspace': 0.32}, sharey=True)
    base = f.vence_12m.mean() * 100
    for ax, (c, t) in zip(axs[:3], cfg):
        q = pd.qcut(f[c], 10, duplicates='drop'); g = f.groupby(q, observed=True).agg(x=(c, 'median'), y=('vence_12m', 'mean'))
        ax.plot(g.x, g.y * 100, marker='o', color=AZUL, lw=1.8, markeredgecolor='white'); ax.axhline(base, color=GRIS, ls=':', lw=1)
        ax.set(title=t, xlabel='Mediana del decil')
    cat = pd.cut(f.meses_rea_racha, [-1, 0, 3, 12, 1000], labels=['0', '1-3', '4-12', '13+'])
    g = f.groupby(cat, observed=True).vence_12m.mean() * 100
    axs[3].bar(range(4), g.values, color=[AZUL, NARANJA, NARANJA, NARANJA], width=0.6, edgecolor='white', linewidth=2)
    for i, v in enumerate(g.values): axs[3].text(i, v + 1.5, f'{v:.0f}%', ha='center', fontsize=8.5)
    axs[3].set_xticks(range(4), g.index); axs[3].set(title='Meses seguidos sin empleo formal', xlabel='Meses'); axs[3].grid(axis='x', visible=False)
    axs[0].set_ylabel('% que cae en mora en 12 meses'); axs[0].text(0.02, base + 1.5, f'promedio {base:.1f}%', transform=axs[0].get_yaxis_transform(), fontsize=8, color=TINTA2)
    fig.suptitle('La mora se dispara con los meses sin empleo formal; PTI, ingreso y antigüedad la mueven mucho menos', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.07)
    guardar(fig, 'F26_eda_mora_por_variable', 'Fotos anuales de la base v5 s42; la línea punteada es la mora promedio')


def f_correlacion(f):
    cols = {'edad': 'Edad', 'antiguedad': 'Antigüedad', 'pti': 'PTI', 'ingreso_umas': 'Ingreso (UMA)', 'meses_rea_racha': 'Meses sin empleo',
            'mensualidades_vencidas': 'Atrasos', 'tasa_interes_anual': 'Tasa', 'ltv_originacion': 'LTV al originar', 'vence_12m': 'Mora a 12 meses'}
    c = f[list(cols)].corr(method='spearman'); c.index = c.columns = list(cols.values())
    fig, ax = plt.subplots(figsize=(7.6, 6.2))
    im = ax.imshow(c.values, cmap='RdBu_r', vmin=-1, vmax=1)
    ax.set_xticks(range(len(c)), c.columns, rotation=45, ha='right'); ax.set_yticks(range(len(c)), c.index); ax.grid(False)
    for i in range(len(c)):
        for j in range(len(c)): ax.text(j, i, f'{c.values[i, j]:.2f}', ha='center', va='center', fontsize=7.5, color='white' if abs(c.values[i, j]) > 0.5 else TINTA)
    fig.colorbar(im, fraction=0.04, label='Correlación de Spearman')
    ax.set_title('Meses sin empleo y atrasos son lo más asociado con la mora', fontsize=11.5)
    guardar(fig, 'F27_eda_correlaciones', 'Fotos anuales de la base v5 s42 (141,640); correlación de rangos de Spearman', y=-0.2)
    print(c.round(2).to_string())


def f_grupos():
    A, te, y, s = _datos_prueba_v5()
    te = te.assign(y=y, s=s)
    te['edad_g'] = pd.cut(te.edad, [0, 29, 39, 49, 59, 200], labels=['<30', '30-39', '40-49', '50-59', '60+'])
    te['emp'] = te.situacion_laboral.replace({'Sin empleo formal (en prórroga)': 'En prórroga'})
    h = te.pivot_table(index='emp', columns='edad_g', values='y', aggfunc='mean', observed=True) * 100
    n = te.pivot_table(index='emp', columns='edad_g', values='y', aggfunc='size', observed=True)
    h = h.reindex(['Con empleo formal', 'En prórroga', 'Sin empleo formal']); n = n.reindex(h.index)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4), gridspec_kw={'wspace': 0.35, 'width_ratios': [1.3, 1]})
    im = a1.imshow(h.values, cmap='Oranges', vmin=0, vmax=100, aspect='auto')
    for i in range(h.shape[0]):
        for j in range(h.shape[1]): a1.text(j, i, f'{h.values[i, j]:.0f}%\nn={int(n.values[i, j]):,}', ha='center', va='center', fontsize=8, color='white' if h.values[i, j] > 55 else TINTA)
    a1.set_xticks(range(h.shape[1]), h.columns); a1.set_yticks(range(h.shape[0]), h.index); a1.grid(False); a1.set_xlabel('Edad')
    a1.set_title('Mora a 12 meses por empleo y edad')
    fig.suptitle('La situación laboral pesa más que la edad: sin empleo formal, la mora es de 76% a 79% a cualquier edad', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.06)
    order = np.argsort(-s); cum = np.cumsum(y[order]) / y.sum() * 100; x = np.arange(1, len(y) + 1) / len(y) * 100
    a2.plot(x, cum, color=AZUL, lw=2, label='Modelo oficial'); a2.plot([0, 100], [0, 100], color=GRIS, ls='--', lw=1, label='Al azar')
    for k in (10, 20, 30):
        v = cum[int(len(y) * k / 100) - 1]; a2.scatter([k], [v], color=NARANJA, s=30, zorder=5); a2.text(k + 2, v - 6, f'{k}% → {v:.0f}%', fontsize=8.5)
    a2.set(xlabel='% de la cartera contactada (de mayor a menor riesgo)', ylabel='% de las moras capturadas', title='Concentración del riesgo (curva de ganancia)')
    a2.legend(fontsize=8.5, loc='lower right')
    guardar(fig, 'F28_grupos_de_riesgo', f'Prueba 2022-2024 de la base v5 s42 ({len(y):,} fotos); modelo oficial E037')
    print(h.round(1).to_string()); print({k: round(float(cum[int(len(y) * k / 100) - 1]), 1) for k in (10, 20, 30, 50)})


if __name__ == '__main__':
    b, f = cargar(); indicadores(b); f_brecha(b); f_cartera(); f_distribuciones(b); f_mora_por_variable(f); f_correlacion(f); f_grupos()
