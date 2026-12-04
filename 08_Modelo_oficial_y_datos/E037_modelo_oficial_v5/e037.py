# E037 — ¿Logística con edad en curva (B) o logística lineal (A) como modelo oficial sobre la base v5? Ver PREREGISTRO.md.
# Uso:  python e037.py --datos s42 --redes 42,1,2 --B 1000     (corrida principal, con redes de referencia)
#       python e037.py --datos s1 --B 300   |   python e037.py --datos s2 --B 300     (robustez, condición 4)
import argparse, json, sys, time, hashlib, os
from pathlib import Path
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '3')
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import NUM, CAT, UMA_M, ece, RAIZ
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder, SplineTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, log_loss

ap = argparse.ArgumentParser(); ap.add_argument('--datos', choices=['s42', 's1', 's2'], default='s42')
ap.add_argument('--redes', default=''); ap.add_argument('--B', type=int, default=1000); a = ap.parse_args()
SHA_ESP = {'s42': 'ac74f76db1ec', 's1': '3369dbe0b4e1', 's2': 'ce2fd9020c4d'}
ruta = RAIZ / f'datos_generados/v5/{a.datos}/fotos_anuales_infonavit_v5.csv'
sha = hashlib.sha256(ruta.read_bytes()).hexdigest(); assert sha.startswith(SHA_ESP[a.datos]), f'SHA inesperado {sha[:12]}'
SAL = RAIZ / f'resultados/E037_oficial_v5/{a.datos}'; SAL.mkdir(parents=True, exist_ok=True)
SPL = ['edad', 'meses_rea_racha']; LIN = [c for c in NUM if c not in SPL]

f = pd.read_csv(ruta, encoding='utf-8-sig')
f['edad'] = f.edad_originacion + (f.anio_foto - f.anio_originacion)
f['antiguedad_credito_anios'] = (f.meses_credito / 12).round(2)
f['ingreso_umas'] = f.salario_mensual / (f.anio_foto.map(UMA_M) * 30.4)
f['situacion_laboral'] = f.regimen.map({'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'Sin empleo formal (en prórroga)'})
f['tipo_credito'] = f.unidad_vigente.map({'VSM (UMI)': 'En veces salario mínimo (VSM)', 'Pesos creciente': 'En pesos, mensualidad creciente',
                                          'Pesos fijo': 'En pesos, pago fijo'})
assert f[NUM + CAT].notna().all().all(), 'Hay faltantes en las 9 variables'
tr, va, te = (f.anio_foto <= 2020).values, (f.anio_foto == 2021).values, (f.anio_foto >= 2022).values
X, y = f[NUM + CAT], f.vence_12m.values; yte = y[te]; ids_te = f.id_credito.values[te]

def pipe_A():
    return Pipeline([('p', ColumnTransformer([('n', StandardScaler(), NUM), ('c', OneHotEncoder(handle_unknown='ignore'), CAT)])),
                     ('m', LogisticRegression(max_iter=3000, C=1.0))])
def pipe_B():
    return Pipeline([('p', ColumnTransformer([('s', SplineTransformer(n_knots=5, degree=3), SPL), ('n', StandardScaler(), LIN),
                                              ('c', OneHotEncoder(handle_unknown='ignore'), CAT)])),
                     ('m', LogisticRegression(max_iter=3000, C=1.0))])

def ajustar(nombre, pipe):
    t0 = time.time(); m = pipe.fit(X[tr], y[tr]); s_va = m.predict_proba(X[va])[:, 1]; s_te = m.predict_proba(X[te])[:, 1]
    iso = IsotonicRegression(out_of_bounds='clip').fit(s_va, y[va]); u80 = float(np.quantile(s_va[y[va] == 1], 0.20))
    print(f'{nombre}: {time.time() - t0:.1f} s', flush=True)
    return m, iso, u80, s_te, iso.predict(s_te)

mA, isoA, uA, sA, pA = ajustar('A lineal', pipe_A())
mB, isoB, uB, sB, pB = ajustar('B curvas', pipe_B())
k = int((sA >= uA).sum())
print(f'[{a.datos}] prueba {te.sum():,} fotos, {yte.sum():,} eventos | presupuesto k (A con su umbral) = {k:,} ({k / te.sum():.1%})', flush=True)

# ---------------- referencias
punt = {'A. Logística lineal (actual)': (sA, pA, uA), 'B. Logística con edad en curva (candidato)': (sB, pB, uB)}
t0 = time.time()
rf = Pipeline([('p', ColumnTransformer([('n', StandardScaler(), NUM), ('c', OneHotEncoder(handle_unknown='ignore'), CAT)])),
               ('m', RandomForestClassifier(n_estimators=300, min_samples_leaf=50, max_features='sqrt', n_jobs=-1, random_state=42))]).fit(X[tr], y[tr])
s_rf_va = rf.predict_proba(X[va])[:, 1]; s_rf = rf.predict_proba(X[te])[:, 1]
punt['Random Forest (E032)'] = (s_rf, IsotonicRegression(out_of_bounds='clip').fit(s_rf_va, y[va]).predict(s_rf), float(np.quantile(s_rf_va[y[va] == 1], 0.20)))
print(f'RF: {time.time() - t0:.1f} s', flush=True)

info_redes = {}
if a.redes:
    from sklearn.neural_network import MLPClassifier
    from xgboost import XGBClassifier
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
    prep = ColumnTransformer([('num', StandardScaler(), NUM), ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CAT)])
    A_tr = prep.fit_transform(X[tr]).astype('float32'); A_va = prep.transform(X[va]).astype('float32'); A_te = prep.transform(X[te]).astype('float32')
    lg = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))
    u80 = lambda s: float(np.quantile(s[y[va] == 1], 0.20))
    for seed in [int(x) for x in a.redes.split(',')]:      # arquitecturas idénticas a E028 / notebook original del equipo
        tf.keras.utils.set_random_seed(seed); np.random.seed(seed); es_val = np.random.default_rng(seed).random(len(A_tr)) < 0.15; t0 = time.time()
        xgb = XGBClassifier(n_estimators=400, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, min_child_weight=20,
                            eval_metric='logloss', random_state=seed, n_jobs=-1).fit(A_tr, y[tr])
        r1 = MLPClassifier(hidden_layer_sizes=(32, 16), activation='relu', solver='adam', learning_rate_init=0.001, alpha=1e-4, batch_size=512,
                           max_iter=200, early_stopping=True, validation_fraction=0.15, n_iter_no_change=10, random_state=seed).fit(A_tr, y[tr])
        paro = lambda: keras.callbacks.EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)
        r2 = keras.Sequential([keras.Input(shape=(A_tr.shape[1],)), layers.Dense(64, activation='relu'), layers.BatchNormalization(), layers.Dropout(0.3),
                               layers.Dense(32, activation='relu'), layers.Dropout(0.2), layers.Dense(16, activation='relu'), layers.Dense(1, activation='sigmoid')])
        r2.compile(optimizer=keras.optimizers.Adam(0.001), loss='binary_crossentropy')
        h2 = r2.fit(A_tr[~es_val], y[tr][~es_val], validation_data=(A_tr[es_val], y[tr][es_val]), epochs=200, batch_size=512, callbacks=[paro()], verbose=0)
        ent = keras.Input(shape=(A_tr.shape[1],)); wide = layers.Dense(1)(ent)
        deep = layers.Dense(64, activation='relu')(ent); deep = layers.Dropout(0.3)(deep); deep = layers.Dense(32, activation='relu')(deep); deep = layers.Dense(1)(deep)
        r3 = keras.Model(ent, layers.Activation('sigmoid')(layers.Add()([wide, deep]))); r3.compile(optimizer=keras.optimizers.Adam(0.001), loss='binary_crossentropy')
        h3 = r3.fit(A_tr[~es_val], y[tr][~es_val], validation_data=(A_tr[es_val], y[tr][es_val]), epochs=200, batch_size=512, callbacks=[paro()], verbose=0)
        P = lambda Z: np.column_stack([r1.predict_proba(Z)[:, 1], r2.predict(Z, verbose=0, batch_size=8192).ravel(), r3.predict(Z, verbose=0, batch_size=8192).ravel()])
        P_va, P_te = P(A_va), P(A_te); meta = LogisticRegression(C=1.0, max_iter=1000).fit(lg(P_va), y[va])
        cand = {'XGBoost': (xgb.predict_proba(A_va)[:, 1], xgb.predict_proba(A_te)[:, 1]), 'Red 1 MLP': (P_va[:, 0], P_te[:, 0]),
                'Red 2 profunda': (P_va[:, 1], P_te[:, 1]), 'Red 3 Wide & Deep': (P_va[:, 2], P_te[:, 2]),
                'Stacking (3 redes + logística)': (meta.predict_proba(lg(P_va))[:, 1], meta.predict_proba(lg(P_te))[:, 1])}
        for nom, (sv, st) in cand.items(): punt[f'{nom} [semilla {seed}]'] = (st, st, u80(sv))
        info_redes[seed] = {'epocas': {'Red 1 MLP': int(r1.n_iter_), 'Red 2 profunda': len(h2.history['loss']), 'Red 3 Wide & Deep': len(h3.history['loss'])},
                            'minutos': round((time.time() - t0) / 60, 1)}
        print(f'redes semilla {seed}: {info_redes[seed]}', flush=True)

# ---------------- métricas
def top_k(s, kk):
    idx = np.argsort(-s, kind='stable')[:kk]; m = np.zeros(len(s), bool); m[idx] = True; return m
def metricas(yy, s, p, kk):
    m = top_k(s, kk); tp = (m & (yy == 1)).sum()
    return {'AUC': roc_auc_score(yy, s), 'PR_AUC': average_precision_score(yy, s), 'Brier': brier_score_loss(yy, p),
            'LogLoss': log_loss(yy, np.clip(p, 1e-6, 1 - 1e-6)), 'ECE': ece(yy, p), 'sens_k': tp / yy.sum(), 'prec_k': tp / kk}
filas = []
for nom, (s, p, u) in punt.items():
    al = s >= u
    filas.append({'modelo': nom, **metricas(yte, s, p, k), 'umbral_propio': u, 'alertas_pct_umbral_propio': al.mean(),
                  'sens_umbral_propio': al[yte == 1].mean(), 'prec_umbral_propio': yte[al].mean()})
T = pd.DataFrame(filas); T.to_csv(SAL / 'metricas.csv', index=False)
pd.set_option('display.width', 250); print(T.round(4).to_string(index=False), flush=True)

# ---------------- bootstrap pareado por crédito (B − A)
ucred, inv = np.unique(ids_te, return_inverse=True)
filas_de = pd.Series(np.arange(len(ids_te))).groupby(inv).apply(np.array).values
rng = np.random.default_rng(2037); D = []
t0 = time.time()
for _ in range(a.B):
    idx = np.concatenate([filas_de[i] for i in rng.integers(0, len(filas_de), len(filas_de))]); kb = max(1, int(round(k * len(idx) / len(yte))))
    mB_, mA_ = metricas(yte[idx], sB[idx], pB[idx], kb), metricas(yte[idx], sA[idx], pA[idx], kb)
    D.append({m: mB_[m] - mA_[m] for m in ['AUC', 'PR_AUC', 'Brier', 'sens_k', 'prec_k']})
D = pd.DataFrame(D); ic = {m: [float(D[m].quantile(.025)), float(D[m].quantile(.975))] for m in D}
puntual = {m: metricas(yte, sB, pB, k)[m] - metricas(yte, sA, pA, k)[m] for m in ['AUC', 'PR_AUC', 'Brier', 'sens_k', 'prec_k']}
print(f'bootstrap B={a.B}: {time.time() - t0:.0f} s', flush=True)

# ---------------- equidad con presupuesto k
g = f.loc[te, ['sexo', 'situacion_laboral', 'tipo_credito']].copy()
g['edad_g'] = pd.cut(f.loc[te, 'edad'], [0, 29, 59, 200], labels=['<30', '30-59', '60+'])
g['ingreso_bajo'] = np.where(f.loc[te, 'ingreso_umas'] <= 2.6, '≤2.6 UMA', '>2.6 UMA'); g['y'] = yte
g['alA'] = top_k(sA, k); g['alB'] = top_k(sB, k); eq = []
for col in ['sexo', 'situacion_laboral', 'tipo_credito', 'edad_g', 'ingreso_bajo']:
    for v, d in g.groupby(col, observed=True):
        ev = d[d.y == 1]
        eq.append({'variable': col, 'grupo': str(v), 'fotos': len(d), 'eventos': len(ev), 'tasa_mora': d.y.mean(),
                   'sens_A': ev.alA.mean() if len(ev) else np.nan, 'sens_B': ev.alB.mean() if len(ev) else np.nan,
                   'alertas_A_pct': d.alA.mean(), 'alertas_B_pct': d.alB.mean()})
EQ = pd.DataFrame(eq); EQ['dif_sens_pp'] = (EQ.sens_B - EQ.sens_A) * 100; EQ.to_csv(SAL / 'equidad_presupuesto_k.csv', index=False)
print(EQ.round(3).to_string(index=False), flush=True)

# ---------------- interpretabilidad de B: contribuciones exactas por variable y curvas de efecto
prepB, lrB = mB.named_steps['p'], mB.named_steps['m']; nombres = prepB.get_feature_names_out()
def var_de(n):
    n = n.split('__', 1)[1]
    for c in SPL:
        if n.startswith(c + '_sp_'): return c
    return next((c for c in CAT if n.startswith(c + '_')), n)
grupo = np.array([var_de(n) for n in nombres]); assert set(grupo) == set(NUM + CAT), set(grupo)
Ztr = prepB.transform(X[tr].sample(5000, random_state=1)); Ztr = np.asarray(Ztr.todense() if hasattr(Ztr, 'todense') else Ztr); fondo = Ztr.mean(0)
Zc = prepB.transform(X[te].sample(2000, random_state=2)); Zc = np.asarray(Zc.todense() if hasattr(Zc, 'todense') else Zc)
contrib = (Zc - fondo) * lrB.coef_[0]
por_var = pd.DataFrame({v: contrib[:, grupo == v].sum(1) for v in NUM + CAT})
logit_caso = Zc @ lrB.coef_[0] + lrB.intercept_[0]; logit_fondo = fondo @ lrB.coef_[0] + lrB.intercept_[0]
err_aditivo = float(np.abs(por_var.sum(1).values - (logit_caso - logit_fondo)).max())
print(f'Contribuciones por variable: error máximo de aditividad = {err_aditivo:.2e}', flush=True)
curvas = []
for c, grid in [('edad', np.arange(20, 81)), ('meses_rea_racha', np.arange(0, 61))]:
    base = X[tr].iloc[[0]].copy()
    rows = pd.concat([base] * len(grid), ignore_index=True); rows[c] = grid
    Zg = prepB.transform(rows); Zg = np.asarray(Zg.todense() if hasattr(Zg, 'todense') else Zg)
    efecto = ((Zg - fondo)[:, grupo == c] * lrB.coef_[0][grupo == c]).sum(1)
    mA_ = mA.named_steps; za = mA_['p'].transform(rows); za = np.asarray(za.todense() if hasattr(za, 'todense') else za)
    fa = mA_['p'].transform(X[tr].sample(5000, random_state=1)); fa = np.asarray(fa.todense() if hasattr(fa, 'todense') else fa).mean(0)
    na = mA_['p'].get_feature_names_out(); ja = [i for i, n in enumerate(na) if n == f'n__{c}']
    efecto_A = ((za - fa)[:, ja] * mA_['m'].coef_[0][ja]).sum(1)
    curvas += [{'variable': c, 'valor': int(v), 'efecto_logit_B': float(e), 'efecto_logit_A': float(ea), 'razon_momios_B': float(np.exp(e))}
               for v, e, ea in zip(grid, efecto, efecto_A)]
CV = pd.DataFrame(curvas); CV.to_csv(SAL / 'curvas_efecto.csv', index=False)
obs_edad = (pd.Series(yte).groupby(pd.cut(f.loc[te, 'edad'], [17, 29, 39, 49, 59, 99], labels=['<30', '30-39', '40-49', '50-59', '60+']).values,
            observed=True).mean() * 100).round(1)

# ---------------- regla
regla = {'1_dAUC_li>0.005': ic['AUC'][0] > 0.005, '2_dSens_li>0': ic['sens_k'][0] > 0, '3_dBrier_ls<=0': ic['Brier'][1] <= 0,
         '5_ningun_grupo_pierde_>5pp': bool((EQ.dif_sens_pp.dropna() >= -5).all())}
res = {'datos': a.datos, 'sha_datos': sha[:12], 'k_presupuesto': k, 'fotos_prueba': int(te.sum()), 'eventos_prueba': int(yte.sum()),
       'umbral_A': uA, 'umbral_B': uB, 'prob_calibrada_en_umbral_A': float(isoA.predict([uA])[0]), 'prob_calibrada_en_umbral_B': float(isoB.predict([uB])[0]),
       'dif_B_menos_A': puntual, 'ic95': ic, 'B': a.B, 'regla': regla, 'cumple_1_2_3_5': all(regla.values()),
       'error_aditividad_contribuciones': err_aditivo, 'mora_observada_por_edad_prueba_pct': obs_edad.to_dict(), 'redes': info_redes,
       'peor_grupo_equidad': EQ.loc[EQ.dif_sens_pp.idxmin(), ['variable', 'grupo', 'dif_sens_pp']].to_dict()}
json.dump(res, open(SAL / 'resumen.json', 'w'), indent=1, ensure_ascii=False, default=float)
print(json.dumps({kk: res[kk] for kk in ['dif_B_menos_A', 'ic95', 'regla', 'cumple_1_2_3_5', 'umbral_A', 'umbral_B']}, indent=1, default=float))
