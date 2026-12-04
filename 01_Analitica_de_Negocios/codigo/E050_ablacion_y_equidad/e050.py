# E050: (a) ¿Qué AUC queda sin las variables "casi mecánicas" (atrasos y meses sin empleo)? (b) Equidad por grupo:
# calibración, sensibilidad y falsos positivos por sexo, edad e ingreso, con el modelo oficial (E037: entrena 2017-2020, umbral en 2021, prueba 2022-2024).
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
OUT = RAIZ / 'resultados/E050_ablacion_y_equidad'; OUT.mkdir(parents=True, exist_ok=True)
res = {'NUM': NUM, 'CAT': CAT, 'semillas': {}}
filas_abl, filas_eq = [], []
for sem in ('s42', 's7', 's123'):
    pth = RAIZ / f'datos_generados/v5/{sem}/fotos_anuales_infonavit_v5.csv'
    if not pth.exists(): continue
    f = pd.read_csv(pth, encoding='utf-8-sig')
    f['edad'] = f.edad_originacion + (f.anio_foto - f.anio_originacion)
    f['antiguedad_credito_anios'] = (f.meses_credito / 12).round(2)
    f['ingreso_umas'] = f.salario_mensual / (f.anio_foto.map(UMA_M) * 30.4)
    f['situacion_laboral'] = f.regimen.map({'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'Sin empleo formal (en prórroga)'})
    f['tipo_credito'] = f.unidad_vigente.map({'VSM (UMI)': 'En veces salario mínimo (VSM)', 'Pesos creciente': 'En pesos, mensualidad creciente', 'Pesos fijo': 'En pesos, pago fijo'})
    tr, va, te = (f.anio_foto <= 2020).values, (f.anio_foto == 2021).values, f.anio_foto.between(2022, 2024).values
    y = f.vence_12m.values
    def ajusta(num, cat):
        return Pipeline([('p', ColumnTransformer([('n', StandardScaler(), num)] + ([('c', OneHotEncoder(handle_unknown='ignore'), cat)] if cat else []))),
                         ('m', LogisticRegression(max_iter=3000))]).fit(f.loc[tr, num + cat], y[tr])
    variantes = {
        'Modelo oficial (todas las variables)': (NUM, CAT),
        'Sin mensualidades vencidas': ([c for c in NUM if c != 'mensualidades_vencidas'], CAT),
        'Sin meses sin empleo (racha)': ([c for c in NUM if c != 'meses_rea_racha'], CAT),
        'Sin atrasos ni meses sin empleo': ([c for c in NUM if c not in ('mensualidades_vencidas', 'meses_rea_racha')], CAT),
        'Sin atrasos, meses sin empleo ni situación laboral': ([c for c in NUM if c not in ('mensualidades_vencidas', 'meses_rea_racha')], [c for c in CAT if c != 'situacion_laboral']),
    }
    for nombre, (num, cat) in variantes.items():
        mm = ajusta(num, cat); s = mm.predict_proba(f.loc[te, num + cat])[:, 1]
        filas_abl.append({'semilla': sem, 'variante': nombre, 'auc_prueba': roc_auc_score(y[te], s)})
    # Regla sola y modelo dentro de grupos
    sl = (f.situacion_laboral != 'Con empleo formal').values
    filas_abl.append({'semilla': sem, 'variante': 'Regla «sin empleo formal» (0/1)', 'auc_prueba': roc_auc_score(y[te], sl[te].astype(float))})
    # Equidad con el modelo oficial
    m = ajusta(NUM, CAT)
    s_va = m.predict_proba(f.loc[va, NUM + CAT])[:, 1]; u80 = float(np.quantile(s_va[y[va] == 1], 0.20))
    iso = IsotonicRegression(out_of_bounds='clip').fit(s_va, y[va])
    T = f[te].copy(); T['s'] = m.predict_proba(T[NUM + CAT])[:, 1]; T['p'] = iso.predict(T.s); T['al'] = T.s >= u80
    T['g_edad'] = pd.cut(T.edad, [0, 29, 44, 59, 200], labels=['18-29', '30-44', '45-59', '60+'])
    T['g_ing'] = np.where(T.ingreso_umas <= 2.6, '≤ 2.6 UMA', '> 2.6 UMA')
    sexo_col = 'sexo' if 'sexo' in T.columns else None
    dims = [('Edad', 'g_edad'), ('Ingreso', 'g_ing'), ('Empleo', 'situacion_laboral')] + ([('Sexo', sexo_col)] if sexo_col else [])
    for dim, col in dims:
        for g, d in T.groupby(col, observed=True):
            yy = d.vence_12m.values
            filas_eq.append({'semilla': sem, 'dimension': dim, 'grupo': str(g), 'fotos': len(d), 'mora_real_pct': 100 * yy.mean(), 'mora_predicha_pct': 100 * d.p.mean(),
                             'sensibilidad_pct': 100 * d.al[yy == 1].mean() if yy.sum() else np.nan,
                             'falsos_positivos_pct': 100 * d.al[yy == 0].mean() if (yy == 0).sum() else np.nan,
                             'precision_pct': 100 * yy[d.al.values].mean() if d.al.sum() else np.nan,
                             'auc': roc_auc_score(yy, d.s) if 0 < yy.sum() < len(yy) else np.nan})
A = pd.DataFrame(filas_abl); E = pd.DataFrame(filas_eq)
A.to_csv(OUT / 'ablacion_por_semilla.csv', index=False); E.to_csv(OUT / 'equidad_por_semilla.csv', index=False)
a = A.groupby('variante', sort=False).auc_prueba.agg(['mean', 'min', 'max']).round(4)
e = E.groupby(['dimension', 'grupo'], sort=False)[['fotos', 'mora_real_pct', 'mora_predicha_pct', 'sensibilidad_pct', 'falsos_positivos_pct', 'precision_pct', 'auc']].mean().round(2)
a.to_csv(OUT / 'ablacion.csv'); e.to_csv(OUT / 'equidad.csv')
print(a.to_string()); print(e.to_string())
