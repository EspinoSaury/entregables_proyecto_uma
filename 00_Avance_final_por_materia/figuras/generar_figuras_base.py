# Figuras de cómo se construyó la base sintética v5 (E034). Uso: python figuras/generar_figuras_base.py
import numpy as np, pandas as pd
from scipy import stats
import matplotlib.pyplot as plt
from generar_figuras import RAIZ, R, guardar, AZUL, NARANJA, AQUA, GRIS, GRIS_CLARO, TINTA, TINTA2

B = RAIZ / 'datos_generados/v5/s42'
RANGOS = ['2.6 o menos', '2.61 a 4.00', '4.01 a 6.00', '6.01 a 9.00', '9.01 a 12.00', 'Más de 12']
BORDES = [(1.0, 2.6), (2.6, 4.0), (4.0, 6.0), (6.0, 9.0), (9.0, 12.0), (12.0, np.inf)]


def base():
    return pd.read_csv(B / 'base_sintetica_infonavit_cdmx_2017_2025_v5.csv', encoding='utf-8-sig', low_memory=False)


def f_lognormal(b):
    # Conteos reales del SNIIV por rango de ingreso (cada crédito conserva el rango de su fila real)
    conteo = b.ingreso_rango_sniiv.value_counts().reindex(RANGOS).values
    mu, sig = 2.7450906714203995, 0.9654924480029978          # ajuste por máxima verosimilitud (resultados/E034_v5)
    pr = np.array([stats.lognorm.cdf(h, sig, scale=np.exp(mu)) - stats.lognorm.cdf(l, sig, scale=np.exp(mu)) for l, h in BORDES])
    pr = pr / pr.sum()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 4.1), gridspec_kw={'wspace': 0.3, 'width_ratios': [1.2, 1]})
    x = np.arange(6); w = 0.38
    a1.bar(x - w / 2, conteo / conteo.sum() * 100, w, color=GRIS, label='SNIIV real (45,000 créditos)', edgecolor='white', linewidth=2)
    a1.bar(x + w / 2, pr * 100, w, color=AZUL, label='Lognormal ajustada', edgecolor='white', linewidth=2)
    for xi, (r, p) in enumerate(zip(conteo / conteo.sum() * 100, pr * 100)):
        a1.text(xi - w / 2, r + 1, f'{r:.1f}', ha='center', fontsize=8); a1.text(xi + w / 2, p + 1, f'{p:.1f}', ha='center', fontsize=8)
    a1.set_xticks(x, ['≤2.6', '2.6–4', '4–6', '6–9', '9–12', '>12']); a1.set_xlabel('Ingreso mensual en UMA (rangos del SNIIV)')
    a1.set_ylabel('% de créditos'); a1.legend(fontsize=8.5); a1.grid(axis='x', visible=False)
    a1.set_title('Rangos del SNIIV contra la lognormal')
    fig.suptitle('El SNIIV solo da rangos de ingreso; la lognormal los reproduce con un error máximo de 1.3 puntos', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.04)
    s = b.salario_uma_originacion.clip(upper=40)
    a2.hist(s, bins=60, color=AZUL, alpha=0.85, edgecolor='white', linewidth=0.5)
    a2.axvline(np.exp(mu), color=NARANJA, lw=1.5, ls='--'); a2.text(np.exp(mu) + 0.5, a2.get_ylim()[1] * 0.9, f'mediana {np.exp(mu):.1f} UMA', fontsize=8.5)
    a2.set(xlabel='Ingreso al originar (UMA mensuales)', ylabel='Créditos', title='Ingreso exacto sorteado dentro de cada rango real')
    guardar(fig, 'F19_ingreso_lognormal_sniiv', 'Base v5 s42; μ = 2.745, σ = 0.965 estimados por máxima verosimilitud con datos agrupados (generador, celda 4)')


def f_enoe():
    t = pd.read_csv(R / 'E026_enoe_transiciones/transiciones_enoe.csv')
    ed = t[t.grupo.str.startswith('Nacional edad')]
    et = ed.grupo.str.replace('Nacional edad ', '', regex=False)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 3.9), gridspec_kw={'wspace': 0.3})
    x = np.arange(len(ed))
    bs = a1.bar(x, ed.perdida_anual * 100, color=AZUL, width=0.6, edgecolor='white', linewidth=2)
    for b_, n in zip(bs, ed.n_perdida): a1.text(b_.get_x() + b_.get_width() / 2, b_.get_height() + 1, f'{b_.get_height():.1f}%\nn={n:,}', ha='center', fontsize=8)
    a1.set_xticks(x, et); a1.set_ylim(0, 65); a1.set_xlabel('Edad'); a1.set_ylabel('% anual'); a1.grid(axis='x', visible=False)
    a1.set_title('Pérdida del empleo formal por edad')
    ig = t[t.grupo.str.startswith('Nacional ingreso')]
    x2 = np.arange(len(ig))
    a2.bar(x2 - 0.2, ig.perdida_anual * 100, 0.38, color=AZUL, label='Pierde el empleo formal', edgecolor='white', linewidth=2)
    a2.bar(x2 + 0.2, ig.regreso_anual * 100, 0.38, color=AQUA, label='Regresa al empleo formal', edgecolor='white', linewidth=2)
    a2.set_xticks(x2, ig.grupo.str.replace('Nacional ingreso ', '', regex=False)); a2.set_xlabel('Ingreso'); a2.set_ylabel('% anual')
    a2.legend(fontsize=8.5, loc='upper left'); a2.grid(axis='x', visible=False); a2.set_ylim(0, 100); a2.set_title('Pérdida y regreso por ingreso')
    fig.suptitle('Las transiciones de empleo salen de microdatos reales de la ENOE (INEGI, 2023T4–2024T4)', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.04)
    guardar(fig, 'F20_transiciones_enoe', 'E026, resultados/E026_enoe_transiciones/transiciones_enoe.csv; tasa anual = 1 − (1 − tasa trimestral)^4')


def f_calibracion():
    c = pd.read_csv(R / 'E034_v5/calibracion_corridas.csv')
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.8), gridspec_kw={'wspace': 0.35})
    casos = [('stayer_frac', 'saldo_rea', 26.7, 'Fracción stayer', 'REA en saldo (%)', (c.p_paga_rea_base == 0.559) & (c.p_ponerse_roa == 0.1562), 0.3859),
             ('p_paga_rea_base', 'mora_rea_saldo', 64.95, 'Prob. base de pagar sin empleo', 'Mora en saldo REA (%)', (c.stayer_frac.round(4) == 0.3859) & (c.p_ponerse_roa == 0.1562), 0.5703),
             ('p_ponerse_roa', 'mora_roa_saldo', 5.27, 'Prob. mensual de ponerse al corriente', 'Mora en saldo ROA (%)', (c.stayer_frac == 0.386) & (c.p_paga_rea_base == 0.559), 0.1562)]
    for ax, (px, my, meta, xl, yl, m, elegido) in zip(axs, casos):
        g = c[m].drop_duplicates(px).sort_values(px)
        ax.plot(g[px], g[my], marker='o', color=AZUL, lw=1.6, markeredgecolor='white')
        ax.axhline(meta, color=NARANJA, ls='--', lw=1.2); ax.text(g[px].min(), meta, f' meta real {meta}', va='bottom', fontsize=8.5, color=TINTA)
        ax.axvline(elegido, color=GRIS, lw=1, ls=':'); ax.set(xlabel=xl, ylabel=yl)
        ax.set_title(f'elegido: {elegido:.3f}', fontsize=10)
    fig.suptitle('Cada parámetro sin fuente tiene un solo valor que reproduce la cifra real del Infonavit', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.06)
    guardar(fig, 'F21_calibracion_parametros', f'E034, {len(c)} corridas completas del generador (fase 2) más 24 de la fase 1; resultados/E034_v5/calibracion_corridas*.csv')


def f_trayectorias():
    p = pd.read_parquet(RAIZ / 'datos_generados/v5_panel/s42/panel_mensual_infonavit_v5.parquet',
                        columns=['id_credito', 'periodo', 'regimen', 'mensualidades_vencidas', 'saldo_pesos', 'anio'])
    g = p.groupby('id_credito').agg(n=('periodo', 'size'), rea=('regimen', lambda s: (s == 'REA').sum()),
                                    pr=('regimen', lambda s: (s == 'Prórroga').sum()), maxv=('mensualidades_vencidas', 'max'),
                                    finv=('mensualidades_vencidas', 'last'))
    g = g[g.n >= 90]
    ids = [g[(g.rea == 0) & (g.pr == 0) & (g.maxv == 0)].index[0],
           g[(g.rea.between(6, 18)) & (g.finv == 0) & (g.maxv.between(2, 5))].index[0],
           g[(g.rea >= 40) & (g.finv >= 10)].index[0]]
    tit = ['Siempre con empleo formal: paga cada mes', 'Pierde el empleo, se atrasa y se recupera', 'Pierde el empleo y no regresa (stayer): cae en cartera vencida']
    fig, axs = plt.subplots(3, 1, figsize=(10.5, 7.2), sharex=True, gridspec_kw={'hspace': 0.45})
    for ax, i, t in zip(axs, ids, tit):
        d = p[p.id_credito == i].reset_index(drop=True); x = pd.PeriodIndex(d.periodo, freq='M').to_timestamp()
        for reg, col in [('REA', '#fbe3d6'), ('Prórroga', '#e3eefb')]:
            m = (d.regimen == reg).values
            ax.fill_between(x, 0, 1, where=m, transform=ax.get_xaxis_transform(), color=col, step='post', linewidth=0)
        ax.step(x, d.mensualidades_vencidas, where='post', color=NARANJA, lw=1.6)
        ax.axhline(3, color=TINTA2, lw=0.8, ls=':'); ax.text(x[0], 3.2, 'cartera vencida (3+)', fontsize=7.5, color=TINTA2)
        ax.set_ylabel('Mensualidades\nvencidas', fontsize=8.5); ax.set_title(f'{t}  ({i})', fontsize=10); ax.set_ylim(0, max(4, d.mensualidades_vencidas.max() * 1.15))
    from matplotlib.patches import Patch
    axs[0].legend(handles=[Patch(color='#fbe3d6', label='Sin empleo formal (REA)'), Patch(color='#e3eefb', label='Prórroga'),
                           plt.Line2D([], [], color=NARANJA, label='Mensualidades vencidas')], fontsize=8, loc='upper right', ncol=3)
    fig.suptitle('Tres créditos de la base, mes a mes: el atraso nace de perder el empleo formal', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=0.99)
    guardar(fig, 'F22_trayectorias_credito', 'Panel mensual de la base v5 (2,340,794 meses-crédito), datos_generados/v5_panel/s42')


if __name__ == '__main__':
    b = base(); f_lognormal(b); f_enoe(); f_calibracion(); f_trayectorias()
