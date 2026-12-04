# Cómputo de Alto Rendimiento — benchmark del componente de Cómputo Cognitivo (asistente de riesgo hipotecario UMA).
# Autocontenido: solo necesita fotos_anuales_infonavit_v2.csv (base sintética oficial v2) y numpy/pandas/scikit-learn/joblib.
# Funciona en Windows, Linux y Colab (joblib usa procesos «loky»; no depende de fork).
#
# Etapas del componente cognitivo que se miden (las que más cómputo consumen):
#   E1  Entrenar el conjunto bootstrap que da el NIVEL DE CONFIANZA (B modelos logísticos + su calibración isotónica).
#       Tareas independientes -> paralelismo de tareas (MIMD, memoria distribuida entre procesos).
#   E2  Puntuar toda la cartera: probabilidad calibrada + intervalo (B modelos) + contribuciones tipo SHAP lineal por crédito.
#       Tres versiones: (a) bucle por crédito (SISD), (b) vectorizada con NumPy (SIMD), (c) vectorizada + bloques en P procesos (MIMD).
#   E3  Casos parecidos: cuántos créditos de la referencia comparten perfil con cada crédito (bucle vs. vectorizado).
# Todas las versiones producen el MISMO resultado (se verifica con np.allclose), solo cambia el tiempo.
import os, time, platform, json
from pathlib import Path
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression

SEED = 42
UMA_D = {2017: 75.49, 2018: 80.60, 2019: 84.49, 2020: 86.88, 2021: 89.62, 2022: 96.22, 2023: 103.74, 2024: 108.57}
NUM = ['edad', 'antiguedad_credito_anios', 'pti', 'ingreso_umas', 'meses_rea_racha', 'mensualidades_vencidas']
CAT = ['situacion_laboral', 'tipo_credito', 'producto']


# ------------------------------------------------------------------ datos y modelo (idénticos al chatbot v2)
def cargar(ruta):
    f = pd.read_csv(ruta, encoding='utf-8-sig')
    f['edad'] = f.edad_originacion + (f.anio_foto - f.anio_originacion)
    f['antiguedad_credito_anios'] = (f.meses_credito / 12).round(2)
    f['ingreso_umas'] = f.salario_mensual / (f.anio_foto.map(UMA_D) * 30.4)
    f['situacion_laboral'] = f.regimen.map({'ROA': 'Con empleo formal', 'REA': 'Sin empleo formal', 'Prórroga': 'Sin empleo formal (en prórroga)'})
    f['tipo_credito'] = f.unidad_vigente.map({'VSM (UMI)': 'En veces salario mínimo (VSM)', 'Pesos creciente': 'En pesos, mensualidad creciente',
                                              'Pesos fijo': 'En pesos, pago fijo'})
    return f

def logit_pipe():
    return Pipeline([('p', ColumnTransformer([('n', StandardScaler(), NUM), ('c', OneHotEncoder(handle_unknown='ignore'), CAT)])),
                     ('m', LogisticRegression(max_iter=3000, C=1.0))])

def info_equipo():
    return {'sistema': platform.platform(), 'procesador': platform.processor() or platform.machine(), 'nucleos_logicos': os.cpu_count(),
            'python': platform.python_version()}


# ------------------------------------------------------------------ E1: conjunto bootstrap (paralelismo de tareas)
def _miembro(b, Xtr, ytr, Xva, yva, g_tr, g_va):
    rng = np.random.default_rng(SEED + b)                       # semilla por miembro -> mismo resultado con 1 o P procesos
    a = np.concatenate([g_tr[i] for i in rng.integers(0, len(g_tr), len(g_tr))])
    c = np.concatenate([g_va[i] for i in rng.integers(0, len(g_va), len(g_va))])
    m = logit_pipe().fit(Xtr.iloc[a], ytr[a])
    iso = IsotonicRegression(out_of_bounds='clip').fit(m.predict_proba(Xva.iloc[c])[:, 1], yva[c])
    return m, iso

def grupos(ids):
    return list(pd.Series(np.arange(len(ids))).groupby(ids).apply(np.array).values)

def entrenar_ensamble(f, B, n_jobs):
    tr, va = (f.anio_foto <= 2020).values, (f.anio_foto == 2021).values
    Xtr, ytr = f.loc[tr, NUM + CAT].reset_index(drop=True), f.vence_12m.values[tr]
    Xva, yva = f.loc[va, NUM + CAT].reset_index(drop=True), f.vence_12m.values[va]
    g_tr, g_va = grupos(f.id_credito.values[tr]), grupos(f.id_credito.values[va])
    t0 = time.perf_counter()
    ens = Parallel(n_jobs=n_jobs, backend='loky')(delayed(_miembro)(b, Xtr, ytr, Xva, yva, g_tr, g_va) for b in range(B))
    return ens, time.perf_counter() - t0


# Versión OPTIMIZADA de E1: la versión ingenua manda a cada proceso un DataFrame y una lista de ~45 mil arreglos (uno por
# crédito); serializarlos cuesta más que entrenar. Aquí los datos viajan como arreglos NumPy contiguos, que joblib comparte
# por memoria mapeada (memmap) sin copiarlos, y los grupos por crédito se representan con tres arreglos (orden, inicio, largo).
def logit_pipe_num():
    return Pipeline([('p', ColumnTransformer([('n', StandardScaler(), list(range(len(NUM)))),
                                              ('c', OneHotEncoder(handle_unknown='ignore'), list(range(len(NUM), len(NUM) + len(CAT))))])),
                     ('m', LogisticRegression(max_iter=3000, C=1.0))])

def a_numerico(D, categorias):
    cods = [pd.Categorical(D[c], categories=categorias[c]).codes.astype(float) for c in CAT]
    return np.column_stack([D[NUM].to_numpy(float)] + cods)

def grupos_planos(ids):
    orden = np.argsort(ids, kind='stable'); u, inicio, largo = np.unique(ids[orden], return_index=True, return_counts=True)
    return orden, inicio, largo

def _remuestreo(rng, orden, inicio, largo):
    sel = rng.integers(0, len(inicio), len(inicio))
    return np.concatenate([orden[inicio[i]:inicio[i] + largo[i]] for i in sel])

def _miembro_opt(b, Xtr, ytr, Xva, yva, gtr, gva):
    rng = np.random.default_rng(SEED + b)
    a = _remuestreo(rng, *gtr); c = _remuestreo(rng, *gva)
    m = logit_pipe_num().fit(Xtr[a], ytr[a])
    iso = IsotonicRegression(out_of_bounds='clip').fit(m.predict_proba(Xva[c])[:, 1], yva[c])
    return m.named_steps['m'].coef_[0].copy(), float(m.named_steps['m'].intercept_[0])

def entrenar_ensamble_opt(f, B, n_jobs):
    tr, va = (f.anio_foto <= 2020).values, (f.anio_foto == 2021).values
    categorias = {c: sorted(f[c].dropna().unique()) for c in CAT}
    Xtr, ytr = a_numerico(f[tr], categorias), f.vence_12m.values[tr]; Xva, yva = a_numerico(f[va], categorias), f.vence_12m.values[va]
    gtr, gva = grupos_planos(f.id_credito.values[tr]), grupos_planos(f.id_credito.values[va])
    t0 = time.perf_counter()
    res = Parallel(n_jobs=n_jobs, backend='loky', max_nbytes='1M')(delayed(_miembro_opt)(b, Xtr, ytr, Xva, yva, gtr, gva) for b in range(B))
    return res, time.perf_counter() - t0


# ------------------------------------------------------------------ E2: puntuar la cartera
def preparar_matrices(ens, Xref):
    """Extrae de cada miembro los parámetros necesarios para puntuar con álgebra matricial (sin llamar a scikit-learn)."""
    pre = ens[0][0].named_steps['p']
    W = np.array([m.named_steps['m'].coef_[0] for m, _ in ens]); b0 = np.array([m.named_steps['m'].intercept_[0] for m, _ in ens])
    # Cada miembro tiene su propio escalado; se guarda su transformación para aplicar la misma por bloques
    pres = [m.named_steps['p'] for m, _ in ens]
    isos = [(iso.X_thresholds_, iso.y_thresholds_) for _, iso in ens]
    fondo = np.asarray(pres[0].transform(Xref)).mean(axis=0)
    return dict(pres=pres, W=W, b0=b0, isos=isos, fondo=fondo)

def puntuar_bucle(M, X):
    """(a) SISD: un crédito a la vez, como lo haría el chatbot al responder una consulta."""
    out = np.empty((len(X), 4))
    for i in range(len(X)):
        fila = X.iloc[[i]]; ps = []
        for k, pre in enumerate(M['pres']):
            z = float(np.asarray(pre.transform(fila))[0] @ M['W'][k] + M['b0'][k]); s = 1 / (1 + np.exp(-z))
            xt, yt = M['isos'][k]; ps.append(np.interp(s, xt, yt))
        x0 = np.asarray(M['pres'][0].transform(fila))[0]; shap = M['W'][0] * (x0 - M['fondo'])
        out[i] = [ps[0], np.percentile(ps, 10), np.percentile(ps, 90), np.abs(shap).argmax()]
    return out

def puntuar_vectorizado(M, X):
    """(b) SIMD: todos los créditos a la vez con operaciones matriciales (NumPy/BLAS usa instrucciones vectoriales AVX)."""
    P = np.empty((len(X), len(M['pres'])))
    for k, pre in enumerate(M['pres']):
        s = 1 / (1 + np.exp(-(np.asarray(pre.transform(X)) @ M['W'][k] + M['b0'][k])))
        xt, yt = M['isos'][k]; P[:, k] = np.interp(s, xt, yt)
    x0 = np.asarray(M['pres'][0].transform(X)); shap = M['W'][0] * (x0 - M['fondo'])
    return np.column_stack([P[:, 0], np.percentile(P, 10, axis=1), np.percentile(P, 90, axis=1), np.abs(shap).argmax(axis=1)])

def puntuar_paralelo(M, X, n_jobs, bloques=None):
    """(c) MIMD: la cartera se divide en bloques y cada proceso puntúa el suyo con la versión vectorizada."""
    bloques = bloques or max(n_jobs, 1) * 4
    partes = np.array_split(np.arange(len(X)), bloques)
    res = Parallel(n_jobs=n_jobs, backend='loky')(delayed(puntuar_vectorizado)(M, X.iloc[p]) for p in partes)
    return np.vstack(res)


# ------------------------------------------------------------------ E3: casos parecidos
def _clave(D):
    pb = pd.cut(D.pti, [-1, .2, .3, .45, 99], labels=False).astype(int).astype(str)
    return D.situacion_laboral + '|' + D.tipo_credito + '|' + (D.mensualidades_vencidas > 0).astype(str) + '|' + pb

def parecidos_bucle(Q, R):
    kq, kr = _clave(Q).values, _clave(R).values; yr = R.vence_12m.values
    return np.array([[ (m := (kr == k)).sum(), yr[m].mean() if m.any() else np.nan ] for k in kq])

def parecidos_vectorizado(Q, R):
    g = pd.DataFrame({'k': _clave(R), 'y': R.vence_12m}).groupby('k').y.agg(['size', 'mean'])
    t = g.reindex(_clave(Q).values)
    return np.column_stack([t['size'].fillna(0).values, t['mean'].values])


# ------------------------------------------------------------------ utilidades
def replicar(X, n):
    """Cartera de n créditos replicando la base (para escalar a 917 mil casos sin datos nuevos)."""
    reps = int(np.ceil(n / len(X)))
    return pd.concat([X] * reps, ignore_index=True).iloc[:n]

def cronometrar(fn, *a, repeticiones=3, **k):
    ts = []; r = None
    for _ in range(repeticiones):
        t0 = time.perf_counter(); r = fn(*a, **k); ts.append(time.perf_counter() - t0)
    return r, float(np.median(ts)), ts

def amdahl(f, P): return 1 / (f + (1 - f) / P)
def gustafson(s, P): return P - s * (P - 1)
def f_inversa(S, P): return (1 / S - 1 / P) / (1 - 1 / P) if P > 1 else np.nan


# ------------------------------------------------------------------ E2 OPTIMIZADO: núcleo NumPy puro
# Lección de la UCA: «optimizar el código serial PRIMERO». La versión (c) manda a cada proceso los 30 pipelines de
# scikit-learn y bloques de DataFrame; serializarlos es la parte serial que limita el speedup. Aquí cada miembro se reduce
# a sus parámetros (medias, escalas, pesos) y la cartera viaja como arreglos NumPy (memmap): el núcleo es álgebra pura.
def parametros_numpy(M):
    pres = M['pres']; cats = pres[0].named_transformers_['c'].categories_
    mu = np.array([p.named_transformers_['n'].mean_ for p in pres]); sd = np.array([p.named_transformers_['n'].scale_ for p in pres])
    k = len(NUM); W = M['W']; Wn = W[:, :k]; Wc = []; ini = k
    for c in cats:
        Wc.append(W[:, ini:ini + len(c)]); ini += len(c)
    xt = [a for a, _ in M['isos']]; yt = [b for _, b in M['isos']]
    return dict(mu=mu, sd=sd, Wn=Wn, Wc=Wc, b0=M['b0'], xt=xt, yt=yt, cats=[list(c) for c in cats], fondo=M['fondo'], W0=W[0])

def codificar(X, Pn):
    num = X[NUM].to_numpy(float)
    cod = np.column_stack([pd.Categorical(X[c], categories=Pn['cats'][j]).codes for j, c in enumerate(CAT)]).astype(np.int32)
    return num, cod

def nucleo_numpy(Pn, num, cod):
    n, B = len(num), len(Pn['b0']); Pm = np.empty((n, B))
    for k in range(B):
        z = ((num - Pn['mu'][k]) / Pn['sd'][k]) @ Pn['Wn'][k] + Pn['b0'][k]
        for j in range(cod.shape[1]):
            z += np.where(cod[:, j] >= 0, Pn['Wc'][j][k][np.clip(cod[:, j], 0, None)], 0.0)
        Pm[:, k] = np.interp(1 / (1 + np.exp(-z)), Pn['xt'][k], Pn['yt'][k])
    xs = (num - Pn['mu'][0]) / Pn['sd'][0]
    oh = [np.eye(len(c))[np.clip(cod[:, j], 0, None)] * (cod[:, j:j + 1] >= 0) for j, c in enumerate(Pn['cats'])]
    x0 = np.column_stack([xs] + oh); shap = Pn['W0'] * (x0 - Pn['fondo'])
    return np.column_stack([Pm[:, 0], np.percentile(Pm, 10, axis=1), np.percentile(Pm, 90, axis=1), np.abs(shap).argmax(axis=1)])

def puntuar_numpy_paralelo(Pn, num, cod, n_jobs, bloques=None):
    bloques = bloques or max(n_jobs, 1) * 4
    partes = np.array_split(np.arange(len(num)), bloques)
    if n_jobs == 1:
        return np.vstack([nucleo_numpy(Pn, num[p], cod[p]) for p in partes])
    res = Parallel(n_jobs=n_jobs, backend='loky', max_nbytes='1M')(delayed(_nucleo_rango)(Pn, num, cod, p[0], p[-1] + 1) for p in partes)
    return np.vstack(res)

def _nucleo_rango(Pn, num, cod, a, b):
    return nucleo_numpy(Pn, num[a:b], cod[a:b])
