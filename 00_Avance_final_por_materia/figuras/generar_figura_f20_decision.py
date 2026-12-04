# F20 rehecha (27-nov): cada panel apoya una decisión. Datos: E026 (pérdida por edad) y E048 (destino tras perder el empleo formal).
import json, numpy as np, pandas as pd, matplotlib.pyplot as plt
from generar_figuras import R, guardar, AZUL, NARANJA, AQUA, GRIS, GRIS_CLARO, TINTA, TINTA2
d = pd.read_csv(R / 'E048_destino_tras_perder_empleo/destino.csv'); d = d[d.grupo == 'Perfil acreditado 30-59']
t = pd.read_csv(R / 'E026_enoe_transiciones/transiciones_enoe.csv')
EST = [('Volvió al empleo formal', AZUL, 'Volvió al empleo formal'),
       ('Trabaja sin IMSS (informal)', NARANJA, 'Trabaja sin IMSS'),
       ('Busca trabajo (desocupado)', GRIS, 'Busca trabajo'),
       ('No busca trabajo (fuera de la fuerza laboral)', GRIS_CLARO, 'No busca trabajo')]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.2), gridspec_kw={'wspace': 0.32, 'width_ratios': [1.45, 1]})
momentos = [('3er trimestre', 'Nueve meses después'), ('1er trimestre sin IMSS', 'Primeros tres meses')]
for y, (m, lab) in enumerate(momentos):
    x0 = 0; n = int(d[d.momento == m].n.iloc[0])
    for est, col, corto in EST:
        r = d[(d.momento == m) & (d.estado == est)]
        v = float(r.pct.iloc[0]) if len(r) else 0.0
        if v == 0: continue
        a1.barh(y, v, left=x0, color=col, height=0.55, edgecolor='white', linewidth=2)
        if v >= 6: a1.text(x0 + v / 2, y, f'{v:.0f}%', ha='center', va='center', fontsize=10, color='white' if col in (AZUL, NARANJA) else TINTA, fontweight='bold')
        x0 += v
    a1.text(101, y, f'n={n}', va='center', fontsize=8, color=TINTA2)
a1.set_yticks([0, 1], [l for _, l in momentos]); a1.set_xlim(0, 108); a1.set_xticks([0, 25, 50, 75, 100], ['0', '25', '50', '75', '100%'])
a1.grid(axis='y', visible=False); a1.spines['left'].set_visible(False)
a1.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for _, c, _ in EST], labels=[c for *_, c in EST], ncol=4, fontsize=8.5, loc='lower left', bbox_to_anchor=(0, 1.0))
a1.set_title('Qué hace quien pierde el empleo formal (30 a 59 años)', pad=26)
a1.text(0, -0.48, 'A los nueve meses trabajan 78 de cada 100 (41 + 38), pero 38 ya sin descuento por nómina', fontsize=8.5, color=TINTA, va='top')
a1.set_ylim(-0.75, 1.45)
ed = t[t.grupo.str.startswith('Nacional edad')]; et = ed.grupo.str.replace('Nacional edad ', '', regex=False).tolist()
cols = [NARANJA if e == '60-66' else GRIS for e in et]
b = a2.bar(range(len(ed)), ed.perdida_anual * 100, color=cols, width=0.6, edgecolor='white', linewidth=2)
for bb, v in zip(b, ed.perdida_anual * 100): a2.text(bb.get_x() + bb.get_width() / 2, v + 1.2, f'{v:.0f}%', ha='center', fontsize=9)
a2.set_xticks(range(len(ed)), et); a2.set_xlabel('Edad'); a2.set_ylabel('% que lo pierde en un año'); a2.set_ylim(0, 62); a2.grid(axis='x', visible=False)
a2.set_title('De 60 años o más, perder el empleo formal es\ntres veces más probable que de 30 a 59', pad=8)
fig.suptitle('Quien pierde el empleo formal casi siempre sigue trabajando, pero el Infonavit ya no le cobra por nómina', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.13)
fig.text(0.0, 1.035, 'Decisión: cobrarle directo con un pago según su ingreso real (no según su último salario formal) y dar prioridad a quien tiene 60 años o más.', fontsize=9.5, color=TINTA2, ha='left')
guardar(fig, 'F20_transiciones_enoe', 'ENOE (INEGI) 2023-T4 a 2024-T4, panel de personas; E048 (destino, cambios persistentes) y E026 (pérdida anual). Trabaja sin IMSS = ocupado sin acceso al IMSS por su trabajo.', y=-0.06)
