# P4 — Tablas para el dashboard de Power BI (6 preguntas guía), con la base v5 y los resultados oficiales.
# Una tabla por visual; todo en CSV UTF-8 (con BOM para que Power BI/Excel lean bien los acentos).
# Uso: python construir_datos_p4.py   → entregables/dashboard_p4/datos/*.csv
import hashlib, json
from pathlib import Path
import numpy as np, pandas as pd
RAIZ = Path(__file__).resolve().parents[2]; R = RAIZ / 'resultados'
SAL = RAIZ / 'entregables/dashboard_p4/datos'; SAL.mkdir(parents=True, exist_ok=True)
def guarda(df, nombre): df.to_csv(SAL / f'{nombre}.csv', index=False, encoding='utf-8-sig'); print(f'{nombre}: {len(df)} filas')

rb = RAIZ / 'datos_generados/v5/s42/base_sintetica_infonavit_cdmx_2017_2025_v5.csv'
rf = RAIZ / 'datos_generados/v5/s42/fotos_anuales_infonavit_v5.csv'
for r, e in [(rb, None), (rf, 'ac74f76db1ec')]:
    if e: assert hashlib.sha256(r.read_bytes()).hexdigest().startswith(e)
b = pd.read_csv(rb, encoding='utf-8-sig'); a = b[b.regimen_actual != 'Liquidado'].copy()     # cartera activa a dic-2025
UMA_D = {2017: 75.49, 2018: 80.60, 2019: 84.49, 2020: 86.88, 2021: 89.62, 2022: 96.22, 2023: 103.74, 2024: 108.57, 2025: 113.14, 2026: 117.31}
SM_D = {2017: 80.04, 2018: 88.36, 2019: 102.68, 2020: 123.22, 2021: 141.70, 2022: 172.87, 2023: 207.44, 2024: 248.93, 2025: 278.80, 2026: 315.04}
imor = lambda d: d.saldo_actual[d.cartera_vencida == 1].sum() / d.saldo_actual.sum() * 100

# ---------------------------------------------------------------- P1 ¿Cuál es el problema?
kp = [
 ('P1', 'Créditos Infonavit en la CDMX (base sintética v5, activos a dic-2025)', len(a), 'número', 'Base sintética v5 (E034), calibrada con cifras reales'),
 ('P1', 'Mora del Infonavit, % del saldo (real, dic-2025)', 21.68, '%', 'Infonavit, estados financieros dic-2025'),
 ('P1', 'Mora en la base sintética v5, % del saldo', round(imor(a), 2), '%', 'Base v5; no se usó para calibrar'),
 ('P1', 'Mora de la banca en vivienda (sept-2023)', 2.6, '%', 'Banxico'),
 ('P1', 'Mora en el INVI (FIDERE, nov-2025)', 83.0, '%', 'Excélsior con datos de FIDERE, 22-dic-2025'),
 ('P1', 'Mora con empleo formal (real, dic-2025)', 5.27, '%', 'Infonavit, dic-2025'),
 ('P1', 'Mora sin empleo formal (real, dic-2025)', 64.95, '%', 'Infonavit, dic-2025'),
 ('P1', 'Casos de cobros excesivos que cita el problema', 917000, 'número', 'Planteamiento del problema prototípico'),
 ('P1', 'Crecimiento del salario mínimo 2017-2026', round(SM_D[2026] / SM_D[2017] * 100 - 100, 1), '%', 'CONASAMI'),
 ('P1', 'Crecimiento de la UMA 2017-2026', round(UMA_D[2026] / UMA_D[2017] * 100 - 100, 1), '%', 'INEGI'),
]
KP = pd.DataFrame(kp, columns=['pregunta', 'indicador', 'valor', 'unidad', 'fuente'])
guarda(pd.DataFrame({'anio': list(SM_D), 'salario_minimo_diario': list(SM_D.values()), 'uma_diaria': [UMA_D[y] for y in SM_D],
                     'indice_salario_minimo': [round(SM_D[y] / SM_D[2017] * 100, 1) for y in SM_D],
                     'indice_uma': [round(UMA_D[y] / UMA_D[2017] * 100, 1) for y in SM_D]}), 'p1_salario_minimo_vs_uma')
v = json.load(open(R / 'E034_v5/validacion_v5_s42.json'))
guarda(pd.DataFrame([('Mora total (% del saldo)', 21.68, v['imor_saldo_pct'], 'No (prueba de validación)'),
                     ('Mora con empleo formal', 5.27, v['mora_roa_saldo_pct'], 'Sí'),
                     ('Mora sin empleo formal', 64.95, v['mora_rea_saldo_pct'], 'Sí'),
                     ('Saldo de personas sin empleo formal (% del total)', 26.7, v['saldo_rea_pct'], 'Sí'),
                     ('Créditos en cartera vencida (%)', 16.46, v['vencidos_pct'], 'No (limitación: la v5 lo sobreestima)')],
                    columns=['indicador', 'infonavit_real_dic2025', 'sintetica_v5', 'se_uso_para_calibrar']), 'p1_real_vs_sintetica')
guarda(pd.DataFrame({'anio': [int(k) for k in v['imor_anual']], 'mora_pct_saldo_v5': list(v['imor_anual'].values())}), 'p1_mora_por_anio_v5')

# ---------------------------------------------------------------- P2 ¿Dónde se concentra?
a['grupo_edad'] = pd.cut(a.edad_actual, [17, 29, 39, 49, 59, 120], labels=['18-29', '30-39', '40-49', '50-59', '60 o más']).astype(str)
a['ingreso_uma'] = a.salario_mensual_actual / (UMA_D[2025] * 30.4)
a['grupo_ingreso'] = pd.cut(a.ingreso_uma, [0, 2.6, 5, 10, 1e9], labels=['Hasta 2.6 UMA', '2.6 a 5 UMA', '5 a 10 UMA', 'Más de 10 UMA']).astype(str)
a['situacion_laboral'] = a.regimen_actual.map({'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'En prórroga'})
a['tipo_credito'] = a.unidad_actual.map({'Pesos (pago fijo NECP)': 'Pesos, pago fijo (2021+)', 'Pesos (convertido de VSM, pago fijo)': 'Convertido de VSM a pesos',
                                         'Pesos (mensualidad creciente)': 'Pesos, mensualidad creciente', 'VSM (se actualiza con UMI)': 'Sigue en VSM'})
filas = []
for dim, col in [('Situación laboral', 'situacion_laboral'), ('Grupo de edad', 'grupo_edad'), ('Ingreso', 'grupo_ingreso'), ('Tipo de crédito', 'tipo_credito'),
                 ('Sexo', 'sexo'), ('Producto', 'producto'), ('Año del crédito', 'anio_originacion'), ('Alcaldía', 'alcaldia')]:
    for g, d in a.groupby(col):
        filas.append({'dimension': dim, 'grupo': str(g), 'creditos': len(d), 'creditos_vencidos': int(d.cartera_vencida.sum()),
                      'pct_creditos_vencidos': round(d.cartera_vencida.mean() * 100, 1), 'saldo_mdp': round(d.saldo_actual.sum() / 1e6, 1),
                      'saldo_vencido_mdp': round(d.saldo_actual[d.cartera_vencida == 1].sum() / 1e6, 1), 'mora_pct_saldo': round(imor(d), 1)})
P2 = pd.DataFrame(filas)
ORD = {'Grupo de edad': ['18-29', '30-39', '40-49', '50-59', '60 o más'], 'Ingreso': ['Hasta 2.6 UMA', '2.6 a 5 UMA', '5 a 10 UMA', 'Más de 10 UMA'],
       'Situación laboral': ['Con empleo formal', 'En prórroga', 'Sin empleo formal']}
P2['orden'] = [ORD[d].index(g) if d in ORD else (int(g) if d == 'Año del crédito' else 0) for d, g in zip(P2.dimension, P2.grupo)]
guarda(P2, 'p2_mora_por_grupo')
al = P2[P2.dimension == 'Alcaldía'].drop(columns='dimension').rename(columns={'grupo': 'alcaldia'})
al['ubicacion'] = al.alcaldia + ', Ciudad de México, México'; guarda(al, 'p2_mora_por_alcaldia')
guarda(pd.DataFrame([('Banca (vivienda)', 2.6, 'sept-2023', 'Banxico'), ('Infonavit (nacional)', 21.68, 'dic-2025', 'Infonavit, estados financieros'),
                     ('INVI / FIDERE (CDMX)', 83.0, 'nov-2025', 'Excélsior con datos de FIDERE')],
                    columns=['institucion', 'mora_pct', 'corte', 'fuente']), 'p2_mora_por_institucion')
guarda(pd.DataFrame([('Créditos vigentes', 183000, 'créditos'), ('Créditos en mora', 153000, 'créditos'), ('Saldo total', 34000, 'mdp'),
                     ('Cartera vencida', 11366, 'mdp'), ('Recuperación 2025', 1492, 'mdp')], columns=['indicador', 'valor', 'unidad']), 'p2_invi_fidere')

# ---------------------------------------------------------------- P3 ¿Qué factores se relacionan?
NOM = {'situacion_laboral': 'Situación laboral (empleo formal)', 'meses_rea_racha': 'Meses seguidos sin empleo formal', 'edad': 'Edad',
       'mensualidades_vencidas': 'Mensualidades atrasadas', 'meses_rea_acum': 'Meses sin empleo acumulados', 'pago_mes': 'Pagó el último mes',
       'edad_originacion': 'Edad al originar', 'salario_uma_originacion': 'Ingreso al originar (UMA)', 'brecha_pago_salario': 'Brecha pago/salario',
       'saldo_entre_ingreso_anual': 'Saldo entre ingreso anual', 'plazo_meses': 'Plazo', 'pti': 'Mensualidad / ingreso', 'ingreso_umas': 'Ingreso (UMA)',
       'antiguedad_credito_anios': 'Antigüedad del crédito', 'tipo_credito': 'Tipo de crédito', 'producto': 'Producto'}
imp = pd.read_csv(R / 'E032_random_forest_variables/v5/importancia_permutacion.csv').head(10)
imp['factor'] = imp.variable.map(NOM).fillna(imp.variable); imp['caida_auc_puntos'] = (imp.caida_AUC * 100).round(2)
imp['esta_en_el_modelo'] = np.where(imp.en_el_modelo_oficial, 'Sí', 'No')
guarda(imp[['factor', 'caida_auc_puntos', 'esta_en_el_modelo']], 'p3_importancia_factores')
f = pd.read_csv(rf, encoding='utf-8-sig'); te = f[f.anio_foto >= 2022].copy()
te['situacion'] = te.regimen.map({'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'En prórroga'})
te['meses_sin'] = pd.cut(te.meses_rea_racha, [-1, 0, 6, 12, 24, 999], labels=['0', '1-6', '7-12', '13-24', 'Más de 24']).astype(str)
te['atraso'] = te.mensualidades_vencidas.clip(upper=2).map({0: '0', 1: '1', 2: '2'})
te['pti_g'] = pd.cut(te.pti, [-1, .1, .2, .3, 99], labels=['Hasta 10%', '10-20%', '20-30%', 'Más de 30%']).astype(str)
fac = []
for dim, col, orden in [('Situación laboral', 'situacion', None), ('Meses seguidos sin empleo', 'meses_sin', ['0', '1-6', '7-12', '13-24', 'Más de 24']),
                        ('Mensualidades atrasadas hoy', 'atraso', ['0', '1', '2']), ('Mensualidad / ingreso', 'pti_g', ['Hasta 10%', '10-20%', '20-30%', 'Más de 30%'])]:
    for i, (g, d) in enumerate(te.groupby(col)):
        fac.append({'factor': dim, 'grupo': g, 'orden': (orden.index(g) if orden else i), 'fotos': len(d), 'cae_en_mora_12m_pct': round(d.vence_12m.mean() * 100, 1)})
edad = pd.read_csv(R / 'E037_oficial_v5/s42/calibracion_por_edad.csv')
for i, r in edad[edad.edad != '70+'].reset_index().iterrows():
    fac.append({'factor': 'Edad', 'grupo': r.edad, 'orden': i, 'fotos': int(r.fotos), 'cae_en_mora_12m_pct': r.observada})
guarda(pd.DataFrame(fac), 'p3_mora_por_factor')
edad = edad[edad.edad != '70+'].rename(columns={'observada': 'mora_observada_pct', 'pred_A': 'modelo_oficial_pct', 'pred_B': 'modelo_edad_en_curva_pct'})
edad['orden'] = range(len(edad)); guarda(edad[['edad', 'orden', 'fotos', 'mora_observada_pct', 'modelo_oficial_pct', 'modelo_edad_en_curva_pct']], 'p3_edad_observada_vs_modelo')
M = pd.read_csv(R / 'E037_oficial_v5/s42/metricas.csv'); M['grupo'] = M.modelo.str.replace(r' \[semilla \d+\]', '', regex=True)
M = M.groupby('grupo', sort=False)[['AUC', 'alertas_pct_umbral_propio', 'sens_umbral_propio', 'prec_umbral_propio', 'Brier']].mean().reset_index()
M.columns = ['modelo', 'auc', 'alertas_pct', 'detecta_pct', 'precision_pct', 'brier']
for c in ['alertas_pct', 'detecta_pct', 'precision_pct']: M[c] = (M[c] * 100).round(1)
M['auc'] = M.auc.round(3); M['brier'] = M.brier.round(4)
M['papel'] = M.modelo.map(lambda m: 'Oficial' if m.startswith('A.') else 'Candidato (E037)' if m.startswith('B.') else 'Red neuronal' if 'Red' in m or 'Stacking' in m else 'Referencia')
guarda(M, 'p3_comparacion_modelos')

# ---------------------------------------------------------------- P4 ¿Qué escenarios se analizaron?  /  P5 ¿Qué alternativa se recomienda?
E = pd.read_csv(R / 'E029_p3_sensibilidad/S4_v5/p3_infonavit_resultados.csv')
E.columns = ['escenario', 'alternativa', 'pti_inicial_mediano_pct', 'pago_mayor_25_pct', 'liquidan_en_plazo_pct', 'cartera_vencida_2030_pct', 'vp_cobranza_mdp',
             'quita_mdp', 'saldo_liberado_final_mdp', 'delta_vpn_mdp', 'costo_por_credito']
E['codigo'] = E.alternativa.str[:2]; E['recomendada'] = np.where(E.codigo == 'A3', 'Sí', 'No')
guarda(E, 'p4_escenarios_alternativas')
G = pd.read_csv(R / 'E029_p3_sensibilidad/S4_v5/p3_infonavit_impacto_grupo.csv')
G.columns = ['grupo', 'alternativa', 'creditos', 'pti_pct', 'liquida_pct', 'cartera_vencida_2030_pct']; G['codigo'] = G.alternativa.str[:2]
guarda(G, 'p4_impacto_por_grupo')
guarda(pd.DataFrame([
 ('Base', 'Salarios y UMA crecen como en 2017-2025'), ('Estable', 'Salarios crecen un poco más que la UMA'),
 ('Estrés inflacionario', 'UMA y tasas suben más que los salarios')], columns=['escenario', 'descripcion']), 'p4_escenarios_descripcion')
guarda(pd.DataFrame([
 ('A0', 'Situación actual', 'Sin cambios', 'No'),
 ('A1', 'Pesos al 4%', 'Convertir todo a pesos con tasa fija de 4%', 'No: el Infonavit pierde valor (ΔVPN negativo en los 3 escenarios)'),
 ('A2', 'Tasa por ingreso + plazo + pago ≤ 25%', 'Reestructura general con la tabla de tasas 2026, plazo hasta 30 años y tope de 25% del ingreso', 'No: la mora en 2030 sigue en 60%'),
 ('A3', 'Focalizada', 'A2 + tope de 20% y condonación de lo impagable solo para vulnerables (≤2.6 UMA, 60 años o más, o sin empleo formal), créditos anteriores a 2021',
  'Sí: menor mora en 2030 (40%) y ΔVPN positivo en los 3 escenarios'),
 ('A4', 'Recomendación individual', 'Elegir caso por caso la mejor alternativa', 'No como política: requiere revisión individual de cada crédito; sirve como referencia')],
 columns=['codigo', 'alternativa', 'que_es', 'se_recomienda']), 'p5_alternativas')
guarda(pd.DataFrame([
 (1, 'Detectar', 'El modelo de riesgo marca a quién contactar primero', 'Regresión logística calibrada (AUC 0.884 en v5)'),
 (2, 'Orientar', 'El chatbot dice qué apoyo le corresponde a cada persona y qué perfil necesita', 'Reglas E031, voz con Whisper'),
 (3, 'Ofrecer automático', 'Prórroga, Responsabilidad Compartida y Solución Integral se ofrecen sin revisión', 'Programas vigentes del Infonavit'),
 (4, 'Revisar', 'Una persona revisa solo condonaciones y riesgo alto', 'Atención por niveles (E035b)'),
 (5, 'Proteger', 'Aviso contra fraudes y Línea de la Vida en crisis', 'Trámites gratuitos; 800 911 2000')], columns=['paso', 'etapa', 'que_hace', 'como']), 'p5_ruta_de_atencion')

# ---------------------------------------------------------------- P6 ¿Cuál sería su impacto?
Fz = pd.read_csv(R / 'E035b_escalamiento_v5/fases.csv')
guarda(Fz[['fase', 'alcance', 'creditos', 'alertas_al_anio', 'revisores_tiempo_completo', 'costo_total_anio', 'costo_por_credito_anio',
           'ahorro_contacto_anio', 'moras_detectadas_anio', 'moras_a_evitar_para_pagarse']], 'p6_fases_escalamiento')
Fl = pd.read_csv(R / 'E035b_escalamiento_v5/flujo_5_anios.csv'); guarda(Fl, 'p6_flujo_5_anios')
rs = json.load(open(R / 'E035b_escalamiento_v5/resumen.json'))['F2_metricas']
guarda(pd.DataFrame([{'escenario': k, 'roi_5_anios_pct': x['roi_5_anios_pct'], 'break_even_anios': x['break_even_anios'], 'vpn_10pct_mdp': round(x['vpn_10pct'] / 1e6, 1)}
                     for k, x in rs.items()]), 'p6_roi_escenarios')
base = E[E.escenario == 'Base'].set_index('codigo')
kp6 = [('P6', 'Cartera vencida en 2030 sin cambios (A0)', base.loc['A0', 'cartera_vencida_2030_pct'], '%', 'E029 S4 (v5)'),
       ('P6', 'Cartera vencida en 2030 con la alternativa recomendada (A3)', base.loc['A3', 'cartera_vencida_2030_pct'], '%', 'E029 S4 (v5)'),
       ('P6', 'Mejora del valor presente para el Infonavit con A3 (escenario base)', base.loc['A3', 'delta_vpn_mdp'], 'mdp', 'E029 S4 (v5), base CDMX sintética'),
       ('P6', 'Personas con pago mayor a 25% del ingreso: hoy → con A3', f"{base.loc['A0', 'pago_mayor_25_pct']} → {base.loc['A3', 'pago_mayor_25_pct']}", '%', 'E029 S4'),
       ('P6', 'ROI a 5 años del sistema (solo ahorro operativo)', rs['Solo ahorro operativo']['roi_5_anios_pct'], '%', 'E035b (v5), fase de 917 mil casos'),
       ('P6', 'Se recupera la inversión en', round(rs['Solo ahorro operativo']['break_even_anios'] * 12, 1), 'meses', 'E035b (v5)'),
       ('P6', 'Moras que hay que evitar al año para pagar el sistema', Fz.iloc[2].moras_a_evitar_para_pagarse, 'moras', 'E035b (de ' + f"{Fz.iloc[2].moras_detectadas_anio:,.0f} detectadas)"),
       ('P6', 'Costo por crédito al año a escala nacional', Fz.iloc[3].costo_por_credito_anio, 'pesos', 'E035b (v5)')]
KP = pd.concat([KP, pd.DataFrame(kp6, columns=KP.columns)]); KP['valor'] = KP.valor.astype(str)
def _txt(r):                      # texto listo para las tarjetas de Power BI
    try: x = float(r.valor)
    except ValueError: return f'{r.valor}%' if r.unidad == '%' else r.valor
    return {'%': f'{x:.1f}%', 'mdp': f'${x:,.0f} mdp', 'pesos': f'${x:,.2f}', 'meses': f'{x:.0f} meses'}.get(r.unidad, f'{x:,.0f}')
KP['texto'] = KP.apply(_txt, axis=1); guarda(KP, 'kpis')
guarda(pd.DataFrame([
 ('Infonavit, estados financieros dic-2025', 'https://portalmx.infonavit.org.mx'), ('Banxico, indicadores de crédito a la vivienda', 'https://www.banxico.org.mx'),
 ('Excélsior, "Vivienda social está bajo morosidad: Fidere" (22-dic-2025)', 'https://www.excelsior.com.mx/ciudad-de-mexico/vivienda-social-morosidad-fidere'),
 ('CONASAMI, salarios mínimos', 'https://www.gob.mx/conasami'), ('INEGI, UMA', 'https://www.inegi.org.mx/temas/uma/'),
 ('Base sintética Infonavit CDMX v5 (proyecto)', 'Repositorio del proyecto, E034')], columns=['fuente', 'enlace']), 'fuentes')
with pd.ExcelWriter(SAL.parent / 'dashboard_p4_datos.xlsx', engine='openpyxl') as w:      # un solo archivo para Power BI
    for f_ in sorted(SAL.glob('*.csv')): pd.read_csv(f_, encoding='utf-8-sig').to_excel(w, sheet_name=f_.stem[:31], index=False)
print('Listo en', SAL)
