"""E043b - Ancho de banda de memoria de la CPU con 1 a 16 hilos.

NumPy copia arreglos con un solo hilo, así que rpeak_rmax_bench.py midió el ancho de banda
de UN núcleo. Aquí el arreglo se parte en bloques y cada hilo copia el suyo
(np.copyto libera el GIL, así que los hilos sí corren en paralelo).

Correr en la laptop del i7-13620H, conectada a la corriente:
    python memoria_hilos_bench.py
Escribe memoria_hilos_resultados.json junto al script. Tarda menos de un minuto.
"""
import json, os, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

N = 200_000_000          # 1.6 GB por arreglo en FP64 (muy por encima de la caché)
a = np.ones(N); b = np.empty(N)


def medir(h, reps=5):
    cortes = np.linspace(0, N, h + 1, dtype=np.int64)
    bloques = [(cortes[i], cortes[i + 1]) for i in range(h)]
    with ThreadPoolExecutor(max_workers=h) as ex:
        def una_vez():
            list(ex.map(lambda r: np.copyto(b[r[0]:r[1]], a[r[0]:r[1]]), bloques))
        una_vez()  # calentamiento
        mejor = min((lambda: (lambda t0: (una_vez(), time.perf_counter() - t0)[1])(time.perf_counter()))() for _ in range(reps))
    return 2 * N * 8 / mejor / 1e9   # bytes leídos + escritos


res = {}
for h in [1, 2, 4, 6, 8, 12, 16]:
    if h <= os.cpu_count():
        res[h] = round(medir(h), 1); print(f"{h:>2} hilos: {res[h]:6.1f} GB/s")
p = Path(__file__).with_name("memoria_hilos_resultados.json")
p.write_text(json.dumps({"GBs_por_hilos": res, "teorico_DDR5_5200_2canales": 83.2}, indent=2), encoding="utf-8")
print("Listo:", p)
