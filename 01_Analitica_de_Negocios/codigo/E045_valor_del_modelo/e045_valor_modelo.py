# E045 — ¿Qué agrega el modelo oficial frente a reglas simples y frente al azar? (pregunta del profesor de Analítica)
# Misma partición, variables y modelo que E037 (logística lineal A, base v5 s42). Compara, con el MISMO número de alertas,
# el modelo contra: azar, "todos los sin empleo formal" y "sin empleo o con 1-2 mensualidades vencidas".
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
from sklearn.metrics import roc_auc_score

f = pd.read_csv(RAIZ / 'datos_generados/v5/s42/fotos_anuales_infonavit_v5.csv', encoding='utf-8-sig')
f['edad'] = f.edad_originacion + (f.anio_foto - f.anio_originacion)
f['antiguedad_credito_anios'] = (f.meses_credito / 12).round(2)
f['ingreso_umas'] = f.salario_mensual / (f.anio_foto.map(UMA_M) * 30.4)
f['situacion_laboral'] = f.regimen.map({'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'Sin empleo formal (en prórroga)'})
f['tipo_credito'] = f.unidad_vigente.map({'VSM (UMI)': 'En veces salario mínimo (VSM)', 'Pesos creciente': 'En pesos, mensualidad creciente', 'Pesos fijo': 'En pesos, pago fijo'})
tr, va, te = (f.anio_foto <= 2020).values, (f.anio_foto == 2021).values, (f.anio_foto >= 2022).values
X, y = f[NUM + CAT], f.vence_12m.values
m = Pipeline([('p', ColumnTransformer([('n', StandardScaler(), NUM), ('c', OneHotEncoder(handle_unknown='ignore'), CAT)])),
              ('m', LogisticRegression(max_iter=3000))]).fit(X[tr], y[tr])
s_va, s_te = m.predict_proba(X[va])[:, 1], m.predict_proba(X[te])[:, 1]
iso = IsotonicRegression(out_of_bounds='clip').fit(s_va, y[va]); p_te = iso.predict(s_te)
u80 = float(np.quantile(s_va[y[va] == 1], 0.20))
t = f[te].copy(); t['s'] = s_te; t['p'] = p_te; yt = t.vence_12m.values
prev = yt.mean(); N = len(t)

def fila(nombre, alerta):
    a = alerta.astype(bool); tp = (a & (yt == 1)).sum()
    return {'regla': nombre, 'alertas_pct': 100 * a.mean(), 'sensibilidad_pct': 100 * tp / yt.sum(), 'precision_pct': 100 * tp / max(a.sum(), 1),
            'veces_mejor_que_azar': (tp / max(a.sum(), 1)) / prev}
def top(k):  # el modelo con el mismo número de alertas
    o = np.argsort(-s_te); a = np.zeros(N, bool); a[o[:k]] = True; return a
sin = (t.regimen != 'ROA').values
sin_o_atraso = sin | (t.mensualidades_vencidas.values >= 1)
rng = np.random.default_rng(42)
R = [fila('Azar (moneda) con 27.1% de alertas', rng.random(N) < 0.271),
     fila('Modelo oficial con su umbral (80% de sensibilidad en 2021)', s_te >= u80),
     fila('Regla 1: todos los que no tienen empleo formal', sin), fila('Modelo con el mismo número de alertas que la regla 1', top(sin.sum())),
     fila('Regla 2: sin empleo formal o con 1-2 mensualidades vencidas', sin_o_atraso), fila('Modelo con el mismo número de alertas que la regla 2', top(sin_o_atraso.sum()))]
R = pd.DataFrame(R)
# Dentro de quienes SÍ tienen empleo formal (donde la regla 1 no ve nada)
c = ~sin
auc_con = roc_auc_score(yt[c], s_te[c])
dec = pd.qcut(p_te, 10, labels=False, duplicates='drop')
cal = pd.DataFrame({'decil': dec, 'prob_media_pct': 100 * p_te, 'mora_real_pct': 100 * yt}).groupby('decil').mean().round(1)
# Valor por alerta: cuántas alertas hay que atender para encontrar una mora futura
res = {'prueba_fotos': int(N), 'prevalencia_pct': round(100 * prev, 1), 'AUC': round(roc_auc_score(yt, s_te), 3),
       'AUC_entre_quienes_tienen_empleo_formal': round(auc_con, 3), 'mora_con_empleo_pct': round(100 * yt[c].mean(), 1),
       'mora_sin_empleo_pct': round(100 * yt[sin].mean(), 1),
       'alertas_por_mora_encontrada_modelo': round(1 / (R.precision_pct[1] / 100), 2), 'alertas_por_mora_encontrada_azar': round(1 / prev, 2)}
out = RAIZ / 'resultados/E045_valor_del_modelo'; out.mkdir(parents=True, exist_ok=True)
R.round(1).to_csv(out / 'modelo_contra_reglas.csv', index=False); cal.to_csv(out / 'calibracion_deciles.csv')
(out / 'resumen.json').write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
print(R.round(1).to_string(index=False)); print(json.dumps(res, indent=1, ensure_ascii=False)); print(cal.to_string())
