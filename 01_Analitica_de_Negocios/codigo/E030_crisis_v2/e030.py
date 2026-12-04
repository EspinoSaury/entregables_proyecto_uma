# E030 — Incidente crítico de Analítica recreado sobre el MODELO OFICIAL (logística v2 + isotónica, validación temporal).
# La versión entregada (originales/entregados/codigo_crisis) usó XGBoost sobre la base v1 con partición aleatoria 70/30;
# aquí se repite la crisis con el modelo y la partición oficiales para que el informe sea coherente con el resto del proyecto.
# Daños del incidente sobre las fotos de prueba 2022-2024:
#   1) 30% sin ingreso (no al azar: más en ingresos bajos) y 18% sin historial laboral (meses_rea_racha);
#   2) 2% con ingreso de $0 (valor imposible);
#   3) datos externos con 6 meses de atraso: salario, régimen (empleo formal) y racha sin empleo tomados de JUNIO
#      del mismo año (panel mensual real de la simulación), no de diciembre. El atraso en mensualidades es interno y está al día.
# El modelo NO usa monto del crédito ni antigüedad laboral: los montos negativos se reportan como problema de calidad sin efecto.
import sys, json, hashlib
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import cargar, logit_pipe, NUM, CAT, UMA_M, RAIZ, SEED
from sklearn.isotonic import IsotonicRegression
from sklearn.experimental import enable_iterative_imputer  # noqa
from sklearn.impute import IterativeImputer
from sklearn.metrics import roc_auc_score, confusion_matrix, brier_score_loss

SAL = RAIZ / 'resultados/E030_crisis_analitica_v2'; SAL.mkdir(parents=True, exist_ok=True)
f, P, sha = cargar(); tr, va, te = P['tr'], P['va'], P['te']
U = 0.0456089138292617   # umbral de vigilancia oficial (E002)
mod = logit_pipe().fit(f.loc[tr, NUM + CAT], f.vence_12m[tr])
iso = IsotonicRegression(out_of_bounds='clip').fit(mod.predict_proba(f.loc[va, NUM + CAT])[:, 1], f.vence_12m[va])

T = f[te].copy().reset_index(drop=True); y = T.vence_12m.values; n = len(T)
uma_m = T.anio_foto.map(UMA_M).values * 30.4
# ---- registros con 6 meses de atraso (junio del mismo año)
panel = pd.read_parquet(RAIZ / 'originales/trabajo/v2/s_v2/panel_mensual_infonavit_v2.parquet',
                        columns=['id_credito', 'anio', 'mes', 'regimen', 'meses_rea_racha', 'salario_mensual'])
jun = panel[panel.mes == 6].rename(columns={'anio': 'anio_foto', 'regimen': 'reg_jun', 'meses_rea_racha': 'racha_jun', 'salario_mensual': 'sal_jun'})
T = T.merge(jun[['id_credito', 'anio_foto', 'reg_jun', 'racha_jun', 'sal_jun']], on=['id_credito', 'anio_foto'], how='left')
tiene_jun = T.reg_jun.notna().values
ROT = {'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'Sin empleo formal (en prórroga)'}

def preparar(D, salario, regimen, racha):
    X = D[NUM + CAT].copy()
    X['ingreso_umas'] = salario / uma_m
    X['pti'] = np.where(salario > 0, D.mensualidad_pesos.values / np.where(salario > 0, salario, 1), np.nan)
    X['situacion_laboral'] = pd.Series(regimen).map(ROT).values; X['meses_rea_racha'] = racha
    return X

# Verdad actual (datos limpios de diciembre)
X_limpio = T[NUM + CAT].copy()
# Datos desactualizados: junio cuando existe
sal_v = np.where(tiene_jun, T.sal_jun, T.salario_mensual).astype(float)
reg_v = np.where(tiene_jun, T.reg_jun, T.regimen); rac_v = np.where(tiene_jun, T.racha_jun, T.meses_rea_racha).astype(float)
cambio_empleo = (reg_v != T.regimen.values)
# Faltantes no al azar y valores imposibles
rng = np.random.default_rng(SEED)
bajo = (T.ingreso_umas.values <= 2.6)
p_falta = np.where(bajo, 0.62, 0.285)                      # calibrado para ~30% global
falta_ing = rng.random(n) < p_falta
cero_ing = (~falta_ing) & (rng.random(n) < 0.02)
falta_hist = rng.random(n) < 0.18
sal_d = sal_v.copy(); sal_d[falta_ing] = np.nan; sal_d[cero_ing] = 0.0
rac_d = rac_v.copy(); rac_d[falta_hist] = np.nan
X_dan = preparar(T, sal_d, reg_v, rac_d)                   # con NaN
# Sistema actual: todo faltante o imposible se vuelve 0
X_sis = X_dan.copy(); X_sis['ingreso_umas'] = X_sis.ingreso_umas.fillna(0); X_sis['pti'] = X_sis.pti.fillna(0); X_sis['meses_rea_racha'] = X_sis.meses_rea_racha.fillna(0)

# ---- Corrección 1: validación (ingreso <= 0 -> faltante) + MICE entrenado SOLO con 2017-2020
cols_mice = ['ingreso_umas', 'meses_rea_racha', 'salario_uma_originacion', 'pti_originacion', 'edad', 'antiguedad_credito_anios', 'mens_uma', 'rea']
def tabla_mice(D, ingreso, racha, regimen):
    return pd.DataFrame({'ingreso_umas': ingreso, 'meses_rea_racha': racha, 'salario_uma_originacion': D.salario_uma_originacion.values,
                         'pti_originacion': D.pti_originacion.values, 'edad': D.edad.values, 'antiguedad_credito_anios': D.antiguedad_credito_anios.values,
                         'mens_uma': D.mensualidad_pesos.values / (D.anio_foto.map(UMA_M).values * 30.4), 'rea': (pd.Series(regimen) != 'ROA').astype(float).values})
TR = f[tr]
mice = IterativeImputer(max_iter=15, random_state=SEED, sample_posterior=False).fit(tabla_mice(TR, TR.ingreso_umas.values, TR.meses_rea_racha.values.astype(float), TR.regimen.values))
def corregir(sal, rac, reg):
    ing = np.where(sal > 0, sal / uma_m, np.nan)            # validación: $0 es faltante, no cero
    M = pd.DataFrame(mice.transform(tabla_mice(T, ing, rac, reg)), columns=cols_mice)
    ing_i = np.where(np.isnan(ing), np.clip(M.ingreso_umas.values, 0.5, None), ing)
    rac_i = np.where(np.isnan(rac), np.clip(np.round(M.meses_rea_racha.values), 0, None), rac)
    return preparar(T, ing_i * uma_m, reg, rac_i), ing_i
X_c1, ing_imp = corregir(sal_d, rac_d, reg_v)
# ---- Corrección 2: además, empleo y salario actualizados con la fuente de cotización (diciembre)
sal_c2 = T.salario_mensual.values.astype(float).copy(); sal_c2[falta_ing] = np.nan; sal_c2[cero_ing] = 0.0   # siguen faltando los que nunca se capturaron
rac_c2 = T.meses_rea_racha.values.astype(float).copy(); rac_c2[falta_hist] = np.nan
X_c2, _ = corregir(sal_c2, rac_c2, T.regimen.values)

def evaluar(nombre, X):
    s = mod.predict_proba(X[NUM + CAT])[:, 1]; p = iso.predict(s); a = (s >= U).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, a, labels=[0, 1]).ravel()
    return nombre, s, a, {'escenario': nombre, 'AUC': roc_auc_score(y, s), 'Brier': brier_score_loss(y, p), 'sensibilidad': tp / (tp + fn),
                          'especificidad': tn / (tn + fp), 'precision': tp / max(tp + fp, 1), 'alertas_pct': a.mean(), 'VP': int(tp), 'FN_escapan': int(fn), 'FP': int(fp), 'VN': int(tn)}
res = [evaluar('A. Datos limpios (referencia)', X_limpio), evaluar('B. Sistema actual: faltante = 0, datos de junio', X_sis),
       evaluar('C1. Validación + MICE (empleo aún de junio)', X_c1), evaluar('C2. Validación + MICE + empleo actualizado', X_c2)]
M = pd.DataFrame([r[3] for r in res]); M.to_csv(SAL / 'metricas_escenarios.csv', index=False)
alertas = {r[0]: r[2] for r in res}
# ---- aislamiento de cada daño (sobre el sistema actual)
def solo(ing_daño, emp_daño):
    sal = (sal_v if emp_daño else T.salario_mensual.values.astype(float)).copy()
    if ing_daño: sal[falta_ing] = np.nan; sal[cero_ing] = 0.0
    reg = reg_v if emp_daño else T.regimen.values; rac = (rac_v if emp_daño else T.meses_rea_racha.values.astype(float)).copy()
    if ing_daño: rac[falta_hist] = np.nan
    X = preparar(T, sal, reg, rac); X['ingreso_umas'] = X.ingreso_umas.fillna(0); X['pti'] = X.pti.fillna(0); X['meses_rea_racha'] = X.meses_rea_racha.fillna(0)
    return X
aisl = [evaluar('Solo faltantes/ceros convertidos a 0', solo(True, False))[3], evaluar('Solo datos de hace 6 meses', solo(False, True))[3]]
pd.DataFrame(aisl).to_csv(SAL / 'aislamiento_danos.csv', index=False)
# ---- por grupo: % de eventos que se escapan
G = pd.DataFrame({'y': y, 'ingreso_bajo': np.where(bajo, 'Ingreso ≤ 2.6 UMA', 'Ingreso > 2.6 UMA'), 'edad': np.where(T.edad.values >= 60, '60 años o más', 'Menos de 60'),
                  'sexo': T.sexo.values})
filas = []
for col in ['ingreso_bajo', 'edad', 'sexo']:
    for g, d in G.groupby(col):
        ev = d.y == 1
        fila = {'variable': col, 'grupo': g, 'fotos': len(d), 'eventos': int(ev.sum()), 'faltante_ingreso_pct': float(falta_ing[d.index].mean())}
        for nom, a in alertas.items(): fila['escapan_' + nom.split('.')[0]] = float(1 - a[d.index][ev.values].mean())
        filas.append(fila)
pd.DataFrame(filas).to_csv(SAL / 'escapes_por_grupo.csv', index=False)
# ---- calidad de datos y estabilidad de la clasificación
cambian = int((alertas['A. Datos limpios (referencia)'] != alertas['B. Sistema actual: faltante = 0, datos de junio']).sum())
err_imp = np.abs(ing_imp[falta_ing] - T.ingreso_umas.values[falta_ing]) / T.ingreso_umas.values[falta_ing]
grp_mediana = T.assign(i=T.ingreso_umas).groupby('producto').i.transform('median').values[falta_ing]
err_med = np.abs(grp_mediana - T.ingreso_umas.values[falta_ing]) / T.ingreso_umas.values[falta_ing]
calidad = {'fotos_prueba': n, 'eventos': int(y.sum()), 'faltante_ingreso_pct': float(falta_ing.mean()), 'faltante_ingreso_bajo_pct': float(falta_ing[bajo].mean()),
           'faltante_ingreso_resto_pct': float(falta_ing[~bajo].mean()), 'ingreso_cero': int(cero_ing.sum()), 'faltante_historial_pct': float(falta_hist.mean()),
           'empleo_desactualizado': int(cambio_empleo.sum()), 'perdieron_empleo_y_figuran_empleados': int(((reg_v == 'ROA') & (T.regimen.values != 'ROA')).sum()),
           'recuperaron_y_figuran_sin_empleo': int(((reg_v != 'ROA') & (T.regimen.values == 'ROA')).sum()),
           'cambian_de_clasificacion': cambian, 'cambian_pct': cambian / n, 'error_mediano_MICE_pct': float(np.median(err_imp) * 100),
           'error_mediano_mediana_por_producto_pct': float(np.median(err_med) * 100), 'umbral': U, 'sha_datos': sha[:12], 'semilla': SEED}
json.dump(calidad, open(SAL / 'calidad_y_resumen.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps(calidad, indent=1, ensure_ascii=False)); print(M.round(4).to_string(index=False)); print(pd.DataFrame(aisl).round(4).to_string(index=False))
print(pd.read_csv(SAL / 'escapes_por_grupo.csv').round(3).to_string(index=False))
