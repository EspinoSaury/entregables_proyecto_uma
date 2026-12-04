# EDA complementario (base v5, semilla 42): cajas y violines, dispersión monto-saldo y PCA.
# Uso: python figuras/generar_figuras_eda_extra.py   -> genera F29, F30 y F31
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from generar_figuras import guardar, AZUL, NARANJA, GRIS, TINTA2
from generar_figuras_diagnostico import cargar

ESQ = {'NECP pesos fijo': 'Pesos, pago fijo (NECP)', 'Pesos pre-NECP creciente': 'Pesos, mensualidad creciente', 'VSM (UMI)': 'VSM'}
ESTADO = [(0, 'Vigente', AZUL), (1, 'Vencido (90+ días)', NARANJA)]


def activos(b):
    a = b[b.regimen_actual != 'Liquidado'].copy()
    a['esquema'] = a.esquema_credito.map(ESQ)
    a['antiguedad'] = a.antiguedad_credito_meses / 12
    a['ingreso_umas'] = a.salario_mensual_actual / (113.14 * 30.4)
    return a


def f_cajas(a):
    fig, axs = plt.subplots(1, 3, figsize=(14, 4.3), gridspec_kw={'wspace': 0.32, 'width_ratios': [1.25, 1, 1]})
    # (a) caja: saldo / monto por esquema y estado
    orden = list(ESQ.values()); pos = np.arange(3)
    for k, (v, n, c) in enumerate(ESTADO):
        datos = [a.loc[(a.esquema == e) & (a.cartera_vencida == v), 'saldo_vs_monto'].clip(0, 3) for e in orden]
        bp = axs[0].boxplot(datos, positions=pos + (k - 0.5) * 0.36, widths=0.3, patch_artist=True, showfliers=False,
                            medianprops=dict(color='white', lw=1.6), whiskerprops=dict(color=c), capprops=dict(color=c))
        for p in bp['boxes']: p.set(facecolor=c, edgecolor=c)
        axs[0].plot([], [], 's', color=c, label=n)
    axs[0].axhline(1, color=TINTA2, ls=':', lw=0.9, label='Debe lo mismo que recibió')
    axs[0].set_xticks(pos, ['Pago fijo\n(NECP)', 'Mensualidad\ncreciente', 'VSM']); axs[0].grid(axis='x', visible=False)
    axs[0].set(title='Saldo / monto por esquema', ylabel='Saldo actual / monto prestado'); axs[0].legend(fontsize=8, loc='upper left', bbox_to_anchor=(0, 0.93))
    # (b) violín: PTI vigente vs vencido
    for k, (v, n, c) in enumerate(ESTADO):
        x = a.loc[a.cartera_vencida == v, 'pti_actual'].clip(0, 0.6)
        vp = axs[1].violinplot(x, positions=[k], widths=0.75, showmedians=False, showextrema=False)
        for body in vp['bodies']: body.set(facecolor=c, edgecolor=c, alpha=0.55)
        q1, me, q3 = x.quantile([.25, .5, .75])
        axs[1].vlines(k, q1, q3, color=c, lw=5); axs[1].scatter(k, me, color='white', s=18, zorder=3)
        axs[1].text(k + 0.42, me, f'mediana\n{me:.1%}', fontsize=8, va='center')
    axs[1].set_xticks([0, 1], ['Vigente', 'Vencido']); axs[1].set_xlim(-0.6, 1.9); axs[1].grid(axis='x', visible=False)
    axs[1].set(title='PTI por estado del crédito', ylabel='Mensualidad / salario')
    # (c) caja: veces pagado por año de otorgamiento
    anios = list(range(2017, 2026))
    datos = [a.loc[a.anio_originacion == t, 'veces_pagado_vs_monto'] for t in anios]
    bp = axs[2].boxplot(datos, widths=0.6, patch_artist=True, showfliers=False, medianprops=dict(color='white', lw=1.4))
    for p in bp['boxes']: p.set(facecolor=AZUL, edgecolor=AZUL)
    axs[2].set_xticks(range(1, 10), [str(t)[2:] for t in anios]); axs[2].grid(axis='x', visible=False)
    axs[2].set(title='Veces pagado por año', ylabel='Total pagado / monto prestado', xlabel='Año de otorgamiento (20xx)')
    fig.suptitle('Cajas y violín: la diferencia entre vigentes y vencidos está en el saldo, no en la carga de pago', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.06)
    guardar(fig, 'F29_eda_cajas_violin', 'Base v5 s42, 43,218 créditos activos al 31-dic-2025; cajas = cuartiles, bigotes = 1.5 RIC, sin valores atípicos')
    print(a.groupby(['esquema', 'cartera_vencida']).saldo_vs_monto.median().round(2).to_string())
    print(a.groupby('cartera_vencida').pti_actual.median().round(4).to_string())
    print(a.groupby('anio_originacion').veces_pagado_vs_monto.median().round(2).to_string())


def f_dispersion(a):
    m = a.sample(9000, random_state=42)
    fig, axs = plt.subplots(1, 3, figsize=(13.5, 4.4), sharex=True, sharey=True, gridspec_kw={'wspace': 0.08})
    for ax, e in zip(axs, ESQ.values()):
        d = m[m.esquema == e]
        for v, n, c in ESTADO:
            x = d[d.cartera_vencida == v]
            ax.scatter(x.monto_credito / 1e3, x.saldo_actual / 1e3, s=7, alpha=0.55, color=c, lw=0, label=n)
        ax.plot([0, 2600], [0, 2600], color=TINTA2, ls='--', lw=1)
        t = a[a.esquema == e]
        ax.set_title(f'{e}\n{(t.saldo_vs_monto > 1).mean():.0%} debe más de lo que recibió', fontsize=10)
        ax.set_xlim(0, 2600); ax.set_ylim(0, 2600); ax.set_xlabel('Monto prestado (miles de pesos)')
    axs[0].set_ylabel('Saldo actual (miles de pesos)'); axs[0].text(120, 2350, 'arriba de la línea:\ndebe más de lo que recibió', fontsize=8, color=TINTA2, va='top')
    leg = axs[2].legend(fontsize=8.5, loc='lower right', markerscale=2.5)
    for h in leg.legend_handles: h.set_alpha(1)
    fig.suptitle('Monto prestado contra saldo actual: los créditos que crecen están en los esquemas anteriores al NECP', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.07)
    guardar(fig, 'F30_eda_dispersion_monto_saldo', 'Base v5 s42; muestra aleatoria de 9,000 de los 43,218 créditos activos; los porcentajes usan todos los activos')


def f_pca(a):
    cols = {'edad_actual': 'Edad', 'antiguedad': 'Antigüedad', 'ingreso_umas': 'Ingreso (UMA)', 'pti_actual': 'PTI', 'tasa_actual': 'Tasa',
            'ltv_originacion': 'LTV al originar', 'meses_en_rea_racha_actual': 'Meses sin empleo', 'saldo_vs_monto': 'Saldo / monto'}
    X = StandardScaler().fit_transform(a[list(cols)].astype(float))
    pca = PCA(n_components=2, random_state=42).fit(X); Z = pca.transform(X); ev = pca.explained_variance_ratio_
    idx = np.random.default_rng(42).choice(len(a), 9000, replace=False); v = a.cartera_vencida.values
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5), gridspec_kw={'wspace': 0.25, 'width_ratios': [1.35, 1]})
    for val, n, c in ESTADO:
        s = idx[v[idx] == val]; a1.scatter(Z[s, 0], Z[s, 1], s=7, alpha=0.5, color=c, lw=0, label=n)
    leg = a1.legend(fontsize=8.5, markerscale=2.5, loc='upper right')
    for h in leg.legend_handles: h.set_alpha(1)
    a1.set(xlabel=f'Componente 1 ({ev[0]:.0%} de la varianza)', ylabel=f'Componente 2 ({ev[1]:.0%} de la varianza)', title='Créditos activos proyectados en dos componentes')
    L = pca.components_.T
    for (nombre), (x, y) in zip(cols.values(), L):
        a2.annotate('', xy=(x, y), xytext=(0, 0), arrowprops=dict(arrowstyle='->', color=AZUL, lw=1.4))
        dx, dy = {'Tasa': (0.02, -0.09), 'Antigüedad': (0.0, 0.07), 'LTV al originar': (-0.12, 0.0), 'Edad': (0.08, -0.06)}.get(nombre, (0, 0))
        a2.text(x * 1.15 + dx, y * 1.15 + dy, nombre, fontsize=8.5, ha='center', va='center')
    a2.add_patch(plt.Circle((0, 0), 1, fill=False, color=GRIS, ls=':')); a2.axhline(0, color=GRIS, lw=0.6); a2.axvline(0, color=GRIS, lw=0.6)
    a2.set(xlim=(-1.05, 1.05), ylim=(-1.05, 1.05), aspect='equal', xlabel='Peso en el componente 1', ylabel='Peso en el componente 2', title='Peso de cada variable (cargas)')
    a2.grid(False)
    fig.suptitle('PCA: los vencidos se cargan hacia la derecha del componente 1 (antigüedad, tasa y meses sin empleo)', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.03)
    guardar(fig, 'F31_eda_pca', f'Base v5 s42, 43,218 créditos activos, 8 variables estandarizadas; se grafica una muestra de 9,000 puntos')
    print('varianza', ev.round(3), 'acum', ev.sum().round(3))
    print(pd.DataFrame(L, index=cols.values(), columns=['CP1', 'CP2']).round(2).to_string())
    print('media CP1 vigente/vencido', Z[v == 0, 0].mean().round(2), Z[v == 1, 0].mean().round(2))


if __name__ == '__main__':
    b, _ = cargar(); a = activos(b); f_cajas(a); f_dispersion(a); f_pca(a)
