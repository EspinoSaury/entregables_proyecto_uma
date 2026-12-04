# Análisis de los resultados del benchmark: métricas de la UCA (speedup, eficiencia, sobrecosto, costo paralelo,
# fracción serial medida, Amdahl y Gustafson) y análisis costo-escalabilidad con las fórmulas del notebook
# «Leyes de Escalabilidad» (ROI del paralelismo y comparación scale-up / scale-out / GPU).
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import hpc_bench as hb

AQUI = Path(__file__).resolve().parent; RES = AQUI / 'resultados'
AZUL, NARANJA, AQUA, TINTA, TINTA2, REJILLA, FONDO = '#2a78d6', '#eb6834', '#1baf7a', '#0b0b0b', '#52514e', '#e4e3df', '#fcfcfb'
plt.rcParams.update({'figure.facecolor': FONDO, 'axes.facecolor': FONDO, 'axes.edgecolor': REJILLA, 'axes.labelcolor': TINTA2,
                     'xtick.color': TINTA2, 'ytick.color': TINTA2, 'axes.grid': True, 'grid.color': REJILLA, 'grid.linewidth': .6,
                     'axes.spines.top': False, 'axes.spines.right': False, 'font.size': 10, 'axes.titlesize': 11, 'axes.titlecolor': TINTA})

# Precios por hora (USD, AWS bajo demanda) tomados del caso FinTech del notebook de clase «Leyes de Escalabilidad».
# Verificar el precio vigente antes de usarlos fuera del ejercicio académico.
PRECIOS = {'c7i.2xlarge (8 vCPU)': (8, 0.357), 'c7i.8xlarge (32 vCPU)': (32, 1.428), 'g5.2xlarge (8 vCPU + GPU A10G)': (8, 1.212)}
ALB_HORA = 0.008
PRECIO_VCPU_HORA = 0.357 / 8


def cargar_resultados():
    return pd.concat([pd.read_csv(p) for p in sorted(RES.glob('resultados_*.csv')) if 'prueba' not in p.name], ignore_index=True)

def metricas_escalamiento(R, etapa, version):
    q = R[(R.etapa == etapa) & (R.version == version)].sort_values('P').copy()
    out = []
    for eq, g in q.groupby('equipo'):
        t1 = g[g.P == 1].segundos.iloc[0]
        for r in g.itertuples():
            S = t1 / r.segundos; E = S / r.P
            out.append({'equipo': eq, 'nucleos_logicos': r.nucleos_logicos, 'etapa': etapa, 'version': version, 'P': r.P, 'N': r.N,
                        'T_s': r.segundos, 'speedup_S': S, 'eficiencia_E': E, 'sobrecosto_TO_s': r.P * r.segundos - t1,
                        'costo_paralelo_C_s': r.P * r.segundos, 'f_medida': hb.f_inversa(S, r.P)})
    return pd.DataFrame(out)

def metricas_debil(R, version='d_numpy_optimizado+procesos'):
    q = R[(R.etapa == 'E2_puntuar_debil') & (R.version == version)].sort_values('P'); out = []
    for eq, g in q.groupby('equipo'):
        t1 = g[g.P == 1].segundos.iloc[0]
        for r in g.itertuples():
            out.append({'equipo': eq, 'P': r.P, 'N': r.N, 'T_s': r.segundos, 'eficiencia_debil': t1 / r.segundos,
                        'speedup_escalado': r.P * t1 / r.segundos})
    return pd.DataFrame(out)

def niveles_arquitectura(R):
    """SISD (bucle) vs SIMD (vectorizado) vs MIMD (vectorizado + procesos), en segundos por millón de créditos."""
    out = []
    for eq, g in R.groupby('equipo'):
        b = g[(g.etapa == 'E2_puntuar') & (g.version == 'a_bucle_SISD')].iloc[0]
        v = g[(g.etapa == 'E2_puntuar') & (g.version == 'b_vectorizado_SIMD')].iloc[0]
        d1 = g[(g.etapa == 'E2_puntuar_fuerte') & (g.version == 'd_numpy_optimizado+procesos') & (g.P == 1)].iloc[0]
        p = g[g.etapa == 'E2_puntuar_fuerte'].sort_values('segundos').iloc[0]
        for nivel, t, n, P in [('SISD: bucle por crédito', b.segundos, b.N, 1), ('SIMD: vectorizado (scikit-learn)', v.segundos, v.N, 1),
                               ('SIMD: núcleo NumPy optimizado', d1.segundos, d1.N, 1), (f'MIMD: núcleo NumPy + {int(p.P)} procesos', p.segundos, p.N, int(p.P))]:
            out.append({'equipo': eq, 'nivel': nivel, 'P': P, 'seg_por_millon': t / n * 1e6, 'horas_por_millon': t / n * 1e6 / 3600})
    return pd.DataFrame(out)

def proyeccion(f, Ps=(1, 2, 4, 8, 16, 32, 64, 128)):
    return pd.DataFrame({'P': Ps, 'ideal': Ps, 'amdahl': [hb.amdahl(f, P) for P in Ps], 'gustafson': [hb.gustafson(f, P) for P in Ps]})

def p_max_eficiente(f, E_min=0.70):
    """Mayor P con eficiencia de Amdahl >= E_min:  E = 1 / (f·P + 1 − f)  ->  P <= (1/E_min − 1 + f) / f."""
    return np.inf if f <= 0 else (1 / E_min - 1 + f) / f

def costo_rentabilidad(t1_horas, f, w_equipo_hora, Ps=(1, 2, 4, 8, 16, 32, 64, 128), precio_vcpu=PRECIO_VCPU_HORA):
    """Costo total de una corrida con P vCPU = costo de cómputo + valor del tiempo del equipo que espera el resultado
    (lección del notebook: el ROI del paralelismo no es solo cómputo). Devuelve también la P de costo total mínimo."""
    filas = []
    for P in Ps:
        T = t1_horas * (f + (1 - f) / P); comp = P * T * precio_vcpu; esp = w_equipo_hora * T
        filas.append({'P': P, 'T_horas': T, 'speedup': t1_horas / T, 'eficiencia': t1_horas / T / P, 'costo_computo_usd': comp,
                      'costo_espera_usd': esp, 'costo_total_usd': comp + esp})
    D = pd.DataFrame(filas); D['optimo'] = D.costo_total_usd == D.costo_total_usd.min()
    base = D[D.P == 1].iloc[0]
    D['roi_vs_serial_pct'] = 100 * ((base.costo_total_usd - D.costo_total_usd) / (D.costo_computo_usd - base.costo_computo_usd).replace(0, np.nan))
    return D

def p_recomendado(D, E_min=0.70, tolerancia=0.0):
    """Regla de decisión: la mayor P que mantiene eficiencia >= E_min (no desperdiciar núcleos pagados).
    Devuelve (P, costo_total, cuánto más caro es que el mínimo absoluto en USD y en %)."""
    ok = D[D.eficiencia.round(2) >= E_min]   # E redondeada a 2 decimales, como se reporta
    r = ok.sort_values('P').iloc[-1]; m = D.costo_total_usd.min()
    return int(r.P), float(r.costo_total_usd), float(r.costo_total_usd - m), float(100 * (r.costo_total_usd / m - 1))

def opciones_infraestructura(t_cred_1nucleo, f, escenarios):
    """Caso FinTech del notebook adaptado al proyecto: ¿qué instancia procesa cada volumen y cuánto cuesta al mes?
    escenarios: {nombre: (creditos_por_corrida, corridas_por_mes)}. Capacidad con speedup de Amdahl."""
    filas = []
    for nombre, (n, corridas) in escenarios.items():
        for inst, (vcpu, precio) in [('A) Scale-up c7i.8xlarge', (32, 1.428)), ('B) Scale-out 4× c7i.2xlarge + ALB', (32, 4 * 0.357 + ALB_HORA)),
                                     ('Referencia: 1× c7i.2xlarge', (8, 0.357))]:
            S = hb.amdahl(f, vcpu); T_h = n * t_cred_1nucleo / S / 3600
            filas.append({'escenario': nombre, 'creditos': n, 'corridas_mes': corridas, 'opcion': inst, 'vCPU': vcpu, 'speedup_amdahl': S,
                          'horas_por_corrida': T_h, 'costo_por_corrida_usd': max(T_h, 1 / 60) * precio, 'costo_mes_usd': max(T_h, 1 / 60) * precio * corridas,
                          'creditos_por_hora': 3600 * S / t_cred_1nucleo})
    return pd.DataFrame(filas)

# ------------------------------------------------------------------ análisis con lo MEDIDO (laptop)
def f_ajustada(M):
    """Fracción serial de Amdahl ajustada por mínimos cuadrados a todos los puntos medidos (más robusta que un solo P)."""
    g = np.linspace(0, 1, 2001); P = M.P.values; S = M.speedup_S.values
    err = [((S - 1 / (f + (1 - f) / P)) ** 2).sum() for f in g]
    return float(g[int(np.argmin(err))])

def rendimiento_debil(R, equipo, version='d_numpy_optimizado+procesos'):
    """Créditos por segundo con P procesos (escalamiento débil). Si el rendimiento deja de crecer al sumar procesos,
    el límite ya no es el número de núcleos sino el ancho de banda de memoria (modelo roofline)."""
    q = R[(R.etapa == 'E2_puntuar_debil') & (R.version == version) & (R.equipo == equipo)].sort_values('P').copy()
    q['creditos_por_s'] = q.N / q.segundos; q['S_rendimiento'] = q.creditos_por_s / q.creditos_por_s.iloc[0]
    q['eficiencia'] = q.S_rendimiento / q.P
    return q[['equipo', 'version', 'P', 'N', 'segundos', 'creditos_por_s', 'S_rendimiento', 'eficiencia']].reset_index(drop=True)

def costo_medido(t1_horas, Rend, w_equipo_hora, precio_vcpu=PRECIO_VCPU_HORA):
    """Igual que costo_rentabilidad, pero con el speedup MEDIDO en una sola máquina (sin suponer Amdahl)."""
    filas = []
    for r in Rend.itertuples():
        T = t1_horas / r.S_rendimiento; comp = r.P * T * precio_vcpu; esp = w_equipo_hora * T
        filas.append({'P': r.P, 'T_min': 60 * T, 'speedup': r.S_rendimiento, 'eficiencia': r.eficiencia,
                      'costo_computo_usd': comp, 'costo_espera_usd': esp, 'costo_total_usd': comp + esp})
    D = pd.DataFrame(filas); D['optimo'] = D.costo_total_usd == D.costo_total_usd.min(); return D

def escala_horizontal(t1_horas, S_nodo, vcpu_nodo, w_equipo_hora, nodos=(1, 2, 4, 8), precio_nodo=0.357):
    """Scale-out: k máquinas independientes, cada una con su propia memoria. Los escenarios no se comunican entre sí,
    así que el speedup es ≈ k × (speedup medido de una máquina). Incluye el balanceador (ALB) del caso de clase."""
    filas = []
    for k in nodos:
        T = t1_horas / (k * S_nodo); comp = (k * precio_nodo + (ALB_HORA if k > 1 else 0)) * max(T, 1 / 60)
        filas.append({'nodos': k, 'vCPU_total': k * vcpu_nodo, 'T_min': 60 * T, 'speedup': k * S_nodo, 'costo_computo_usd': comp,
                      'costo_espera_usd': w_equipo_hora * T, 'costo_total_usd': comp + w_equipo_hora * T})
    return pd.DataFrame(filas)

def fig_fuerte(Ms, ruta, titulo):
    """Speedup medido de varias versiones en un equipo, con su curva de Amdahl ajustada."""
    fig, ax = plt.subplots(figsize=(6.6, 4.1)); Pm = max(int(M.P.max()) for M in Ms); x = np.linspace(1, Pm, 200)
    ax.plot(x, x, color=TINTA2, lw=1, ls=':', label='Ideal (S = P)')
    for M, col, nom in Ms_con_color(Ms):
        f = f_ajustada(M); ax.plot(x, 1 / (f + (1 - f) / x), color=col, lw=1.4, alpha=.55)
        ax.plot(M.P, M.speedup_S, 'o-', color=col, lw=0, ms=7, mec=FONDO, mew=1.5, label=f'{nom} (f ≈ {f:.2f})')
    ax.set(xlabel='Procesos (P)', ylabel='Speedup S(P) = T(1) / T(P)', title=titulo, xlim=(1, Pm), ylim=(0, 8))
    ax.axvline(12, color=REJILLA, lw=1); ax.text(12.2, 7.4, 'P = 12: desbalance\n6 núcleos P + 4 E', fontsize=8, color=TINTA2)
    ax.legend(frameon=False, fontsize=8, loc='upper left'); fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)

NOMBRES = {'c_vectorizado+procesos': 'E2 scikit-learn (pesado)', 'd_numpy_optimizado+procesos': 'E2 núcleo NumPy (ligero)',
           'procesos_optimizado': 'E1 entrenamiento bootstrap'}
def Ms_con_color(Ms):
    cols = [NARANJA, AZUL, AQUA]
    return [(M, cols[i % 3], NOMBRES.get(M.version.iloc[0], M.version.iloc[0])) for i, M in enumerate(Ms)]

def fig_rendimiento(Rend, ruta):
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    ax.plot(Rend.P, Rend.creditos_por_s / 1e6, 'o-', color=AZUL, lw=2, ms=7, mec=FONDO, mew=1.5, label='Medido')
    ax.plot(Rend.P, Rend.P * Rend.creditos_por_s.iloc[0] / 1e6, ':', color=TINTA2, lw=1, label='Ideal (crece con P)')
    techo = Rend.creditos_por_s.max() / 1e6; ax.axhline(techo, color=NARANJA, lw=1.2, ls='--')
    ax.text(1.2, techo * 1.04, f'Techo ≈ {techo:.1f} M créditos/s: ancho de banda de memoria', color=NARANJA, fontsize=8.5)
    ax.set(xlabel='Procesos (P)', ylabel='Millones de créditos por segundo', title='Escalamiento débil: el rendimiento se satura', ylim=(0, techo * 2.2))
    ax.legend(frameon=False, fontsize=8.5, loc='upper right'); fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)

# ------------------------------------------------------------------ figuras
def fig_speedup(M, f, ruta, titulo):
    fig, ax = plt.subplots(figsize=(6.4, 4))
    pr = proyeccion(f, Ps=np.arange(1, 33))
    ax.plot(pr.P, pr.ideal, color=TINTA2, lw=1, ls=':', label='Ideal (S = P)')
    ax.plot(pr.P, pr.amdahl, color=AZUL, lw=2, label=f'Amdahl con f medida = {f:.3f}')
    ax.plot(pr.P, pr.gustafson, color=AQUA, lw=2, ls='--', label='Gustafson (problema escalado)')
    for eq, g in M.groupby('equipo'):
        ax.plot(g.P, g.speedup_S, 'o', ms=8, color=NARANJA, mec=FONDO, mew=2, label=f'Medido: {eq}')
    ax.set(xlabel='Procesos (P)', ylabel='Speedup S(P) = T(1) / T(P)', title=titulo, xlim=(1, 32), ylim=(0, 33)); ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)

def fig_niveles(N, ruta):
    fig, ax = plt.subplots(figsize=(6.4, 3.2)); g = N.groupby('nivel', sort=False).horas_por_millon.min()
    cols = [TINTA2, AZUL, '#6aa3e6', AQUA][:len(g)]
    ax.barh(g.index[::-1], g.values[::-1], color=cols[::-1], height=.55)
    ax.set_xscale('log'); ax.set(xlabel='Horas para puntuar 1 millón de créditos (escala log)', title='Mismo resultado, tres arquitecturas (Flynn)')
    for i, v in enumerate(g.values[::-1]):
        ax.text(v * 1.15, i, f'{v * 3600:,.0f} s' if v < 1 else f'{v:,.1f} h', va='center', color=TINTA, fontsize=9)
    fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)

def fig_costo(D, ruta, titulo):
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ax.plot(D.P, D.costo_computo_usd, color=AZUL, lw=2, marker='o', ms=6, label='Cómputo (nube)')
    ax.plot(D.P, D.costo_espera_usd, color=NARANJA, lw=2, marker='o', ms=6, label='Tiempo del equipo esperando')
    ax.plot(D.P, D.costo_total_usd, color=TINTA, lw=2.4, marker='o', ms=7, label='Total')
    o = D[D.optimo].iloc[0]; ax.annotate(f'Mínimo: P = {int(o.P)}', (o.P, o.costo_total_usd), xytext=(0, 14), textcoords='offset points', ha='center', color=TINTA, fontsize=9)
    ax.set_xscale('log', base=2); ax.set_xticks(D.P); ax.set_xticklabels(D.P.astype(int)); ax.set(xlabel='vCPU (P)', ylabel='USD por corrida', title=titulo)
    ax.legend(frameon=False, fontsize=8.5); fig.tight_layout(); fig.savefig(ruta, dpi=160); plt.close(fig)
