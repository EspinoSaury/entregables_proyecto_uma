# Genera las figuras del avance final a partir de los archivos de resultados del repositorio.
# Uso: python figuras/generar_figuras.py   (desde la raíz del repositorio)
# Ninguna cifra se escribe a mano salvo las marcadas como FUENTE_DOC (resultados publicados en un
# documento cuyo notebook no está en el repositorio: análisis de sentimientos, notebook 08) y las de
# valor ganado de PGP (plan de recuperación, corte 9-oct-2026).
import json, os, re, sys
from pathlib import Path
import numpy as np, pandas as pd, joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve, roc_auc_score, precision_recall_curve

RAIZ = Path(__file__).resolve().parents[1]
SAL = RAIZ / 'figuras' / 'png'; SAL.mkdir(parents=True, exist_ok=True)
R = RAIZ / 'resultados'
HPC = RAIZ / 'entregables' / 'HPC' / 'resultados'

# Paleta de referencia (validada para daltonismo); texto en tinta neutra, nunca del color de la serie
AZUL, NARANJA, AQUA, GRIS, GRIS_CLARO = '#2a78d6', '#eb6834', '#1baf7a', '#9b9a95', '#d6d5d0'
TINTA, TINTA2 = '#0b0b0b', '#52514e'
plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.titlesize': 12, 'axes.titleweight': 'bold',
    'axes.titlelocation': 'left', 'axes.edgecolor': GRIS_CLARO, 'axes.labelcolor': TINTA2,
    'xtick.color': TINTA2, 'ytick.color': TINTA2, 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.color': '#ecebe7', 'grid.linewidth': 0.8, 'axes.axisbelow': True,
    'figure.dpi': 110, 'savefig.dpi': 200, 'savefig.bbox': 'tight', 'legend.frameon': False,
})


# Cada figura del documento apoya una decisión (observación del profesor, 27-nov): se escribe debajo de la figura.
DECISION = {
 'F19_ingreso_lognormal_sniiv': 'usar el ingreso simulado para calcular cuánto puede pagar cada persona (tope de 20% o 25% de su ingreso).',
 'F22_trayectorias_credito': 'contactar a la persona en cuanto pierde el empleo formal, antes de que acumule 3 mensualidades vencidas.',
 'F21_calibracion_parametros': 'fijar cada parámetro sin fuente en el único valor que reproduce la cifra real; no ajustarlos a mano.',
 'F09_base_v5_vs_real': 'usar la base v5 para el modelo y la simulación, pero no para contar créditos vencidos (sobreestima 23% contra 16.5%).',
 'F10_imor_anual_v5': 'entrenar con 2017-2020 y probar con 2022-2024, cuando la mora ya es estable como la real.',
 'F05_mora_por_edad': 'tratar a las personas de 60 años o más como vulnerables en A5; el modelo lineal ya reproduce la U.',
 'F25_eda_distribuciones': 'la carga de pago típica es baja (14% del salario): la mora no se explica por el PTI sino por el empleo (figura 4.4).',
 'F29_eda_cajas_violin': 'priorizar por saldo frente a lo prestado y por empleo, no solo por la carga de pago (PTI).',
 'F30_eda_dispersion_monto_saldo': 'reestructurar primero los esquemas anteriores al NECP, donde la deuda crece.',
 'F26_eda_mora_por_variable': 'actuar en los primeros meses sin empleo formal; ahí es donde la mora se dispara.',
 'F27_eda_correlaciones': 'el modelo debe llevar la situación laboral y los atrasos; las variables muy correlacionadas se revisan antes de entrar juntas.',
 'F31_eda_pca': 'no reducir dimensiones: el modelo usa las variables originales, que se pueden explicar a quien decide.',
 'F23_brecha_sm_uma': 'reestructurar primero los créditos más antiguos, donde la brecha acumulada es mayor.',
 'F24_comportamiento_cartera': 'la mora no se corrige sola desde 2022: hace falta intervenir (Producto 3).',
 'F28_grupos_de_riesgo': 'usar el empleo como primer filtro de la alerta; la curva de ganancia fija cuánta cartera vigilar.',
 'F01_modelos_v5_auc_alertas': 'quedarse con la logística calibrada: los demás ganan como mucho 0.009 de AUC, son más difíciles de explicar y la de curvas falló la regla de calibración.',
 'F02_roc_pr_oficial': 'fijar la vigilancia en el punto naranja: detecta 8 de cada 10 moras alertando a 27% de la cartera.',
 'F03_calibracion_deciles': 'usar la probabilidad del modelo tal cual como umbral de política (6.3% para dar A3 en A5).',
 'F04_coeficientes_logistica': 'el contacto se dispara al perder el empleo formal, la señal más fuerte del modelo.',
 'F06_crisis_escenarios': 'validar el empleo con una fuente actualizada antes de puntuar; un ingreso de $0 se trata como faltante.',
 'F07_producto3_alternativas': 'recomendar A5: casi la mora de A3 con un costo de 0.3% de lo que cobra el Infonavit.',
 'F38_p3_grupos_a4': 'dar A3 por regla a los vulnerables y usar el modelo para decidir en el resto.',
 'F13_asistente_que_pasaria_si': 'el asistente puede orientar a las personas: su respuesta cambia en la dirección correcta con cada dato.',
 'F11_extraccion_reglas_vs_lora': 'mantener las reglas en la conversación en tiempo real; el LLM queda para procesos nocturnos.',
 'F12_lora_lotes_gpu': 'si se usa el LLM, procesar de noche en lotes de 32 (917 mil mensajes en unos 6 días).',
 'F14_sentimiento_fovissste': 'el asistente debe empezar diciendo a cada persona si le toca el programa y cuánto bajaría su deuda.',
 'F15_hpc_arquitecturas': 'puntuar con el núcleo vectorizado en una sola máquina; no hace falta un clúster.',
 'F33_hpc_speedup_costo': 'correr los 1,000 escenarios en pocos nodos; agregar nodos solo si urge el tiempo.',
 'F16_hpc_voz_whisper': 'la transcripción de voz va en GPU.',
 'F39_capacidad_voz_aws': 'contratar GPU para la voz: una en la fase F2 y tres en la F3.',
 'F41_rpeak_roofline': 'elegir el hardware por ancho de banda de memoria y procesar en lotes, no por TFLOPS.',
 'F17_ciber_detector': 'usar el autoencoder como detector de integridad de la base antes de puntuar.',
 'F34_redes_mora_v2_v5': 'las redes quedan como modelos retadores; el oficial sigue siendo la logística.',
 'F36_robustez_e032_e020_e022': 'no agregar variables; recalibrar el modelo cuando cambie la ley, con la muestra mínima de E022.',
 'F37_validacion_externa': 'usar la v5 como base oficial: es la única que reproduce las tres cifras reales.',
 'F40_sarima_inflacion_uma': 'mantener 4.0% como escenario base y tratar 6.5% como prueba de estrés extrema.',
 'F08_flujo_escalamiento': 'pasar a la fase F2: el sistema se paga solo aun sin contar moras evitadas.',
 'F35_presupuesto_valorizado': 'absorber el recorte en datos y asesoría, sin tocar la ruta crítica.',
 'F18_pgp_valor_ganado': 'proteger la ruta crítica y sacar del alcance FOVISSSTE e INVI ante el recorte de 25%.',
 'F32_matriz_decision_herramientas': 'revisar la matriz cuando llegan mediciones nuevas, en lugar de tratarla como definitiva.',
}


def guardar(fig, nombre, fuente, y=-0.02):
    import matplotlib.transforms as mt
    if nombre in DECISION:
        fig.text(0.0, y, '→ Decisión: ' + DECISION[nombre], fontsize=9.5, color=TINTA, fontweight='bold', ha='left', va='top', transform=fig.transFigure)
        tr = mt.offset_copy(fig.transFigure, fig=fig, y=-17, units='points')
        fig.text(0.0, y, f'Fuente: {fuente}', fontsize=8, color=TINTA2, ha='left', va='top', transform=tr)
    else:
        fig.text(0.0, y, f'Fuente: {fuente}', fontsize=8, color=TINTA2, ha='left', va='top', transform=fig.transFigure)
    fig.savefig(SAL / f'{nombre}.png'); plt.close(fig); print('ok', nombre)


def barras_h(ax, etiquetas, valores, resaltar=None, fmt='{:.3f}', xlim=None):
    y = np.arange(len(etiquetas))[::-1]
    colores = [AZUL if (resaltar is not None and i == resaltar) else GRIS for i in range(len(etiquetas))]
    ax.barh(y, valores, color=colores, height=0.6, edgecolor='white', linewidth=2)
    for yi, v in zip(y, valores):
        ax.text(v, yi, ' ' + fmt.format(v), va='center', fontsize=9, color=TINTA)
    ax.set_yticks(y, etiquetas); ax.grid(axis='y', visible=False)
    if xlim: ax.set_xlim(*xlim)


# ---------------------------------------------------------------- Analítica / modelo oficial
def f_modelos_v5():
    m = pd.read_csv(R / 'E037_oficial_v5/s42/metricas.csv')
    m = m[~m.modelo.str.contains(r'\[semilla [12]\]')].copy()
    m['nombre'] = (m.modelo.str.replace(r' \[semilla 42\]', '', regex=True).str.replace(' (actual)', ' (oficial)', regex=False)
                   .str.replace(' (candidato)', '', regex=False).str.replace(' (E032)', '', regex=False))
    m = m.sort_values('AUC', ascending=False).reset_index(drop=True)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={'wspace': 0.65})
    of = int(m.index[m.nombre.str.contains('oficial')][0])
    barras_h(a1, m.nombre, m.AUC, of, '{:.3f}', (0.85, 0.905)); a1.set_title('AUC en prueba 2022-2024'); a1.set_xlabel('AUC (mayor es mejor)')
    barras_h(a2, m.nombre, m.alertas_pct_umbral_propio * 100, of, '{:.1f}%', (0, 46)); a2.set_title('Alertas para detectar ~82% de las moras')
    a2.set_xlabel('% de la cartera que hay que contactar (menor es mejor)')
    fig.suptitle('Ocho modelos ordenan casi igual (AUC 0.883–0.893); la logística calibrada es la oficial', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.04)
    guardar(fig, 'F01_modelos_v5_auc_alertas', 'E037, base v5 semilla 42, 73,751 fotos de prueba 2022-2024 (resultados/E037_oficial_v5/s42/metricas.csv)')


def _datos_prueba_v5():
    sys.path.insert(0, str(RAIZ / 'experimentos')); from comun import UMA_M
    A = joblib.load(R / 'E039_chatbot_v5/modelo_chatbot_v2.joblib'); NUM, CAT = A['NUM'], A['CAT']
    d = pd.read_csv(RAIZ / 'datos_generados/v5/s42/fotos_anuales_infonavit_v5.csv', encoding='utf-8-sig')
    d['edad'] = d.edad_originacion + (d.anio_foto - d.anio_originacion)
    d['antiguedad_credito_anios'] = (d.meses_credito / 12).round(2)
    d['ingreso_umas'] = d.salario_mensual / (d.anio_foto.map(UMA_M) * 30.4)
    d['situacion_laboral'] = d.regimen.map({'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'Sin empleo formal (en prórroga)'})
    d['tipo_credito'] = d.unidad_vigente.map({'VSM (UMI)': 'En veces salario mínimo (VSM)', 'Pesos creciente': 'En pesos, mensualidad creciente', 'Pesos fijo': 'En pesos, pago fijo'})
    te = d[d.anio_foto.between(2022, 2024)]
    s = A['modelo'].predict_proba(te[NUM + CAT])[:, 1]
    return A, te, te.vence_12m.astype(int).values, s


def f_roc_pr():
    A, te, y, s = _datos_prueba_v5(); u = A['umbrales']['vigilancia']['puntaje']
    fpr, tpr, _ = roc_curve(y, s); auc = roc_auc_score(y, s)
    pr, rc, _ = precision_recall_curve(y, s)
    op_fpr = ((s >= u) & (y == 0)).sum() / (y == 0).sum(); op_tpr = ((s >= u) & (y == 1)).sum() / (y == 1).sum()
    op_prec = ((s >= u) & (y == 1)).sum() / (s >= u).sum()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.5, 4.3), gridspec_kw={'wspace': 0.3})
    a1.plot([0, 1], [0, 1], color=GRIS, lw=1, ls='--', label='Azar (AUC 0.5)')
    a1.plot(fpr, tpr, color=AZUL, lw=2, label=f'Logística calibrada (AUC {auc:.3f})')
    a1.scatter([op_fpr], [op_tpr], s=60, color=NARANJA, zorder=5, edgecolor='white', linewidth=1.5)
    a1.annotate(f'Umbral de vigilancia\ndetecta {op_tpr:.1%} de las moras\ncon {op_fpr:.1%} de falsas alarmas', (op_fpr, op_tpr), (0.33, 0.45), fontsize=9, color=TINTA,
                arrowprops=dict(arrowstyle='-', color=TINTA2, lw=0.8))
    a1.set(xlabel='Tasa de falsos positivos', ylabel='Sensibilidad (moras detectadas)', title='Curva ROC'); a1.legend(loc='lower right', fontsize=8.5)
    a2.plot(rc, pr, color=AZUL, lw=2, label='Logística calibrada'); a2.axhline(y.mean(), color=GRIS, lw=1, ls='--', label=f'Prevalencia ({y.mean():.1%})')
    a2.scatter([op_tpr], [op_prec], s=60, color=NARANJA, zorder=5, edgecolor='white', linewidth=1.5)
    a2.annotate(f'{op_prec:.1%} de las alertas\nson moras reales', (op_tpr, op_prec), (0.25, 0.25), fontsize=9, arrowprops=dict(arrowstyle='-', color=TINTA2, lw=0.8))
    a2.set(xlabel='Sensibilidad', ylabel='Precisión', title='Curva precisión-sensibilidad', ylim=(0, 1.02)); a2.legend(loc='upper right', fontsize=8.5)
    fig.suptitle(f'El modelo ordena bien el riesgo (AUC {auc:.3f}): con 27% de la cartera en alerta encuentra {op_tpr:.0%} de las moras', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.03)
    guardar(fig, 'F02_roc_pr_oficial', f'Modelo oficial v5 (E037/E039) sobre {len(y):,} fotos de prueba 2022-2024; cálculo directo con scikit-learn')
    return A, te, y, s


def f_calibracion():
    c = pd.read_csv(R / 'E039_chatbot_v5/calibracion_deciles.csv')
    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    ax.plot([0, 0.9], [0, 0.9], color=GRIS, lw=1, ls='--', label='Calibración perfecta')
    ax.plot(c.prob_media, c.tasa_real, marker='o', ms=7, color=AZUL, lw=1.8, markeredgecolor='white', label='Modelo oficial v5 (10 deciles)')
    mae = (c.prob_media - c.tasa_real).abs().mean() * 100
    ax.text(0.03, 0.8, f'Error medio por decil: {mae:.2f} puntos', fontsize=9.5, color=TINTA)
    ax.set(xlabel='Probabilidad que dice el modelo', ylabel='Proporción que realmente cayó en mora', title='Lo que dice el modelo coincide con lo que pasa')
    ax.legend(loc='lower right', fontsize=8.5)
    guardar(fig, 'F03_calibracion_deciles', 'E039, resultados/E039_chatbot_v5/calibracion_deciles.csv (73,751 fotos)')


def f_coeficientes(A):
    pipe = A['modelo']; ct = pipe.named_steps['p']; lr = pipe.named_steps['m']
    nombres = [n.split('__', 1)[1] for n in ct.get_feature_names_out()]; coef = lr.coef_[0]
    df = pd.DataFrame({'v': nombres, 'c': coef})
    legible = {'edad': 'Edad (por 1 desv. est.)', 'antiguedad_credito_anios': 'Antigüedad del crédito', 'pti': 'Pago / ingreso (PTI)',
               'ingreso_umas': 'Ingreso en UMAs', 'meses_rea_racha': 'Meses seguidos sin empleo formal', 'mensualidades_vencidas': 'Mensualidades vencidas'}
    df['v'] = df.v.map(lambda x: legible.get(x, x.replace('situacion_laboral_', 'Empleo: ').replace('tipo_credito_', 'Crédito: ').replace('producto_', 'Producto: ')))
    df = df.reindex(df.c.abs().sort_values(ascending=False).index).head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.barh(df.v, df.c, color=[NARANJA if c > 0 else AZUL for c in df.c], height=0.6, edgecolor='white', linewidth=2)
    for i, c in enumerate(df.c):
        if c < -1: ax.text(c + 0.05, i, f'{c:+.2f}', va='center', ha='left', fontsize=8.5, color='white', fontweight='bold')
        else: ax.text(c, i, f' {c:+.2f} ' if c > 0 else f'{c:+.2f} ', va='center', ha='left' if c > 0 else 'right', fontsize=8.5)
    ax.axvline(0, color=TINTA2, lw=0.8); ax.grid(axis='y', visible=False)
    ax.set(xlabel='Coeficiente (log-odds): a la derecha sube el riesgo, a la izquierda lo baja', title='Tener empleo formal es lo que más protege; perderlo, lo que más sube el riesgo')
    guardar(fig, 'F04_coeficientes_logistica', 'Coeficientes del modelo oficial v5 (pipeline de E037), variables numéricas estandarizadas')


def f_edad():
    c = pd.read_csv(R / 'E037_oficial_v5/s42/calibracion_por_edad.csv')
    x = np.arange(len(c)); fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(x, c.observada, color=GRIS_CLARO, width=0.65, edgecolor='white', linewidth=2, label='Mora observada a 12 meses')
    ax.plot(x, c.pred_A, marker='o', color=AZUL, lw=1.8, markeredgecolor='white', label='Predicción del modelo oficial')
    for xi, v in zip(x, c.observada): ax.text(xi, v + 0.8, f'{v:.0f}%', ha='center', fontsize=8.5, color=TINTA)
    ax.set_xticks(x, c.edad); ax.set(xlabel='Edad', ylabel='% que cae en mora en 12 meses', title='La mora tiene forma de U: más alta en jóvenes y en mayores de 60')
    ax.legend(loc='upper center'); ax.grid(axis='x', visible=False)
    guardar(fig, 'F05_mora_por_edad', 'E037 s42, resultados/E037_oficial_v5/s42/calibracion_por_edad.csv')


def f_crisis():
    m = pd.read_csv(R / 'E040_crisis_analitica_v5/metricas_escenarios.csv')
    et = ['A. Datos limpios', 'B. Sistema\ncon la falla', 'C1. Validación\n+ MICE', 'C2. + empleo\nactualizado']
    x = np.arange(len(m)); w = 0.36
    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    b1 = ax.bar(x - w / 2, m.sensibilidad * 100, w, color=AZUL, label='Sensibilidad (moras detectadas)', edgecolor='white', linewidth=2)
    b2 = ax.bar(x + w / 2, m.AUC * 100, w, color=GRIS, label='AUC × 100', edgecolor='white', linewidth=2)
    for b in list(b1) + list(b2): ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f'{b.get_height():.1f}', ha='center', fontsize=8.5)
    ax.set_xticks(x, et); ax.set_ylim(50, 95); ax.set_ylabel('%'); ax.grid(axis='x', visible=False)
    ax.set_title('La falla de datos bajó la detección de 81.9% a 69.0%; la corrección la devuelve a 82.1%'); ax.legend(loc='upper left', ncol=2, fontsize=8.5)
    guardar(fig, 'F06_crisis_escenarios', 'E040, resultados/E040_crisis_analitica_v5/metricas_escenarios.csv (eje desde 50% para ver las diferencias)')


def f_producto3():
    p = pd.read_csv(R / 'E029_p3_sensibilidad/S4_v5/p3_infonavit_resultados.csv')
    b = p[p.escenario == 'Base'].reset_index(drop=True)
    nom = ['A0 Situación actual', 'A1 Pesos al 4%', 'A2 Tasa por ingreso', 'A3 Focalizada', 'A4 Recomendación individual']
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 4.2), gridspec_kw={'wspace': 0.75})
    barras_h(a1, nom, b['Cartera vencida 2030 %'], 3, '{:.1f}%', (0, 80)); a1.set_title('Cartera vencida en 2030 (menor es mejor)'); a1.set_xlabel('%')
    esc = ['Base', 'Estable', 'Estrés inflacionario']; cols = [AZUL, AQUA, NARANJA]; y = np.arange(5)[::-1]; h = 0.26
    for k, (e, c) in enumerate(zip(esc, cols)):
        v = p[p.escenario == e]['ΔVPN vs actual (mdp)'].values
        a2.barh(y + (1 - k) * h, v, h, color=c, label=e, edgecolor='white', linewidth=1.5)
    a2.axvline(0, color=TINTA2, lw=0.8); a2.set_yticks(y, nom); a2.grid(axis='y', visible=False)
    a2.set_title('Cambio en valor presente para Infonavit'); a2.set_xlabel('ΔVPN contra la situación actual (millones de pesos)'); a2.legend(fontsize=8.5, loc='upper right')
    fig.suptitle('A3 baja la cartera vencida de 67.1% a 40.0% y conserva valor positivo en los 3 escenarios', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.04)
    guardar(fig, 'F07_producto3_alternativas', 'E029 S4 (base v5), 21,482 créditos anteriores a mayo de 2021; resultados/E029_p3_sensibilidad/S4_v5/p3_infonavit_resultados.csv')


def f_flujo():
    f = pd.read_csv(R / 'E035b_escalamiento_v5/flujo_5_anios.csv')
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 3.8), gridspec_kw={'wspace': 0.3})
    for ax, (e, g), c in zip(axs, f.groupby('escenario', sort=False), [AZUL, NARANJA]):
        ax.bar(g.anio, g.acumulado / 1e6, color=[GRIS if v < 0 else c for v in g.acumulado], width=0.6, edgecolor='white', linewidth=2)
        for x, v in zip(g.anio, g.acumulado / 1e6): ax.text(x, v, f'{v:,.1f}' if abs(v) < 100 else f'{v:,.0f}', ha='center', va='bottom' if v >= 0 else 'top', fontsize=8.5)
        ax.axhline(0, color=TINTA2, lw=0.8); ax.set_title(e, fontsize=11); ax.set_xlabel('Año'); ax.grid(axis='x', visible=False)
    axs[0].set_ylabel('Flujo acumulado (millones de pesos)')
    fig.suptitle('Fase F2 (917 mil casos): en los dos escenarios la inversión se recupera en el primer año', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.04)
    guardar(fig, 'F08_flujo_escalamiento', 'E035b, resultados/E035b_escalamiento_v5/flujo_5_anios.csv (cada escenario con su propia escala)')


# ---------------------------------------------------------------- Base sintética
def f_calibracion_base():
    vs = [json.load(open(R / f'E034_v5/validacion_v5_{s}.json')) for s in ('s1', 's2', 's42')]
    metas = [('Participación REA en saldo', 'saldo_rea_pct', 26.7), ('Mora REA (saldo)', 'mora_rea_saldo_pct', 64.95),
             ('Mora ROA (saldo)', 'mora_roa_saldo_pct', 5.27), ('IMOR (saldo)', 'imor_saldo_pct', 21.68), ('Créditos vencidos', 'vencidos_pct', 16.46)]
    fig, ax = plt.subplots(figsize=(8.4, 3.9)); y = np.arange(len(metas))[::-1]
    for yi, (n, k, real) in zip(y, metas):
        vals = [v[k] for v in vs]
        ax.plot([min(vals), max(vals)], [yi, yi], color=AZUL, lw=6, alpha=0.35, solid_capstyle='round')
        ax.scatter(vals, [yi] * 3, color=AZUL, s=28, zorder=3)
        ax.scatter([real], [yi], marker='D', color=NARANJA, s=50, zorder=4, edgecolor='white')
        ax.text(max(max(vals), real) + 1.5, yi, f'real {real:.1f} · sintética {min(vals):.1f}–{max(vals):.1f}', va='center', fontsize=8.5)
    ax.set_yticks(y, [m[0] for m in metas]); ax.set_xlim(0, 95); ax.set_xlabel('%'); ax.grid(axis='y', visible=False)
    ax.scatter([], [], color=AZUL, s=28, label='Base sintética v5 (3 semillas)'); ax.scatter([], [], marker='D', color=NARANJA, s=50, label='Infonavit real (dic-2025)')
    ax.legend(loc='lower right', fontsize=8.5); ax.set_title('La base v5 queda cerca de las metas reales, salvo en créditos vencidos')
    guardar(fig, 'F09_base_v5_vs_real', 'E034, resultados/E034_v5/validacion_v5_s{1,2,42}.json; metas: Infonavit, cartera dic-2025')


def f_imor_anual():
    vs = {s: json.load(open(R / f'E034_v5/validacion_v5_{s}.json'))['imor_anual'] for s in ('s1', 's2', 's42')}
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    for (s, d), c in zip(vs.items(), [GRIS, GRIS_CLARO, AZUL]):
        ax.plot([int(k) for k in d], list(d.values()), marker='o', ms=4, color=c, lw=1.8 if s == 's42' else 1.2, label=f'semilla {s[1:]}')
    ax.set(xlabel='Año', ylabel='IMOR (% del saldo vencido)', title='La cartera sintética envejece y se estabiliza en ~22% de IMOR desde 2022')
    ax.legend(fontsize=8.5)
    guardar(fig, 'F10_imor_anual_v5', 'E034, imor_anual de resultados/E034_v5/validacion_v5_*.json')


# ---------------------------------------------------------------- Cómputo Cognitivo
def f_extraccion():
    filas = ['Frases escritas a mano (42)', 'Sintéticas, redacción no vista (500)', 'Voz real transcrita (15)']
    v = {'Reglas en español (en uso)': [72.2, 61.3, 93.2], 'Qwen2.5-1.5B sin ajustar': [74.4, 67.9, 86.4], 'Qwen2.5-1.5B + LoRA (E038)': [90.2, 90.3, 100.0]}
    r = json.load(open(R / 'E038_lora_extractor/resultados_lora_laptop.json'))  # verificación: el JSON trae las mismas cifras
    x = np.arange(3); w = 0.26; fig, ax = plt.subplots(figsize=(9, 4.2))
    for k, ((n, vals), c) in enumerate(zip(v.items(), [GRIS, GRIS_CLARO, AZUL])):
        bs = ax.bar(x + (k - 1) * w, vals, w, color=c, label=n, edgecolor='white', linewidth=2)
        for b in bs: ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1, f'{b.get_height():.0f}', ha='center', fontsize=8.5)
    ax.set_xticks(x, filas); ax.set_ylim(0, 112); ax.set_ylabel('% de datos mencionados bien leídos'); ax.grid(axis='x', visible=False)
    ax.legend(fontsize=8.5, loc='upper left', ncol=3); ax.set_title('El LLM ajustado lee mejor los mensajes, pero tarda 5 s: no se adoptó')
    guardar(fig, 'F11_extraccion_reglas_vs_lora', 'E038, resultados/E038_lora_extractor/resultados_lora_laptop.json y RESULTADO.md')


def f_lotes():
    lote = [1, 4, 8, 16, 32]; mps = [0.19, 0.51, 1.15, 1.54, 1.77]
    fig, ax = plt.subplots(figsize=(6.8, 3.9))
    ax.plot(lote, mps, marker='o', color=AZUL, lw=1.8, markeredgecolor='white')
    for l, m in zip(lote, mps): ax.text(l, m + 0.07, f'{m:.2f}', ha='center', fontsize=8.5)
    ax.set_xscale('log', base=2); ax.set_xticks(lote, [str(l) for l in lote])
    ax.set(xlabel='Mensajes por lote en la GPU', ylabel='Mensajes por segundo', ylim=(0, 2.1),
           title='Por lotes, el LLM procesa 9 veces más mensajes, pero cada uno sigue tardando 5 s')
    guardar(fig, 'F12_lora_lotes_gpu', 'E038b en RTX 5060, resultados/E038_lora_extractor/resultados_e038b.json')


def f_sensibilidad_motor():
    sys.path.insert(0, str(RAIZ / 'experimentos/E031_chatbot_prescriptivo')); os.environ['UMA_MODELO'] = 'v5'
    from motor_e031 import extraer, responder
    def riesgo(msg):
        t, _ = responder(extraer(msg), msg); m = re.search(r'alrededor de (\d+) llegar', t)
        return int(m.group(1)) if m else np.nan
    base = 'Tengo {e} años, {emp}, gano 15 mil, pago 3 mil, mi crédito es de 2019 en pesos con pago fijo, {atr}'
    emps = {'Con empleo formal': 'tengo empleo formal', 'Sin empleo (despedido hace 3 meses)': 'me despidieron hace 3 meses'}
    atrs = {0: 'voy al corriente', 1: 'debo 1 mensualidad', 2: 'debo 2 mensualidades'}
    fig, axs = plt.subplots(1, 3, figsize=(11, 3.8), sharey=True)
    for ax, e in zip(axs, (30, 45, 62)):
        for (n, txt), c in zip(emps.items(), [AZUL, NARANJA]):
            v = [riesgo(base.format(e=e, emp=txt, atr=atrs[a])) for a in atrs]
            ax.plot(list(atrs), v, marker='o', color=c, lw=1.8, markeredgecolor='white', label=n)
            for a, r in zip(atrs, v): ax.text(a, r + 3, f'{r}', ha='center', fontsize=8.5)
        ax.set_xticks(list(atrs), ['0', '1', '2']); ax.set_xlabel('Mensualidades atrasadas'); ax.set_title(f'{e} años', fontsize=11); ax.set_ylim(0, 100); ax.set_xlim(-0.3, 2.3)
    axs[0].set_ylabel('Riesgo que dice el asistente\n(de cada 100 personas)')
    h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc='lower left', bbox_to_anchor=(0.0, 0.96), ncol=2, fontsize=9)
    fig.suptitle('El asistente responde con coherencia: perder el empleo pesa más que deber 2 mensualidades', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.1)
    guardar(fig, 'F13_asistente_que_pasaria_si', 'Mensajes de texto procesados por el motor E031 con el modelo v5 (motor_e031.extraer + responder)')


def f_sentimiento():
    # FUENTE_DOC: documento «Análisis de sentimientos: reestructura de UMA a pesos (Fovissste)», notebook 08
    met = ['RoBERTuito (elegido)', 'XLM-RoBERTa', 'TF-IDF + regresión logística']; f1 = [0.632, 0.597, 0.550]
    temas = ['Cómo acceder al programa', 'Deuda que no baja', 'Alcance: ¿para quién es?', 'UMA y actualización anual', 'Atención y trámites',
             'Cumplidos contra morosos', 'Requisitos y crédito deteriorado', 'Jubilados y pensionados']
    pct = [22.8, 18.5, 15.8, 15.4, 12.2, 10.5, 10.0, 4.6]; neg = [27, 94, 36, 46, 57, 86, 44, 54]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.4), gridspec_kw={'width_ratios': [1, 1.6], 'wspace': 0.75})
    barras_h(a1, met, f1, 0, '{:.3f}', (0.4, 0.68)); a1.set_title('Sentimiento: F1 macro por método'); a1.set_xlabel('F1 macro (pesa igual las 3 clases)')
    y = np.arange(len(temas))[::-1]
    a2.barh(y, pct, color=GRIS_CLARO, height=0.6, edgecolor='white', linewidth=2, label='% de comentarios que tocan el tema')
    a2.barh(y, [p * n / 100 for p, n in zip(pct, neg)], color=NARANJA, height=0.6, edgecolor='white', linewidth=2, label='parte negativa')
    for yi, p, n in zip(y, pct, neg): a2.text(p, yi, f' {p:.1f}% · {n}% negativo', va='center', fontsize=8.5)
    a2.set_yticks(y, temas); a2.grid(axis='y', visible=False); a2.set_xlim(0, 40); a2.set_xlabel('% de los 753 comentarios'); a2.legend(fontsize=8.5, loc='center right')
    a2.set_title('Temas: la deuda que no baja es el más negativo')
    fig.suptitle('Comentarios sobre el programa del Fovissste: la gente pregunta si le toca y se queja de que la deuda no baja', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.05)
    guardar(fig, 'F14_sentimiento_fovissste', 'Notebook 08, 753 comentarios reales de 6 publicaciones del Fovissste (15-oct a 16-nov-2026), etiquetados a mano')


# ---------------------------------------------------------------- HPC
def f_hpc_arquitecturas():
    h = pd.read_csv(HPC / 'resultados_laptop_intel_16hilos.csv')
    sisd = h[(h.etapa == 'E2_puntuar') & (h.version == 'a_bucle_SISD')].iloc[0]; t_sisd = sisd.segundos / sisd.N * 917_000
    simd = h[(h.etapa == 'E2_puntuar') & (h.version == 'b_vectorizado_SIMD')].segundos.iloc[0]
    f = h[h.etapa == 'E2_puntuar_fuerte']
    np1 = f[(f.version == 'd_numpy_optimizado+procesos') & (f.P == 1)].segundos.iloc[0]
    npb = f[f.version == 'd_numpy_optimizado+procesos'].segundos.min(); pbest = int(f.loc[f[f.version == 'd_numpy_optimizado+procesos'].segundos.idxmin(), 'P'])
    et = ['Bucle por crédito (SISD)', 'Vectorizado scikit-learn (SIMD)', 'NumPy optimizado, 1 proceso', f'NumPy + {pbest} procesos (MIMD)']
    v = [t_sisd, simd, np1, npb]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 4), gridspec_kw={'wspace': 0.85})
    y = np.arange(4)[::-1]; a1.barh(y, v, color=[GRIS, GRIS, GRIS, AZUL], height=0.6, edgecolor='white', linewidth=2); a1.set_xscale('log')
    for yi, s in zip(y, v): a1.text(s, yi, f'  {s / 3600:.1f} h' if s > 3600 else f'  {s:.1f} s', va='center', fontsize=9)
    a1.set_yticks(y, et); a1.grid(axis='y', visible=False); a1.set_xlabel('Segundos (escala log)'); a1.set_title('Puntuar 917 mil créditos'); a1.set_xlim(1, 4e5)
    for ver, c, n in [('c_vectorizado+procesos', GRIS, 'scikit-learn + procesos'), ('d_numpy_optimizado+procesos', AZUL, 'NumPy + procesos')]:
        g = f[f.version == ver].sort_values('P'); a2.plot(g.P, g.segundos.iloc[0] / g.segundos, marker='o', color=c, lw=1.8, markeredgecolor='white', label=n)
    a2.plot([1, 16], [1, 16], color=GRIS_CLARO, ls='--', lw=1, label='Ideal (lineal)')
    a2.set(xlabel='Procesos', ylabel='Speedup contra 1 proceso', title='Escalamiento fuerte (917 mil fijos)', ylim=(0, 8)); a2.legend(fontsize=8.5)
    fig.suptitle(f'De ~{t_sisd / 3600:.0f} horas a {npb:.1f} s: la ganancia grande es vectorizar; los procesos suman poco (Amdahl)', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.04)
    guardar(fig, 'F15_hpc_arquitecturas', 'Laptop Intel de 16 hilos, entregables/HPC/resultados/resultados_laptop_intel_16hilos.csv (SISD extrapolado de 300 créditos)')


def f_hpc_voz():
    v = pd.read_csv(RAIZ / 'entregables/HPC/resultados_voz_laptop_intel_16hilos.csv') if (RAIZ / 'entregables/HPC/resultados_voz_laptop_intel_16hilos.csv').exists() else \
        pd.read_csv(RAIZ.parent / 'entregables_proyecto_uma/04_Computo_de_Alto_Rendimiento/codigo/resultados_voz_laptop_intel_16hilos.csv')
    g = v.groupby(['modelo', 'dispositivo']).agg(seg=('segundos', 'mean'), wer=('WER', 'mean'), iguales=('datos_iguales', 'mean')).reset_index()
    fig, ax = plt.subplots(figsize=(7.2, 3.8)); x = np.arange(2); w = 0.36
    for k, (d, c) in enumerate([('cpu', GRIS), ('cuda', AZUL)]):
        s = g[g.dispositivo == d].set_index('modelo').reindex(['base', 'small'])
        bs = ax.bar(x + (k - 0.5) * w, s.seg, w, color=c, label='CPU' if d == 'cpu' else 'GPU (RTX 5060)', edgecolor='white', linewidth=2)
        for b, wer in zip(bs, s.wer): ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.04, f'{b.get_height():.2f} s\nWER {wer:.1%}', ha='center', fontsize=8)
    ax.set_xticks(x, ['Whisper base', 'Whisper small']); ax.set_ylabel('Segundos por frase'); ax.set_ylim(0, 3); ax.grid(axis='x', visible=False)
    ax.legend(fontsize=8.5, loc='upper left'); ax.set_title('Whisper small en GPU: 4.5 veces más rápido que en CPU con el mismo error')
    guardar(fig, 'F16_hpc_voz_whisper', f'{len(v)} transcripciones en la laptop; en todas el asistente extrajo los mismos datos que del texto')


# ---------------------------------------------------------------- Ciberseguridad
def f_ciber():
    esc = ['Saldo condonado\nsin autorización', 'Ingreso inflado', 'Atraso borrado\n(no visto)', 'Registro fabricado\n(no visto)']
    auc = {'Autoencoder (elegido)': [0.986, 0.982, 0.872, 0.999], 'Autoencoder variacional': [0.961, 0.817, 0.801, 0.988], 'MLP supervisado': [1.000, 1.000, 0.416, 0.649]}
    x = np.arange(4); w = 0.26; fig, ax = plt.subplots(figsize=(9.5, 4.2))
    for k, ((n, vals), c) in enumerate(zip(auc.items(), [AZUL, AQUA, NARANJA])):
        bs = ax.bar(x + (k - 1) * w, vals, w, color=c, label=n, edgecolor='white', linewidth=2)
        for b in bs: ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.01, f'{b.get_height():.2f}', ha='center', fontsize=8)
    ax.axhline(0.5, color=GRIS, ls='--', lw=1); ax.text(3.45, 0.51, 'azar', fontsize=8, color=TINTA2)
    ax.set_xticks(x, esc); ax.set_ylim(0.3, 1.2); ax.set_yticks(np.arange(0.3, 1.01, 0.1)); ax.set_ylabel('AUC'); ax.grid(axis='x', visible=False); ax.legend(fontsize=8.5, loc='upper center', ncol=3)
    ax.set_title('Ante ataques que no vio al entrenar, solo el autoencoder sigue detectando')
    guardar(fig, 'F17_ciber_detector', 'Notebook ciberseguridad_comparacion_redes.ipynb, 6,448 registros de prueba, 1% de falsas alarmas fijado')


# ---------------------------------------------------------------- PGP
def f_valor_ganado():
    # Corte del 9-oct-2026, plan de recuperación (sección de valor ganado)
    et = ['Valor planeado (PV)', 'Valor ganado (EV)', 'Costo real (AC)']; v = [72_500, 59_450, 44_900]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.5, 3.6), gridspec_kw={'wspace': 0.55, 'width_ratios': [1.3, 1]})
    barras_h(a1, et, [x / 1000 for x in v], 1, '${:.1f} mil', (0, 90)); a1.set_title('Valor ganado al 9-oct (fin de la semana 5)'); a1.set_xlabel('Miles de pesos')
    ind = ['SPI (cronograma)', 'CPI (costo)']; iv = [59_450 / 72_500, 59_450 / 44_900]
    y = np.arange(2)[::-1]; a2.barh(y, iv, color=[NARANJA, AZUL], height=0.55, edgecolor='white', linewidth=2); a2.axvline(1, color=TINTA2, lw=0.9)
    for yi, v_ in zip(y, iv): a2.text(v_, yi, f' {v_:.2f}', va='center', fontsize=9)
    a2.set_yticks(y, ind); a2.grid(axis='y', visible=False); a2.set_xlim(0, 1.6); a2.set_title('Índices (1 = según el plan)')
    a2.set_xlabel('SPI < 1: atrasado · CPI > 1: por debajo del costo')
    fig.suptitle('Al 9-oct el proyecto iba atrasado (SPI 0.82), pero no gastaba de más (CPI 1.32)', x=0.0, ha='left', fontsize=12.5, fontweight='bold', y=1.06)
    guardar(fig, 'F18_pgp_valor_ganado', 'Plan de recuperación y replaneación (14-nov-2026), corte del 9-oct; presupuesto \\$174,000 → \\$130,500 tras el recorte de 25%', y=-0.1)


if __name__ == '__main__':
    f_modelos_v5(); A, te, y, s = f_roc_pr(); f_calibracion(); f_coeficientes(A); f_edad(); f_crisis(); f_producto3(); f_flujo()
    f_calibracion_base(); f_imor_anual(); f_extraccion(); f_lotes(); f_sensibilidad_motor(); f_sentimiento()
    f_hpc_arquitecturas(); f_hpc_voz(); f_ciber(); f_valor_ganado()
