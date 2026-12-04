# E044 — ¿La brecha SM-UMA aporta al modelo oficial? (requisito del Producto 2)
# Modelo oficial A (logística lineal, 9 variables) contra A + brecha de origen y A + brecha acumulada a la fecha de la foto.
# Misma base v5 (semillas 42, 1 y 2), misma partición temporal y bootstrap pareado por crédito (B=300).
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import NUM, CAT, UMA_M, RAIZ
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

SM = {2016: 73.04, 2017: 80.04, 2018: 88.36, 2019: 102.68, 2020: 123.22, 2021: 141.70, 2022: 172.87, 2023: 207.44, 2024: 248.93, 2025: 278.80}
UMA = dict(UMA_M); UMA[2016] = 73.04
OUT = RAIZ / 'resultados/E044_brecha_en_modelo'; OUT.mkdir(parents=True, exist_ok=True)
res = []
for s in ['s42', 's1', 's2']:
    f = pd.read_csv(RAIZ / f'datos_generados/v5/{s}/fotos_anuales_infonavit_v5.csv', encoding='utf-8-sig')
    f['edad'] = f.edad_originacion + (f.anio_foto - f.anio_originacion)
    f['antiguedad_credito_anios'] = (f.meses_credito / 12).round(2)
    f['ingreso_umas'] = f.salario_mensual / (f.anio_foto.map(UMA_M) * 30.4)
    f['situacion_laboral'] = f.regimen.map({'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'Sin empleo formal (en prórroga)'})
    f['tipo_credito'] = f.unidad_vigente.map({'VSM (UMI)': 'En veces salario mínimo (VSM)', 'Pesos creciente': 'En pesos, mensualidad creciente', 'Pesos fijo': 'En pesos, pago fijo'})
    # brecha de origen: cuántas UMAs vale un salario mínimo el año del otorgamiento
    f['brecha_origen'] = f.anio_originacion.map(SM) / f.anio_originacion.map(UMA)
    # brecha acumulada a la fecha de la foto (sin información futura): crecimiento del SM entre crecimiento de la UMA
    f['brecha_acum_foto'] = (f.anio_foto.map(SM) / f.anio_originacion.map(SM)) / (f.anio_foto.map(UMA) / f.anio_originacion.map(UMA))
    tr, te = (f.anio_foto <= 2020).values, (f.anio_foto >= 2022).values
    y = f.vence_12m.values; ids = f.id_credito.values[te]
    def pipe(num):
        return Pipeline([('p', ColumnTransformer([('n', StandardScaler(), num), ('c', OneHotEncoder(handle_unknown='ignore'), CAT)])),
                         ('m', LogisticRegression(max_iter=3000, C=1.0))])
    specs = {'A oficial': NUM, 'A + brecha de origen': NUM + ['brecha_origen'], 'A + brecha acumulada': NUM + ['brecha_acum_foto'],
             'A con brecha acumulada en lugar de antigüedad': [c for c in NUM if c != 'antiguedad_credito_anios'] + ['brecha_acum_foto']}
    sc = {k: pipe(v).fit(f.loc[tr, v + CAT], y[tr]).predict_proba(f.loc[te, v + CAT])[:, 1] for k, v in specs.items()}
    corr = float(np.corrcoef(f.brecha_acum_foto, f.antiguedad_credito_anios)[0, 1])
    rng = np.random.default_rng(42); u = np.unique(ids); pos = {c: np.where(ids == c)[0] for c in u}
    B = 300; boots = []
    for _ in range(B):
        idx = np.concatenate([pos[c] for c in rng.choice(u, len(u))]); yy = y[te][idx]
        boots.append({k: roc_auc_score(yy, v[idx]) for k, v in sc.items()})
    bt = pd.DataFrame(boots)
    for k in specs:
        d = bt[k] - bt['A oficial']
        res.append({'semilla': s, 'modelo': k, 'AUC': round(roc_auc_score(y[te], sc[k]), 4),
                    'dif_AUC': round(float(d.mean()), 4), 'IC95_inf': round(float(d.quantile(.025)), 4), 'IC95_sup': round(float(d.quantile(.975)), 4),
                    'corr_brecha_antiguedad': round(corr, 3)})
    print(s, 'corr brecha acumulada-antigüedad', round(corr, 3))
r = pd.DataFrame(res); r.to_csv(OUT / 'resultado.csv', index=False); print(r.to_string(index=False))
