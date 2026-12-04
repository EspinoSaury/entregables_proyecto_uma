# Figuras complementarias del documento final (F32-F41).
# Uso: python figuras/generar_figuras_complemento.py
# Las cifras salen de los archivos de resultados del repositorio; donde se indica, se copian de los informes
# (informe técnico de HPC, E020, E022, E032, E033), porque esos informes no guardaron una tabla en CSV.
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from generar_figuras import RAIZ, R, guardar, AZUL, NARANJA, AQUA, GRIS, GRIS_CLARO, TINTA, TINTA2

def f_matriz():
    import importlib.util, io, contextlib
    spec = importlib.util.spec_from_file_location('md', RAIZ / 'entregables/matriz_herramientas/matriz_decision.py')
    src = open(spec.origin, encoding='utf-8').read().split('for k,(cr,w,ops) in D.items():')[0]
    ns = {}; exec(src, ns); D = ns['D']
    adoptada = {'D1 Modelo de riesgo': 'Regresión logística calibrada', 'D2 Voz a texto': 'Whisper small local (CPU o GPU)',
                'D3 Comprensión del mensaje': 'Solo reglas de PLN', 'D4 Texto a voz': 'gTTS (servicio de Google)',
                'D5 Interfaz y tablero': 'Streamlit'}
    fig, axs = plt.subplots(5, 1, figsize=(10.5, 11), gridspec_kw={'hspace': 0.75})
    for ax, (k, (cr, w, ops)) in zip(axs, D.items()):
        nombres = list(ops); ctx = [sum(a * b for a, b in zip(w, s)) for s in ops.values()]
        eq = [np.mean(s) for s in ops.values()]
        orden = np.argsort(ctx); y = np.arange(len(nombres))
        cols = [NARANJA if nombres[i] == adoptada[k] else (AZUL if ctx[i] == max(ctx) else GRIS) for i in orden]
        ax.barh(y, [ctx[i] for i in orden], color=cols, height=0.62, edgecolor='white')
        ax.scatter([eq[i] for i in orden], y, marker='|', s=180, color=TINTA, zorder=3)
        for yy, i in zip(y, orden): ax.text(ctx[i] + 0.04, yy, f'{ctx[i]:.2f}', va='center', fontsize=8)
        ax.set_yticks(y, [nombres[i] for i in orden], fontsize=8.5); ax.set_xlim(2.5, 5.3); ax.grid(axis='y', visible=False)
        ax.set_title(f'{k}  ·  pesos: ' + ', '.join(f'{c} {p:.0%}' for c, p in zip(cr, w)), fontsize=8.5, loc='left')
    from matplotlib.patches import Patch
    axs[0].legend(handles=[Patch(color=AZUL, label='Gana la matriz'), Patch(color=NARANJA, label='Adoptada (si es distinta, ver texto)'),
                           Patch(color=GRIS, label='Otra opción'), plt.Line2D([], [], marker='|', ls='', color=TINTA, markersize=12, label='Puntaje con pesos iguales')],
                  fontsize=8, loc='lower left', ncol=4, bbox_to_anchor=(0, 1.32), frameon=False)
    axs[-1].set_xlabel('Puntaje ponderado (1 a 5)')
    fig.suptitle('La matriz y la decisión final coinciden en 2 de 5 casos; en los otros 3 una medición posterior cambió la elección', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=0.965)
    guardar(fig, 'F32_matriz_decision_herramientas', 'entregables/matriz_herramientas/matriz_decision.py; calificación de 1 a 5 por criterio', y=0.06)

def f_hpc():
    # Cifras del informe técnico de HPC (laptop i7-13620H, 16 hilos)
    pr = ['Bootstrap\ningenuo', 'Bootstrap\ncon memmap', 'Puntuar\nscikit-learn', 'Puntuar\nnúcleo NumPy']
    S = [0.29, 1.21, 4.92, 1.88]; E = [0.05, 0.15, 0.62, 0.23]
    fig, axs = plt.subplots(1, 3, figsize=(14, 4), gridspec_kw={'wspace': 0.38})
    a = axs[0]; b = a.bar(range(4), S, color=[GRIS, AZUL, AZUL, AZUL], width=0.6, edgecolor='white')
    a.axhline(1, color=TINTA2, ls=':', lw=1); a.text(3.4, 1.08, 'sin ganancia', fontsize=7.5, ha='right', color=TINTA2)
    for i, v in enumerate(S): a.text(i, v + 0.1, f'{v:.2f}×', ha='center', fontsize=8.5)
    a.set_xticks(range(4), pr, fontsize=8); a.set(title='Speedup (mejor número de procesos)', ylabel='S = T(1) / T(P)'); a.grid(axis='x', visible=False)
    a = axs[1]; a.bar(range(4), E, color=[GRIS, AZUL, AZUL, AZUL], width=0.6, edgecolor='white')
    for i, v in enumerate(E): a.text(i, v + 0.015, f'{v:.2f}', ha='center', fontsize=8.5)
    a.set_xticks(range(4), pr, fontsize=8); a.set(title='Eficiencia E = S / P', ylim=(0, 1)); a.grid(axis='x', visible=False)
    a = axs[2]; nodos = [1, 2, 4, 8]; minutos = [13.2, 6.6, 3.3, 1.7]; total = [4.48, 2.28, 1.18, 0.63]
    a.plot(nodos, minutos, marker='o', color=AZUL, lw=1.8, label='Minutos por corrida')
    a2 = a.twinx(); a2.plot(nodos, [0.08] * 4, marker='s', color=GRIS, lw=1.5, ls='--', label='Dólares de cómputo')
    a2.plot(nodos, total, marker='o', color=NARANJA, lw=1.8, label='Dólares totales (con espera)')
    a.set(title='1,000 escenarios en la nube (scale-out)', xlabel='Nodos de 8 vCPU', ylabel='Minutos'); a.set_xticks(nodos)
    a2.set_ylabel('Dólares'); a2.grid(False); a2.spines['right'].set_visible(True)
    h1, l1 = a.get_legend_handles_labels(); h2, l2 = a2.get_legend_handles_labels(); a.legend(h1 + h2, l1 + l2, fontsize=7.5, loc='upper right')
    fig.suptitle('Paralelizar ayuda poco cuando el cálculo ya es rápido; escalar a más nodos solo reduce la espera', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.06)
    guardar(fig, 'F33_hpc_speedup_costo', 'Informe técnico de HPC (entregables/HPC); laptop Intel i7-13620H; nube: c7i.2xlarge, USD 0.357/h por 8 vCPU')

def f_redes_mora():
    m = ['Logística oficial', 'Stacking', 'Wide & Deep', 'MLP', 'Red profunda']
    v2 = [0.901, 0.899, 0.897, 0.895, 0.893]; v5 = [0.884, 0.890, 0.890, 0.883, 0.885]
    al = [27.1, 27.8, 27.6, 29.9, 35.1]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 3.9), gridspec_kw={'wspace': 0.3})
    x = np.arange(5); a1.bar(x - 0.2, v2, 0.38, color=GRIS, label='Base v2', edgecolor='white'); a1.bar(x + 0.2, v5, 0.38, color=AZUL, label='Base v5', edgecolor='white')
    for i in range(5): a1.text(i - 0.2, v2[i] + 0.001, f'{v2[i]:.3f}', ha='center', fontsize=7); a1.text(i + 0.2, v5[i] + 0.001, f'{v5[i]:.3f}', ha='center', fontsize=7)
    a1.set_ylim(0.87, 0.91); a1.set_xticks(x, m, fontsize=8); a1.set(title='AUC en la prueba 2022-2024', ylabel='AUC'); a1.legend(fontsize=8); a1.grid(axis='x', visible=False)
    a2.bar(x, al, color=[NARANJA] + [AZUL] * 4, width=0.6, edgecolor='white')
    for i, v in enumerate(al): a2.text(i, v + 0.4, f'{v:.1f}%', ha='center', fontsize=8)
    a2.set_xticks(x, m, fontsize=8); a2.set(title='Cartera en alerta con 80% de detección en 2021 (v5)', ylabel='% de la cartera'); a2.grid(axis='x', visible=False)
    fig.suptitle('Las redes del equipo igualan a la logística en orden, pero no la superan', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.06)
    guardar(fig, 'F34_redes_mora_v2_v5', 'E028 (v2) y E037 (v5); redes con el promedio de las semillas 42, 1 y 2')

def f_presupuesto():
    rub = ['Capital humano', 'Asesoría externa', 'Compra de datos', 'Reserva', 'Capacitación', 'Licencias y API', 'Comunicación', 'Cómputo en la nube', 'Cumplimiento (nuevo)']
    base = [92160, 30000, 20000, 15784, 6000, 4256, 3000, 2800, 0]; aj = [85440, 9000, 0, 19373, 2000, 0, 2500, 187, 12000]
    y = np.arange(len(rub))[::-1]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.barh(y + 0.2, np.array(base) / 1e3, 0.38, color=GRIS, label='Línea base ($174,000)', edgecolor='white')
    ax.barh(y - 0.2, np.array(aj) / 1e3, 0.38, color=AZUL, label='Ajustado ($130,500)', edgecolor='white')
    for yy, b, a in zip(y, base, aj):
        d = a - b; ax.text(max(a, b) / 1e3 + 1.5, yy, f'{d:+,.0f}', va='center', fontsize=8, color=NARANJA if d < 0 else AQUA)
    ax.set_yticks(y, rub); ax.set_xlabel('Miles de pesos'); ax.legend(fontsize=8.5, loc='lower right'); ax.grid(axis='y', visible=False)
    fig.suptitle('Presupuesto valorizado por rubro: el recorte sale de datos, asesoría y servicios gratuitos', x=0.0, ha='left', fontsize=12, fontweight='bold', y=1.0)
    guardar(fig, 'F35_presupuesto_valorizado', 'Plan de recuperación de Planeación y Gestión; precios con fuente o declarados como supuesto (sección 8.2)')

def f_robustez():
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.3), gridspec_kw={'wspace': 0.38})
    a = axs[0]; m = ['Logística\n9 var.', 'RF\n9 var.', 'RF\n26 var.', 'Logística\n26 var.', 'Logística\nedad en curva']
    v4 = [0.766, 0.783, 0.786, 0.780, 0.785]
    a.bar(range(5), v4, color=[GRIS, AZUL, AZUL, AZUL, NARANJA], width=0.6, edgecolor='white')
    for i, v in enumerate(v4): a.text(i, v + 0.001, f'{v:.3f}', ha='center', fontsize=8)
    a.set_ylim(0.75, 0.795); a.set_xticks(range(5), m, fontsize=7.5); a.set(title='E032: más variables no ayudan (v4)', ylabel='AUC'); a.grid(axis='x', visible=False)
    a = axs[1]; seg = ['Todos', 'NECP', 'No NECP']; con = [2.12, 3.49, 1.01]; sin = [1.09, 2.63, -0.16]
    x = np.arange(3); a.bar(x - 0.2, con, 0.38, color=NARANJA, label='Con la reforma de 2025'); a.bar(x + 0.2, sin, 0.38, color=AZUL, label='Sin la reforma')
    for i in range(3): a.text(i - 0.2, con[i] + 0.05, f'{con[i]:+.2f}', ha='center', fontsize=8); a.text(i + 0.2, max(sin[i], 0) + 0.05, f'{sin[i]:+.2f}', ha='center', fontsize=8)
    a.axhline(0, color=TINTA2, lw=0.8); a.set_xticks(x, seg); a.set(title='E020: sesgo de la foto 2024', ylabel='Predicho − observado (puntos)'); a.legend(fontsize=8, loc='upper right'); a.set_ylim(-0.5, 4.2); a.grid(axis='x', visible=False)
    a = axs[2]; n = [250, 1000, 2000, 4000, 8000]; med = [0.91, 0.39, 0.27, 0.17, 0.09]; p95 = [2.68, 1.24, 0.79, 0.51, 0.27]
    a.plot(n, p95, marker='o', color=NARANJA, lw=1.8, label='Percentil 95'); a.plot(n, med, marker='o', color=AZUL, lw=1.8, label='Mediana')
    a.axhline(0.5, color=TINTA2, ls=':', lw=1); a.text(260, 0.55, '±0.5 puntos', fontsize=7.5, color=TINTA2)
    xs = np.arange(len(n)); a.lines[0].set_xdata(xs); a.lines[1].set_xdata(xs); a.set_xlim(-0.3, 4.3)
    a.axvline(3, color=GRIS, ls='--', lw=1); a.set_xticks(xs, [f'{v:,}' for v in n], fontsize=8); a.texts[-1].set_x(-0.2)
    a.set(title='E022: datos mínimos para recalibrar', xlabel='Fotos de calibración', ylabel='Desviación del sesgo (puntos)'); a.legend(fontsize=8)
    fig.suptitle('Robustez: la forma de la edad, el cambio de ley y la recalibración explican los desajustes del modelo', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.06)
    guardar(fig, 'F36_robustez_e032_e020_e022', 'Informes E032 (base v4, s42), E020 y E022 (base v3.1, media de 6 semillas)')

def f_validacion():
    g = ['Mora del saldo\ncon empleo (ROA)', 'Mora del saldo\nsin empleo (REA)', 'Saldo en REA']
    real24 = [4.6, 51.7, 29.0]; real25 = [5.27, 64.95, 26.7]; v2 = [1.9, 56.6, 21.1]; v4 = [4.5, 64.8, 11.6]; v5 = [5.17, 65.72, 26.57]
    fig, ax = plt.subplots(figsize=(11, 4.2)); x = np.arange(3); w = 0.16
    for k, (vals, lab, c) in enumerate([(real24, 'Real mar-2024', '#c9c7c0'), (real25, 'Real dic-2025', TINTA2), (v2, 'Sintética v2', GRIS_CLARO), (v4, 'Sintética v4', AQUA), (v5, 'Sintética v5', AZUL)]):
        b = ax.bar(x + (k - 2) * w, vals, w, color=c, label=lab, edgecolor='white')
        for xi, v in zip(x + (k - 2) * w, vals): ax.text(xi, v + 0.8, f'{v:.1f}', ha='center', fontsize=7)
    ax.set_xticks(x, g); ax.set_ylabel('%'); ax.legend(fontsize=8, ncol=5, loc='upper left'); ax.set_ylim(0, 80); ax.grid(axis='x', visible=False)
    fig.suptitle('E033: perder el empleo multiplica la mora por 11 a 12; la v5 reproduce las tres cifras reales', x=0.0, ha='left', fontsize=12, fontweight='bold', y=1.0)
    guardar(fig, 'F37_validacion_externa', 'Estados financieros del Infonavit (mar-2024 y dic-2025); bases sintéticas v2, v4 y v5 (s42)')

def f_p3_grupos():
    d = pd.read_csv(R / 'E029_p3_sensibilidad/S4_v5/p3_infonavit_impacto_grupo.csv')
    gr = ['Sin empleo formal', '60 años o más', 'Ingreso ≤ 2.6 UMA', 'Resto']; alts = d.alternativa.unique()
    cols = [GRIS, '#c9c7c0', GRIS_CLARO, NARANJA, AQUA]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.5, 4.3), gridspec_kw={'wspace': 0.25, 'width_ratios': [1.6, 1]})
    x = np.arange(len(gr)); w = 0.16
    for k, (alt, c) in enumerate(zip(alts, cols)):
        v = [d[(d.grupo == g_) & (d.alternativa == alt)].vencida.iloc[0] for g_ in gr]
        a1.bar(x + (k - 2) * w, v, w, color=c, label={'A0':'A0 Situación actual','A1':'A1 Pesos al 4%','A2':'A2 Tasa por ingreso','A3':'A3 Focalizada','A4':'A4 Recomendación individual'}[alt[:2]], edgecolor='white')
    a1.set_xticks(x, [f'{g_}\n({d[d.grupo == g_].creditos.iloc[0]:,} créditos)' for g_ in gr], fontsize=8.5)
    a1.set(title='Cartera vencida en 2030 por grupo (escenario base)', ylabel='% en cartera vencida'); a1.legend(fontsize=7.5, ncol=3); a1.grid(axis='x', visible=False); a1.set_ylim(0, 100)
    el = {'A3 Focalizada': 53.6, 'A2 Tasa por ingreso': 40.2, 'A0 Situación actual': 5.5, 'A1 Pesos al 4%': 0.8}
    a2.barh(range(4)[::-1], list(el.values()), color=[NARANJA, AZUL, GRIS, GRIS], edgecolor='white')
    for yy, v in zip(range(4)[::-1], el.values()): a2.text(v + 1, yy, f'{v:.1f}%', va='center', fontsize=8.5)
    a2.set_yticks(range(4)[::-1], list(el)); a2.set(title='Qué elige A4 crédito por crédito', xlabel='% de los 21,482 créditos', xlim=(0, 65)); a2.grid(axis='y', visible=False)
    fig.suptitle('A3 baja la mora en todos los grupos, sobre todo en los que no tienen empleo formal', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.05)
    guardar(fig, 'F38_p3_grupos_a4', 'E029, escenario S4 (base v5, transiciones ENOE): resultados/E029_p3_sensibilidad/S4_v5 y E029_S4.log')

def f_capacidad_voz():
    import importlib.util
    spec = importlib.util.spec_from_file_location('cv', RAIZ / 'entregables/HPC/capacidad_voz.py'); cv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cv); F = cv.tabla()
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.4), gridspec_kw={'wspace': 0.28, 'width_ratios': [1.1, 1]})
    ax = axs[0]; et = ['Ref. 1×\nc7i.2xlarge', 'A) Scale-up\nc7i.8xlarge', 'B) Scale-out\n4× c7i.2xlarge', 'C) GPU\ng5.2xlarge']
    x = np.arange(len(F)); w = 0.38
    ax.bar(x - w / 2, [r['capacidad_teorica_h'] for r in F], w, color=GRIS_CLARO, edgecolor='white', label='Fórmula de clase (utilización 100%)')
    ax.bar(x + w / 2, [r['capacidad_practica_h'] for r in F], w, color=[GRIS, AZUL, AZUL, NARANJA], edgecolor='white', label='Cola M/M/c: 95% espera ≤ 2 s')
    for i, r in enumerate(F):
        ax.text(i - w / 2, r['capacidad_teorica_h'] + 120, f"{r['capacidad_teorica_h']:,.0f}", ha='center', fontsize=8, color=TINTA2)
        ax.text(i + w / 2, r['capacidad_practica_h'] + 120, f"{r['capacidad_practica_h']:,.0f}\nUSD {r['usd_1000_practico']:.2f}/mil", ha='center', fontsize=8)
    ax.set_xticks(x, et, fontsize=8.5); ax.set_ylabel('Mensajes de voz por hora'); ax.set_ylim(0, 8300); ax.grid(axis='x', visible=False)
    ax.legend(fontsize=8, frameon=False, loc='upper left'); ax.set_title('Capacidad teórica contra capacidad con calidad de servicio', loc='left')
    ax = axs[1]; lam = np.linspace(1, 6500, 600)
    for (c, t_s, col, lab) in [(4, cv.T_CPU, AZUL, 'A o B: 4 servidores CPU (2.37 s)'), (1, cv.T_GPU, NARANJA, 'C: 1 GPU A10G (0.53 s)')]:
        W = [cv.respuesta(c, t_s, l / 3600) for l in lam]; ax.plot(lam, np.clip(W, 0, 7), color=col, lw=2.2, label=lab)
    ax.axhline(1.5, color=TINTA, ls=':', lw=1.2); ax.text(2300, 1.6, 'límite acordado: 1.5 s', ha='left', fontsize=8, color=TINTA2)
    pico = cv.pico_msj_h(40000); ax.axvline(pico, color=GRIS, ls='--', lw=1)
    ax.text(pico + 80, 5.6, f'hora pico F2\n≈ {pico:,.0f} msj/h', fontsize=8, color=TINTA2)
    ax.set_ylim(0, 6.5); ax.set_xlim(0, 6500); ax.set_xlabel('Mensajes de voz por hora'); ax.set_ylabel('Tiempo de respuesta medio (s)')
    ax.legend(fontsize=8, frameon=False, loc='upper right', bbox_to_anchor=(1, 0.86)); ax.set_title('Tiempo de respuesta según la carga', loc='left')
    fig.suptitle('Asistente de voz: con calidad de servicio, CPU y GPU cuestan casi lo mismo, pero solo la GPU responde a tiempo',
                 x=0.0, ha='left', fontsize=12, fontweight='bold', y=1.03)
    guardar(fig, 'F39_capacidad_voz_aws', 'Tiempos medidos de Whisper small (sección 6.5); precios AWS bajo demanda us-east-1 (26-nov-2026); entregables/HPC/capacidad_voz.py')

def f_sarima_uma():
    D = RAIZ / 'entregables/sarima'
    s = pd.read_csv(D / 'datos/inpc_mensual_1999_2026.csv', index_col=0)['inpc']; s.index = pd.PeriodIndex(s.index, freq='M')
    inf = (s / s.shift(12) - 1).dropna() * 100; inf = inf['2010-01':]
    ab = pd.read_csv(D / 'resultados/abanico_inflacion_12m.csv'); ab.index = pd.PeriodIndex(ab.mes, freq='M')
    cv = pd.read_csv(D / 'resultados/validacion_cruzada_origen_movil.csv')
    fig, axs = plt.subplots(1, 2, figsize=(13.5, 4.6), gridspec_kw={'wspace': 0.3, 'width_ratios': [1.55, 1]})
    ax = axs[0]; xo = inf.index.to_timestamp(); xf = ab.index.to_timestamp()
    ax.plot(xo, inf.values, color=TINTA, lw=1.4, label='Observada (INEGI)')
    ax.fill_between(xf, ab.p05, ab.p95, color=AZUL, alpha=0.15, lw=0, label='SARIMA: 90% de las trayectorias')
    ax.fill_between(xf, ab.p25, ab.p75, color=AZUL, alpha=0.30, lw=0, label='SARIMA: 50% central')
    ax.plot(xf, ab.p50, color=AZUL, lw=2, label='SARIMA: mediana')
    for v, lab, col in [(3.5, 'Estable 3.5%', GRIS), (4.0, 'Base 4.0%', NARANJA), (6.5, 'Estrés 6.5%', TINTA2)]:
        ax.hlines(v, xf[0], xf[-1], color=col, ls='--', lw=1.3); ax.text(xf[-1], v, ' ' + lab, fontsize=8, color=col, ha='left', va='center')
    ax.axvspan(xf[0], xf[-1], color=GRIS_CLARO, alpha=0.25, lw=0)
    ax.set_xlim(xo[0], pd.Timestamp('2031-09-01')); ax.set_ylabel('Inflación anual del INPC (%)'); ax.set_ylim(0, 9.5); ax.legend(fontsize=7.8, frameon=False, loc='upper left', ncol=2)
    ax.set_title('Inflación observada y pronóstico SARIMA(0,1,1)(0,1,1)$_{12}$ a dic-2029', loc='left')
    ax = axs[1]; cv = cv.copy()
    cv['etq'] = [f"SARIMA{o}{e[:-5]}){'' if e == '-' else ''}" if e != '-' else o.replace('Ingenuo: ', 'Ingenuo:\n') for o, e in zip(cv.orden, cv.estacional)]
    cv['etq'] = [f"({o[1:-1].replace(' ', '')})({e[1:-5].replace(' ', '')})" if e != '-' else o.replace('Ingenuo: ', 'Ingenuo: ') for o, e in zip(cv.orden, cv.estacional)]
    cv = cv.iloc[::-1]; y = np.arange(len(cv))
    cols = [NARANJA if i == len(cv) - 1 else (GRIS_CLARO if e == '-' else GRIS) for i, e in enumerate(cv.estacional)]
    ax.barh(y, cv.MAE_pp, color=cols, height=0.62, edgecolor='white')
    for yy, v in zip(y, cv.MAE_pp): ax.text(v + 0.02, yy, f'{v:.2f}', va='center', fontsize=8.5)
    ax.set_yticks(y, cv.etq, fontsize=8); ax.grid(axis='y', visible=False); ax.set_xlim(0, 1.95)
    ax.set_xlabel('Error absoluto medio de la inflación dic/dic (puntos)\nSARIMA (p,d,q)(P,D,Q)$_{12}$; naranja = modelo elegido')
    ax.set_title('Validación con origen móvil (13 años, 2013-2025)', loc='left')
    fig.suptitle('El escenario base (4.0%) cae en la zona central del pronóstico; un 6.5% sostenido 4 años supera al 99.9% de las trayectorias',
                 x=0.0, ha='left', fontsize=12, fontweight='bold', y=1.03)
    guardar(fig, 'F40_sarima_inflacion_uma', 'INPC mensual: OCDE vía FRED (1999-2022, reescalado) e INEGI (2023-oct 2026); entregables/sarima/e042_sarima_inpc.py')

def f_roofline():
    import json
    D = RAIZ / 'entregables/HPC'
    r = json.loads((D / 'resultados/rpeak_roofline_resumen.json').read_text(encoding='utf-8'))
    g = r['gpu_medida']; c = r['cpu_medianas']
    fig, axs = plt.subplots(1, 2, figsize=(13.5, 4.8), gridspec_kw={'wspace': 0.5, 'width_ratios': [1.45, 1]})
    ax = axs[0]; ai = np.logspace(-2, 4, 400)
    techos = [('A10G (AWS g5), publicado', 35000, 600, TINTA2, '-', 1.6),
              ('RTX 5060 Laptop, medido', g['TFLOPS_FP32'] * 1000, g['GBs_copia'], NARANJA, '-', 2.2),
              ('RTX 5060 Laptop, publicado', 3328 * 2 * 2.31, 384, NARANJA, ':', 1.4),
              ('i7-13620H, medido', c['FP32_16'], r['bw_cpu_medido_max'], AZUL, '-', 2.2),
              ('i7-13620H, teórico (turbo)', 2 * r['rpeak_cpu_fp64']['turbo_todos'], r['bw_cpu_teorico'], AZUL, ':', 1.4)]
    for lab, pk, bw, col, ls, lw in techos:
        ax.plot(ai, np.minimum(pk, ai * bw), color=col, lw=lw, ls=ls, label=f'{lab}: {pk/1000:.1f} TFLOPS, {bw:.0f} GB/s')
    for x, y, col in [(8192 / 6, c['FP32_16'], AZUL), (8192 / 6, g['TFLOPS_FP32'] * 1000, NARANJA)]:
        ax.scatter([x], [y], s=60, color=col, zorder=5, edgecolor='white')
    ax.text(8192 / 6 * 1.3, c['FP32_16'] * 0.55, 'Rmax medido\n(matrices FP32)', fontsize=7.8, color=TINTA2, va='top')
    for x, lab, ha, k in [(0.25, 'Puntuar la logística\n≈ 0.25 FLOP/byte ', 'right', 0.92), (2, ' Whisper decodificando\n ≈ 1 a 2 FLOP/byte', 'left', 1.08)]:
        ax.axvline(x, color=GRIS, ls='--', lw=1); ax.text(x * k, 5e4, lab, fontsize=7.8, color=TINTA2, va='top', ha=ha)
    ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlim(0.05, 1e4); ax.set_ylim(1, 1e5)
    ax.set_xlabel('Intensidad aritmética (FLOP por byte leído de memoria)'); ax.set_ylabel('Rendimiento alcanzable (GFLOPS, FP32)')
    ax.legend(fontsize=7.4, frameon=False, loc='lower right', bbox_to_anchor=(1, 0.04)); ax.set_title('Modelo roofline: a la izquierda manda la memoria', loc='left')
    ax = axs[1]
    lo, hi = r['cociente_calculo_medido']; m = r['cociente_memoria_medido']; s = r['speedup_whisper_observado']
    ax.barh(2, hi - lo, left=lo, color=GRIS, height=0.5, edgecolor='white'); ax.text(hi + 1, 2, f'{lo:.0f}× (FP32) a\n{hi:.0f}× (FP16 tensor)', va='center', fontsize=8.5)
    ax.barh(1, m, color=AZUL, height=0.5, edgecolor='white'); ax.text(m + 1, 1, f'{m:.1f}×', va='center', fontsize=8.5)
    ax.barh(0, s, color=NARANJA, height=0.5, edgecolor='white'); ax.text(s + 1, 0, f'{s:.1f}×', va='center', fontsize=8.5)
    ax.axvline(s, color=NARANJA, ls=':', lw=1)
    ax.set_yticks([2, 1, 0], ['Cálculo medido\n(Rmax GPU / Rmax CPU)', 'Memoria medida\n(305 / 58 GB/s)', 'Whisper small\nmedido (2.37 s / 0.53 s)'], fontsize=8.5)
    ax.set_xlim(0, 68); ax.set_xlabel('Veces más rápida la RTX 5060 que el i7-13620H'); ax.grid(axis='y', visible=False)
    ax.set_title('Lo que predice cada techo y lo que se midió', loc='left')
    fig.suptitle(f'Whisper ganó {s:.1f}× en GPU: la memoria predice {m:.1f}×; el cálculo, de {lo:.0f}× a {hi:.0f}×',
                 x=0.0, ha='left', fontsize=12, fontweight='bold', y=1.03)
    guardar(fig, 'F41_rpeak_roofline', 'Rmax y memoria medidos en la laptop (entregables/HPC/rpeak_rmax_bench.py y memoria_hilos_bench.py, mediana de tres corridas); Rpeak con especificaciones de Intel, Notebookcheck y Flopper')

if __name__ == '__main__':
    f_matriz(); f_hpc(); f_redes_mora(); f_presupuesto(); f_robustez(); f_validacion(); f_p3_grupos(); f_capacidad_voz(); f_sarima_uma(); f_roofline()
