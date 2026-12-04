# E046b — ¿Sirve el modelo para decidir A QUIÉN darle la reestructura? (pregunta del profesor: cómo se conecta la predicción con la prescripción)
# Con la simulación corregida (E046, con regularización), A3 baja más la mora pero cuesta valor presente, y A2 gana valor pero baja menos la mora.
# A5 = A3 a quien es vulnerable (sin empleo formal, ≤2.6 UMA o 60+) o a quien el modelo oficial alerta (ya vencido o en riesgo a 12 meses);
#      A2 a los demás. Se comparan también las dos mitades por separado: solo el modelo y solo la regla de vulnerabilidad.
# Los resultados de cada crédito bajo A2 y A3 salen de las MISMAS corridas (mismas semillas), igual que A4.
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import NUM, CAT, UMA_M, RAIZ
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression

# 1. Modelo oficial (igual que E037: entrena 2017-2020, calibra y fija umbral en 2021)
f = pd.read_csv(RAIZ / 'datos_generados/v5/s42/fotos_anuales_infonavit_v5.csv', encoding='utf-8-sig')
f['edad'] = f.edad_originacion + (f.anio_foto - f.anio_originacion)
f['antiguedad_credito_anios'] = (f.meses_credito / 12).round(2)
f['ingreso_umas'] = f.salario_mensual / (f.anio_foto.map(UMA_M) * 30.4)
f['situacion_laboral'] = f.regimen.map({'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'Sin empleo formal (en prórroga)'})
f['tipo_credito'] = f.unidad_vigente.map({'VSM (UMI)': 'En veces salario mínimo (VSM)', 'Pesos creciente': 'En pesos, mensualidad creciente', 'Pesos fijo': 'En pesos, pago fijo'})
tr, va = (f.anio_foto <= 2020).values, (f.anio_foto == 2021).values
m = Pipeline([('p', ColumnTransformer([('n', StandardScaler(), NUM), ('c', OneHotEncoder(handle_unknown='ignore'), CAT)])),
              ('m', LogisticRegression(max_iter=3000))]).fit(f.loc[tr, NUM + CAT], f.vence_12m[tr])
s_va = m.predict_proba(f.loc[va, NUM + CAT])[:, 1]; u80 = float(np.quantile(s_va[f.vence_12m[va].values == 1], 0.20))
iso = IsotonicRegression(out_of_bounds='clip').fit(s_va, f.vence_12m[va])

# 2. Puntuar el universo del Producto 3 con su foto a diciembre de 2025
b = pd.read_csv(RAIZ / 'datos_generados/v5/s42/base_sintetica_infonavit_cdmx_2017_2025_v5.csv', encoding='utf-8-sig')
u = b[(b.regimen_actual != 'Liquidado') & (pd.to_datetime(b.fecha_originacion) < '2021-05-21')].copy()
u['edad'] = u.edad_actual; u['antiguedad_credito_anios'] = u.antiguedad_credito_meses / 12; u['pti'] = u.pti_actual
u['ingreso_umas'] = u.salario_mensual_actual / (UMA_M[2025] * 30.4); u['meses_rea_racha'] = u.meses_en_rea_racha_actual
u['situacion_laboral'] = u.regimen_actual.map({'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'Sin empleo formal (en prórroga)'})
u['tipo_credito'] = np.select([u.unidad_actual.str.startswith('VSM'), u.unidad_actual.str.contains('creciente')],
                              ['En veces salario mínimo (VSM)', 'En pesos, mensualidad creciente'], 'En pesos, pago fijo')
ya_vencido = (u.mensualidades_vencidas >= 3).values
X = u[NUM + CAT].copy(); X['mensualidades_vencidas'] = X.mensualidades_vencidas.clip(upper=2)
s = m.predict_proba(X)[:, 1]; u['prob_12m'] = np.where(ya_vencido, 1.0, iso.predict(s))
u['alerta'] = ya_vencido | (s >= u80)
u['vulnerable'] = (u.regimen_actual != 'ROA') | (u.ingreso_hasta_2_6_uma == 1) | (u.edad_actual >= 60)

# 3. Combinar A2 y A3 crédito por crédito
R = pd.read_csv(RAIZ / 'resultados/E046_p3_con_regularizacion/final/por_credito.csv.gz')
A2, A3, A0 = 'A2 Tasa por ingreso + plazo + pago ≤ 25%', 'A3 Focalizada', 'A0 Situación actual'
filas = []
for esc, g in R.groupby('escenario', sort=False):
    w = g.pivot(index='id_credito', columns='alternativa', values=['vp_cobro', 'vencida_2030', 'quita']).loc[u.id_credito]
    al, vu = u.alerta.values, u.vulnerable.values
    for nombre, usa3 in [('A2 para todos', np.zeros(len(u), bool)), ('A3 para todos', np.ones(len(u), bool)),
                         ('Solo el modelo: A3 a quien alerta, A2 al resto', al), ('Solo la regla: A3 a vulnerables, A2 al resto', vu),
                         ('A5: A3 a vulnerables o a quien alerta el modelo, A2 al resto', al | vu)]:
        vp = np.where(usa3, w['vp_cobro'][A3], w['vp_cobro'][A2]); ve = np.where(usa3, w['vencida_2030'][A3], w['vencida_2030'][A2])
        q = np.where(usa3, w['quita'][A3], 0)
        filas.append({'escenario': esc, 'politica': nombre, 'creditos_con_A3_pct': round(100 * usa3.mean(), 1),
                      'cartera_vencida_2030_pct': round(100 * ve.astype(float).mean(), 1),
                      'dVPN_vs_A0_mdp': round((vp.sum() - w['vp_cobro'][A0].sum()) / 1e6, 1), 'quita_mdp': round(q.sum() / 1e6, 1)})
    filas.append({'escenario': esc, 'politica': 'A0 sin cambios', 'creditos_con_A3_pct': 0,
                  'cartera_vencida_2030_pct': round(100 * w['vencida_2030'][A0].astype(float).mean(), 1), 'dVPN_vs_A0_mdp': 0.0, 'quita_mdp': 0.0})
T = pd.DataFrame(filas)
out = RAIZ / 'resultados/E046_p3_con_regularizacion'
T.to_csv(out / 'focalizar_con_modelo.csv', index=False); u[['id_credito', 'prob_12m', 'alerta', 'vulnerable']].to_csv(out / 'puntaje_universo_p3.csv', index=False)
res = {'universo': int(len(u)), 'ya_vencidos_pct': round(100 * ya_vencido.mean(), 1), 'alerta_modelo_pct': round(100 * u.alerta.mean(), 1),
       'A5_con_A3_pct': round(100 * (u.alerta | u.vulnerable).mean(), 1), 'alerta_modelo_entre_no_vencidos_pct': round(100 * (u.alerta & ~ya_vencido).sum() / (~ya_vencido).sum(), 1), 'umbral_score': u80}
(out / 'focalizar_con_modelo_resumen.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
print(json.dumps(res, indent=1, ensure_ascii=False)); print(T.to_string(index=False))
