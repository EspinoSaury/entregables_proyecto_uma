# E039 — Comprueba la regla prerregistrada (PREREGISTRO.md) para pasar el chatbot al modelo oficial v5.
import hashlib, json, os, subprocess, sys
from pathlib import Path
import numpy as np, pandas as pd, joblib
from sklearn.metrics import roc_auc_score
RAIZ = Path(__file__).resolve().parents[2]; SAL = RAIZ / 'resultados/E039_chatbot_v5'
os.environ['UMA_MODELO'] = 'v5'
sys.path.insert(0, str(Path(__file__).resolve().parent)); import motor_v5 as M

A = joblib.load(SAL / 'modelo_chatbot_v2.joblib'); NUM, CAT = A['NUM'], A['CAT']
ruta = RAIZ / 'datos_generados/v5/s42/fotos_anuales_infonavit_v5.csv'
sha = hashlib.sha256(ruta.read_bytes()).hexdigest()[:12]
d = pd.read_csv(ruta, encoding='utf-8-sig')
# Mismas variables derivadas que E037 (e037.py, líneas 26-32)
sys.path.insert(0, str(RAIZ / 'experimentos')); from comun import UMA_M
d['edad'] = d.edad_originacion + (d.anio_foto - d.anio_originacion)
d['antiguedad_credito_anios'] = (d.meses_credito / 12).round(2)
d['ingreso_umas'] = d.salario_mensual / (d.anio_foto.map(UMA_M) * 30.4)
d['situacion_laboral'] = d.regimen.map({'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'Sin empleo formal (en prórroga)'})
d['tipo_credito'] = d.unidad_vigente.map({'VSM (UMI)': 'En veces salario mínimo (VSM)', 'Pesos creciente': 'En pesos, mensualidad creciente',
                                          'Pesos fijo': 'En pesos, pago fijo'})
assert d[NUM + CAT].notna().all().all()
te = d[d.anio_foto.between(2022, 2024)]; y = te.vence_12m.astype(int).values
s = A['modelo'].predict_proba(te[NUM + CAT])[:, 1]; p = A['iso'].predict(s); u = A['umbrales']['vigilancia']['puntaje']
auc = roc_auc_score(y, s); alert = (s >= u).mean(); sens = (s[y == 1] >= u).mean()
c1 = abs(auc - 0.8845) <= 0.001 and abs(alert - 0.2710) <= 0.002 and abs(sens - 0.8195) <= 0.002
dec = pd.qcut(pd.Series(p).rank(method='first'), 10, labels=False)
cal = pd.DataFrame({'p': p, 'y': y, 'dec': dec}).groupby('dec').agg(prob_media=('p', 'mean'), tasa_real=('y', 'mean'), n=('y', 'size'))
mae = (cal.prob_media - cal.tasa_real).abs().mean(); c4 = mae <= 0.01

# 2. Las 19 pruebas de E031 con el motor v5
r = subprocess.run([sys.executable, str(RAIZ / 'experimentos/E031_chatbot_prescriptivo/pruebas_e031.py')], capture_output=True, text=True,
                   env={**os.environ, 'UMA_MODELO': 'v5'}, cwd=RAIZ)
salida = r.stdout + r.stderr; c2 = r.returncode == 0 and '19/19' in salida

# 3. Perfiles fijos (escritos en el prerregistro: solo cambia una variable a la vez)
base = dict(edad=45, antiguedad_credito_anios=8, pti=0.22, ingreso_umas=3.5, meses_rea_racha=0, mensualidades_vencidas=0,
            situacion_laboral='Con empleo formal', tipo_credito='En pesos, mensualidad creciente', producto='Infonavit Total')
def prob(**k):
    x = pd.DataFrame([{**base, **k}])[NUM + CAT]; return float(A['iso'].predict(A['modelo'].predict_proba(x)[:, 1])[0])
P = {'P1 con empleo': prob(), 'P2 sin empleo (6 meses)': prob(situacion_laboral='Sin empleo formal', meses_rea_racha=6),
     'P3 sin atrasos': prob(), 'P4 2 atrasos': prob(mensualidades_vencidas=2),
     'P5 sin empleo 3 meses': prob(situacion_laboral='Sin empleo formal', meses_rea_racha=3),
     'P6 sin empleo 18 meses': prob(situacion_laboral='Sin empleo formal', meses_rea_racha=18)}
c3 = P['P2 sin empleo (6 meses)'] > P['P1 con empleo'] and P['P4 2 atrasos'] > P['P3 sin atrasos']

res = {'datos': 'v5 s42', 'sha_datos': sha, 'artefactos_sha': hashlib.sha256((SAL / 'modelo_chatbot_v2.joblib').read_bytes()).hexdigest()[:12],
       'fotos_prueba': int(len(te)), 'eventos_prueba': int(y.sum()), 'AUC': auc, 'alertas': alert, 'sensibilidad': sens, 'umbral': u,
       'calibracion_mae_deciles': mae, 'perfiles': P, 'pruebas_e031': salida.strip().splitlines()[-1] if salida.strip() else '',
       'regla': {'1_equivalencia': c1, '2_pruebas_E031': c2, '3_coherencia': c3, '4_calibracion': c4}}
res['cumple'] = all(res['regla'].values())
cal.to_csv(SAL / 'calibracion_deciles.csv'); (SAL / 'salida_pruebas_e031_v5.txt').write_text(salida)
json.dump(res, open(SAL / 'resumen_e039.json', 'w'), indent=1, ensure_ascii=False, default=float)
print(json.dumps(res, indent=1, ensure_ascii=False, default=float))
