# E028 — Auditoría del stacking (3 redes + logística) contra la logística v2 oficial. Ver PREREGISTRO.md.
# Uso: python e028.py --base v2 --semillas 42,1,2     |     python e028.py --base v4 --semillas 42
import argparse, json, sys, time, hashlib, os
from pathlib import Path
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '3')
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from comun import logit_pipe, NUM, CAT, UMA_M, ece, RAIZ
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, log_loss
from xgboost import XGBClassifier

ap = argparse.ArgumentParser(); ap.add_argument('--base', choices=['v2', 'v4'], default='v2')
ap.add_argument('--semillas', default='42,1,2'); ap.add_argument('--k_frac', type=float, default=None); ap.add_argument('--B', type=int, default=1000)
a = ap.parse_args()
RUTAS = {'v2': (RAIZ / 'originales/trabajo/v2/s_v2/fotos_anuales_infonavit_v2.csv', '9931922d5630'),
         'v4': (RAIZ / 'datos_generados/v4/s42/fotos_anuales_infonavit_v4.csv', '68304bcd329e')}
ruta, sha_esp = RUTAS[a.base]
sha = hashlib.sha256(ruta.read_bytes()).hexdigest(); assert sha.startswith(sha_esp), f'SHA inesperado {sha[:12]}'
SAL = RAIZ / (f'resultados/E028_auditoria_stacking/{a.base}' + ('' if not a.k_frac else '_kfrac')); SAL.mkdir(parents=True, exist_ok=True)

f = pd.read_csv(ruta, encoding='utf-8-sig')
f['edad'] = f.edad_originacion + (f.anio_foto - f.anio_originacion)
f['antiguedad_credito_anios'] = (f.meses_credito / 12).round(2)
f['ingreso_umas'] = f.salario_mensual / (f.anio_foto.map(UMA_M) * 30.4)
f['situacion_laboral'] = f.regimen.map({'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'Sin empleo formal (en prórroga)'})
f['tipo_credito'] = f.unidad_vigente.map({'VSM (UMI)': 'En veces salario mínimo (VSM)', 'Pesos creciente': 'En pesos, mensualidad creciente',
                                          'Pesos fijo': 'En pesos, pago fijo'})
tr, va, te = (f.anio_foto <= 2020).values, (f.anio_foto == 2021).values, (f.anio_foto >= 2022).values
X, y = f[NUM + CAT], f.vence_12m.values
yte = y[te]; ids_te = f.id_credito.values[te]

# ---------------- Oficial: logística + isotónica 2021 (idéntico a E001/E007)
t0 = time.time()
ofi = logit_pipe().fit(X[tr], y[tr]); s_va = ofi.predict_proba(X[va])[:, 1]; s_te = ofi.predict_proba(X[te])[:, 1]
iso = IsotonicRegression(out_of_bounds='clip').fit(s_va, y[va]); p_ofi = iso.predict(s_te)
t_ofi = time.time() - t0
U_OFI = 0.0456089138292617
k = int((s_te >= U_OFI).sum())   # presupuesto de alertas de la política oficial
if a.k_frac: k = int(round(a.k_frac * te.sum()))   # v4: el umbral de la v2 no se transfiere; se fija la misma proporción de alertas
print(f'[{a.base}] prueba {te.sum():,} fotos, {yte.sum():,} eventos | presupuesto oficial k = {k:,} alertas ({k/te.sum():.1%})', flush=True)

# ---------------- Preprocesamiento del notebook del stacking
prep = ColumnTransformer([('num', StandardScaler(), NUM), ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CAT)])
A_tr = prep.fit_transform(X[tr]).astype('float32'); A_va = prep.transform(X[va]).astype('float32'); A_te = prep.transform(X[te]).astype('float32')
logit = lambda p: np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6)))

def correr_semilla(seed):
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
    tf.keras.utils.set_random_seed(seed); np.random.seed(seed)
    tiempos = {}
    rng = np.random.default_rng(seed); es_val = rng.random(len(A_tr)) < 0.15
    t0 = time.time()
    xgb = XGBClassifier(n_estimators=400, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, min_child_weight=20,
                        eval_metric='logloss', random_state=seed, n_jobs=-1).fit(A_tr, y[tr]); tiempos['XGBoost'] = time.time() - t0
    t0 = time.time()
    r1 = MLPClassifier(hidden_layer_sizes=(32, 16), activation='relu', solver='adam', learning_rate_init=0.001, alpha=1e-4, batch_size=512,
                       max_iter=200, early_stopping=True, validation_fraction=0.15, n_iter_no_change=10, random_state=seed).fit(A_tr, y[tr])
    tiempos['Red 1 MLP'] = time.time() - t0
    paro = lambda: keras.callbacks.EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)
    r2 = keras.Sequential([keras.Input(shape=(A_tr.shape[1],)), layers.Dense(64, activation='relu'), layers.BatchNormalization(), layers.Dropout(0.3),
                           layers.Dense(32, activation='relu'), layers.Dropout(0.2), layers.Dense(16, activation='relu'), layers.Dense(1, activation='sigmoid')])
    r2.compile(optimizer=keras.optimizers.Adam(0.001), loss='binary_crossentropy')
    t0 = time.time(); h2 = r2.fit(A_tr[~es_val], y[tr][~es_val], validation_data=(A_tr[es_val], y[tr][es_val]), epochs=200, batch_size=512, callbacks=[paro()], verbose=0)
    tiempos['Red 2 profunda'] = time.time() - t0
    ent = keras.Input(shape=(A_tr.shape[1],)); wide = layers.Dense(1)(ent)
    deep = layers.Dense(64, activation='relu')(ent); deep = layers.Dropout(0.3)(deep); deep = layers.Dense(32, activation='relu')(deep); deep = layers.Dense(1)(deep)
    r3 = keras.Model(ent, layers.Activation('sigmoid')(layers.Add()([wide, deep])))
    r3.compile(optimizer=keras.optimizers.Adam(0.001), loss='binary_crossentropy')
    t0 = time.time(); h3 = r3.fit(A_tr[~es_val], y[tr][~es_val], validation_data=(A_tr[es_val], y[tr][es_val]), epochs=200, batch_size=512, callbacks=[paro()], verbose=0)
    tiempos['Red 3 Wide & Deep'] = time.time() - t0
    P = lambda A: np.column_stack([r1.predict_proba(A)[:, 1], r2.predict(A, verbose=0, batch_size=8192).ravel(), r3.predict(A, verbose=0, batch_size=8192).ravel()])
    P_va, P_te = P(A_va), P(A_te)
    meta = LogisticRegression(C=1.0, max_iter=1000).fit(logit(P_va), y[va])
    puntajes = {'Oficial: logística + isotónica': (s_te, p_ofi), 'XGBoost': (xgb.predict_proba(A_te)[:, 1],) * 2,
                'Red 1 MLP': (P_te[:, 0],) * 2, 'Red 2 profunda': (P_te[:, 1],) * 2, 'Red 3 Wide & Deep': (P_te[:, 2],) * 2,
                'Stacking (3 redes + logística)': (meta.predict_proba(logit(P_te))[:, 1],) * 2}
    info = {'epocas': {'Red 1 MLP': int(r1.n_iter_), 'Red 2 profunda': len(h2.history['loss']), 'Red 3 Wide & Deep': len(h3.history['loss'])},
            'pesos_meta': dict(zip(['Red 1', 'Red 2', 'Red 3'], meta.coef_[0].round(3).tolist())), 'tiempos_s': {kk: round(v, 1) for kk, v in tiempos.items()}}
    return puntajes, info

def top_k(s, kk):
    idx = np.argsort(-s, kind='stable')[:kk]; m = np.zeros(len(s), bool); m[idx] = True; return m

def metricas(yy, s, p, kk):
    m = top_k(s, kk); tp = (m & (yy == 1)).sum()
    return {'AUC': roc_auc_score(yy, s), 'PR_AUC': average_precision_score(yy, s), 'Brier': brier_score_loss(yy, p), 'LogLoss': log_loss(yy, np.clip(p, 1e-6, 1 - 1e-6)),
            'ECE': ece(yy, p), 'sens_k': tp / yy.sum(), 'prec_k': tp / kk}

# bootstrap pareado por crédito
ucred, inv = np.unique(ids_te, return_inverse=True)
filas_de = pd.Series(np.arange(len(ids_te))).groupby(inv).apply(np.array).values
def bootstrap_dif(yy, sA, pA, sB, pB, kk, B, seed=2028):
    rng = np.random.default_rng(seed); out = []
    for _ in range(B):
        idx = np.concatenate([filas_de[i] for i in rng.integers(0, len(filas_de), len(filas_de))])
        kb = max(1, int(round(kk * len(idx) / len(yy))))
        mA, mB = metricas(yy[idx], sA[idx], pA[idx], kb), metricas(yy[idx], sB[idx], pB[idx], kb)
        out.append({m: mA[m] - mB[m] for m in ['AUC', 'PR_AUC', 'Brier', 'sens_k']})
    D = pd.DataFrame(out); return {m: [float(D[m].quantile(.025)), float(D[m].quantile(.975))] for m in D}

todas, resumen = [], {'base': a.base, 'sha_datos': sha[:12], 'k_presupuesto': k, 'eventos_prueba': int(yte.sum()), 'fotos_prueba': int(te.sum()),
                      'tiempo_logistica_s': round(t_ofi, 1), 'semillas': {}}
for seed in [int(x) for x in a.semillas.split(',')]:
    t0 = time.time(); punt, info = correr_semilla(seed)
    for nom, (s, p) in punt.items():
        todas.append({'semilla': seed, 'modelo': nom, **metricas(yte, s, p, k)})
    sS, pS = punt['Stacking (3 redes + logística)']
    B = a.B if seed == 42 else 300
    ic = bootstrap_dif(yte, sS, pS, s_te, p_ofi, k, B)
    puntual = {m: metricas(yte, sS, pS, k)[m] - metricas(yte, s_te, p_ofi, k)[m] for m in ['AUC', 'PR_AUC', 'Brier', 'sens_k']}
    regla = {'1_dAUC_li>0.005': ic['AUC'][0] > 0.005, '2_dSens_li>0': ic['sens_k'][0] > 0, '3_dBrier_ls<=0': ic['Brier'][1] <= 0}
    resumen['semillas'][seed] = {'dif_stacking_menos_oficial': puntual, 'ic95': ic, 'B': B, 'regla': regla, 'cumple_todo': all(regla.values()), **info,
                                 'minutos': round((time.time() - t0) / 60, 1)}
    print(f'semilla {seed}: dAUC {puntual["AUC"]:+.4f} IC {np.round(ic["AUC"], 4)} | dSens@k {puntual["sens_k"]:+.4f} IC {np.round(ic["sens_k"], 4)} | '
          f'dBrier {puntual["Brier"]:+.5f} IC {np.round(ic["Brier"], 5)} | cumple {all(regla.values())} | {info["tiempos_s"]}', flush=True)
    if seed == 42:
        # equidad con el presupuesto k
        g = f.loc[te, ['sexo', 'situacion_laboral', 'tipo_credito']].copy(); g['edad_g'] = pd.cut(f.loc[te, 'edad'], [0, 29, 59, 200], labels=['<30', '30-59', '60+'])
        g['ingreso_bajo'] = np.where(f.loc[te, 'ingreso_umas'] <= 2.6, '≤2.6 UMA', '>2.6 UMA'); g['y'] = yte
        g['alerta_oficial'] = top_k(s_te, k); g['alerta_stacking'] = top_k(sS, k)
        eq = []
        for col in ['sexo', 'situacion_laboral', 'tipo_credito', 'edad_g', 'ingreso_bajo']:
            for v, d in g.groupby(col, observed=True):
                ev = d[d.y == 1]
                eq.append({'variable': col, 'grupo': str(v), 'fotos': len(d), 'eventos': len(ev), 'tasa_mora': d.y.mean(),
                           'sens_oficial': ev.alerta_oficial.mean() if len(ev) else np.nan, 'sens_stacking': ev.alerta_stacking.mean() if len(ev) else np.nan,
                           'alertas_oficial_pct': d.alerta_oficial.mean(), 'alertas_stacking_pct': d.alerta_stacking.mean()})
        pd.DataFrame(eq).to_csv(SAL / 'equidad_presupuesto_k.csv', index=False)
        # curva de calibración (deciles)
        cal = []
        for nom in ['Oficial: logística + isotónica', 'Stacking (3 redes + logística)']:
            s, p = punt[nom]; q = pd.qcut(pd.Series(p).rank(method='first'), 10, labels=False)
            d = pd.DataFrame({'y': yte, 'p': p, 'q': q}).groupby('q').agg(p_media=('p', 'mean'), tasa_real=('y', 'mean'), n=('y', 'size')).reset_index()
            d['modelo'] = nom; cal.append(d)
        pd.concat(cal).to_csv(SAL / 'calibracion_deciles.csv', index=False)

T = pd.DataFrame(todas); T.to_csv(SAL / 'metricas_por_semilla.csv', index=False)
print(T.groupby('modelo')[['AUC', 'PR_AUC', 'Brier', 'ECE', 'sens_k', 'prec_k']].agg(['mean', 'min', 'max']).round(4).to_string())
resumen['decision'] = 'El stacking cumple la regla' if all(v['cumple_todo'] for v in resumen['semillas'].values()) else 'La logística sigue como modelo oficial'
json.dump(resumen, open(SAL / 'resumen.json', 'w'), indent=1, ensure_ascii=False, default=float)
print('DECISIÓN:', resumen['decision'])
