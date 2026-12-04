# Figura de E037: efecto de la edad y de los meses sin empleo sobre el riesgo (razón de momios frente al caso promedio),
# logística lineal (A) contra logística con curvas (B), base v5 s42. Lee resultados/E037_oficial_v5/s42/curvas_efecto.csv.
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.ticker
RAIZ = Path(__file__).resolve().parents[2]; D = RAIZ / 'resultados/E037_oficial_v5/s42'
C = pd.read_csv(D / 'curvas_efecto.csv')
AZUL, NARANJA, TXT, TXT2, GRID = '#2a78d6', '#eb6834', '#0b0b0b', '#52514e', '#e4e3df'
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), facecolor='#fcfcfb')
for a, (var, tit, xl) in zip(ax, [('edad', 'Edad', 'Edad (años)'), ('meses_rea_racha', 'Meses seguidos sin empleo formal', 'Meses')]):
    d = C[C.variable == var]
    a.plot(d.valor, np.exp(d.efecto_logit_A), color=AZUL, lw=2, label='A. Logística lineal (oficial)')
    a.plot(d.valor, np.exp(d.efecto_logit_B), color=NARANJA, lw=2, label='B. Logística con curvas')
    a.axhline(1, color=TXT2, lw=1, ls=(0, (3, 3)))
    a.set_yscale('log'); a.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f'{v:g}×')); a.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter()); a.set_yticks([0.5, 0.75, 1, 1.5, 2, 3, 5, 10]); a.set_title(tit, color=TXT, fontsize=12, loc='left'); a.set_xlabel(xl, color=TXT2)
    a.set_facecolor('#fcfcfb'); a.grid(axis='y', color=GRID, lw=0.8); a.tick_params(colors=TXT2)
    for s in ['top', 'right']: a.spines[s].set_visible(False)
    for s in ['left', 'bottom']: a.spines[s].set_color(GRID)
ax[0].set_ylabel('Riesgo relativo al caso promedio\n(razón de momios, escala log)', color=TXT2)
ax[0].legend(frameon=False, fontsize=9, labelcolor=TXT, loc='upper center')
fig.suptitle('E037 · Efecto de la edad y del desempleo sobre el riesgo de mora (base v5)', color=TXT, fontsize=13, x=0.01, ha='left')
fig.tight_layout(); fig.savefig(D / 'fig_curvas_efecto.png', dpi=200)
print(C[C.variable == 'edad'].iloc[[0, 10, 20, 30, 40, 45, 50, 60]][['valor', 'razon_momios_B', 'efecto_logit_A']].assign(rm_A=lambda x: np.exp(x.efecto_logit_A)).round(2).to_string(index=False))
