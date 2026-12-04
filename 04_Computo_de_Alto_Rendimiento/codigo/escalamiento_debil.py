"""Escalamiento fuerte (Amdahl) y débil (Gustafson) al puntuar la cartera con el núcleo de álgebra matricial.
Uso (PowerShell, con el entorno del proyecto):  python escalamiento_debil.py            (usa 1,2,4,8,16 procesos)
Resultado: escalamiento_debil_resultados.csv. Cada medición es la mediana de 3 repeticiones."""
import os, sys, time, csv, tempfile, statistics
os.environ.setdefault('OMP_NUM_THREADS','1'); os.environ.setdefault('OPENBLAS_NUM_THREADS','1'); os.environ.setdefault('MKL_NUM_THREADS','1')
import numpy as np
from joblib import Parallel, delayed
D, M = 24, 30                         # variables codificadas y modelos del ensamble (como el asistente)
rng = np.random.default_rng(42); W = rng.normal(size=(D, M)).astype(np.float64); B = rng.normal(size=M)
def bloque(ruta, n, ini, fin):
    X = np.memmap(ruta, dtype=np.float64, mode='r', shape=(n, D))[ini:fin]
    z = X @ W + B; return float((1 / (1 + np.exp(-z))).mean(1).sum())
def correr(n, P):
    t0 = time.perf_counter()
    X = np.random.default_rng(1).normal(size=(n, D))                       # parte secuencial: preparar los datos
    ruta = os.path.join(tempfile.gettempdir(), f'cartera_{n}.dat'); m = np.memmap(ruta, dtype=np.float64, mode='w+', shape=(n, D)); m[:] = X; m.flush(); del m, X
    cortes = np.linspace(0, n, P + 1, dtype=int)
    Parallel(n_jobs=P, backend='loky')(delayed(bloque)(ruta, n, a, b) for a, b in zip(cortes[:-1], cortes[1:]))
    t = time.perf_counter() - t0; os.remove(ruta); return t
def med(n, P, rep=3):
    correr(max(n // 50, 1000), P)                                         # calentamiento del grupo de procesos
    return statistics.median(correr(n, P) for _ in range(rep))
if __name__ == '__main__':
    Ps = [p for p in (1, 2, 4, 8, 16) if p <= (os.cpu_count() or 1)]
    N_FUERTE, N_POR_PROC = 917_000, 917_000 // 4
    filas = []
    t1 = med(N_FUERTE, 1)
    for P in Ps:
        tp = med(N_FUERTE, P) if P > 1 else t1
        filas.append(['fuerte', P, N_FUERTE, round(tp, 3), round(t1 / tp, 2), round(t1 / tp / P, 2)])
    w1 = med(N_POR_PROC, 1)
    for P in Ps:
        n = N_POR_PROC * P; tp = med(n, P) if P > 1 else w1
        filas.append(['debil', P, n, round(tp, 3), round(P * w1 / tp, 2), round(w1 / tp, 2)])   # speedup escalado y eficiencia débil
    with open('escalamiento_debil_resultados.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['tipo', 'procesos', 'creditos', 'segundos', 'speedup', 'eficiencia']); w.writerows(filas)
    for r in filas: print(r)
