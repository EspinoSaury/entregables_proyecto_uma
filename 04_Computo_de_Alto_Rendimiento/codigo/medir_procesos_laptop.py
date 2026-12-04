"""E053 · Mide en la laptop los procesos candidatos a HPC: logística + isotónica, bootstrap de 30 modelos, Random Forest de 200 árboles.
Datos sintéticos del tamaño del modelo (135,000 filas x 25 variables). Uso: python medir_procesos_laptop.py   (PowerShell, entorno del proyecto)
Resultado: medir_procesos_laptop_resultados.csv. Cada tiempo es la mediana de 3 repeticiones salvo Random Forest (1)."""
import os, time, csv, statistics
import numpy as np
from joblib import Parallel, delayed
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression
from sklearn.ensemble import RandomForestClassifier
N, D = 135_000, 25
rng = np.random.default_rng(0); X = rng.normal(size=(N, D)); w = rng.normal(size=D) / 4
y = (rng.random(N) < 1 / (1 + np.exp(-(X @ w - 2.5)))).astype(int)
def t(f, rep=3):
    out = []
    for _ in range(rep):
        t0 = time.perf_counter(); f(); out.append(time.perf_counter() - t0)
    return statistics.median(out)
def un_bootstrap(seed):
    r = np.random.default_rng(seed); i = r.integers(0, N, N)
    return LogisticRegression(max_iter=200).fit(X[i], y[i]).coef_[0, 0]
filas = []
lr = LogisticRegression(max_iter=200)
filas.append(['logistica', 1, round(t(lambda: lr.fit(X, y)), 3)])
p = lr.predict_proba(X)[:, 1]
filas.append(['isotonica', 1, round(t(lambda: IsotonicRegression(out_of_bounds='clip').fit(p, y)), 3)])
Ps = [p_ for p_ in (1, 2, 4, 8, 16) if p_ <= (os.cpu_count() or 1)]
for P in Ps:
    f = (lambda: [un_bootstrap(s) for s in range(30)]) if P == 1 else (lambda P=P: Parallel(n_jobs=P)(delayed(un_bootstrap)(s) for s in range(30)))
    filas.append(['bootstrap_30', P, round(t(f), 3)])
for P in Ps:
    filas.append(['random_forest_200', P, round(t(lambda P=P: RandomForestClassifier(200, n_jobs=P, random_state=0).fit(X, y), rep=1), 3)])
b = {r[1]: r[2] for r in filas if r[0] == 'bootstrap_30'}; rf = {r[1]: r[2] for r in filas if r[0] == 'random_forest_200'}
with open('medir_procesos_laptop_resultados.csv', 'w', newline='') as f:
    wr = csv.writer(f); wr.writerow(['proceso', 'procesos', 'segundos', 'speedup'])
    for r in filas:
        base = b.get(1) if r[0] == 'bootstrap_30' else rf.get(1) if r[0] == 'random_forest_200' else None
        wr.writerow(r + [round(base / r[2], 2) if base else ''])
for r in filas: print(r)
