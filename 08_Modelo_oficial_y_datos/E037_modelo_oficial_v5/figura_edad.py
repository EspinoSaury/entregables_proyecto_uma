# Figura E037: mora observada vs predicha por edad (prueba 2022-2024, v5 s42). Se omite 70+ (11 fotos).
from pathlib import Path
import pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
D = Path(__file__).resolve().parents[2] / 'resultados/E037_oficial_v5/s42'
R = pd.read_csv(D / 'calibracion_por_edad.csv'); R = R[R.edad != '70+']
AZUL, NARANJA, TXT, TXT2, GRID, SUP = '#2a78d6', '#eb6834', '#0b0b0b', '#52514e', '#e4e3df', '#fcfcfb'
fig, a = plt.subplots(figsize=(10, 4.6), facecolor=SUP); x = range(len(R))
a.bar(x, R.observada, color='#d6d5d0', width=0.7, label='Mora observada (datos de prueba)', zorder=1)
a.plot(x, R.pred_A, color=AZUL, lw=2, marker='o', ms=6, label='A. Logística lineal (oficial)', zorder=3)
a.plot(x, R.pred_B, color=NARANJA, lw=2, marker='o', ms=6, label='B. Logística con curvas', zorder=3)
for i, (o, n) in enumerate(zip(R.observada, R.fotos)): a.text(i, 1, f'{n:,}\nfotos', ha='center', va='bottom', fontsize=7, color=TXT2)
a.set_xticks(list(x), R.edad, color=TXT2); a.set_xlabel('Edad', color=TXT2); a.set_ylabel('% que cae en mora en 12 meses', color=TXT2)
a.set_facecolor(SUP); a.grid(axis='y', color=GRID, lw=0.8, zorder=0); a.tick_params(colors=TXT2)
for s in ['top', 'right']: a.spines[s].set_visible(False)
for s in ['left', 'bottom']: a.spines[s].set_color(GRID)
a.legend(frameon=False, fontsize=9, labelcolor=TXT, loc='upper left')
a.set_title('Mora observada y predicha por edad · base v5, prueba 2022-2024\nError promedio: lineal 1.1 puntos, con curvas 0.4 puntos',
            color=TXT, fontsize=12, loc='left')
fig.tight_layout(); fig.savefig(D / 'fig_mora_por_edad.png', dpi=200)
