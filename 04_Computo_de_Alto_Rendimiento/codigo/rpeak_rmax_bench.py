"""E043 - Rmax medido en la laptop del equipo (CPU y GPU) para compararlo con Rpeak.

Correr en Windows, en la laptop con el i7-13620H y la RTX 5060, conectada a la corriente
y con el plan de energía en "Máximo rendimiento". Cerrar otros programas.

    python rpeak_rmax_bench.py

Mide:
  1. CPU: GFLOPS de una multiplicación de matrices (DGEMM FP64 y SGEMM FP32) con NumPy,
     con todos los hilos y con 1 hilo.
  2. CPU: ancho de banda de memoria (copia de un arreglo de 800 MB, tipo STREAM).
  3. GPU (si hay PyTorch con CUDA): TFLOPS FP32, FP16 (núcleos tensor) y ancho de banda.
Escribe rpeak_rmax_resultados.json junto al script. Tarda unos 3 a 5 minutos.
"""
import os, sys, json, time, platform, subprocess
from pathlib import Path

REPS = 5


def mejor_tiempo(f, reps=REPS):
    f()  # calentamiento
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter(); f(); ts.append(time.perf_counter() - t0)
    return min(ts)


def cpu_nombre():
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "(Get-CimInstance Win32_Processor).Name"], capture_output=True, text=True, timeout=20)
        if out.stdout.strip():
            return out.stdout.strip()
    except Exception:
        pass
    return platform.processor()


def bench_cpu(hilos):
    # threadpoolctl limita los hilos de la librería BLAS que use NumPy (OpenBLAS o MKL)
    from threadpoolctl import threadpool_limits
    import numpy as np
    res = {}
    with threadpool_limits(limits=hilos):
        for nombre, dtype, n in [("FP64", np.float64, 6144), ("FP32", np.float32, 8192)]:
            rng = np.random.default_rng(0)
            a = rng.standard_normal((n, n)).astype(dtype); b = rng.standard_normal((n, n)).astype(dtype)
            t = mejor_tiempo(lambda: a @ b, reps=3 if hilos > 1 else 1)
            res[f"GFLOPS_{nombre}"] = round(2 * n ** 3 / t / 1e9, 1)
            res[f"n_{nombre}"] = n
    return res


def bench_mem():
    import numpy as np
    n = 100_000_000  # 800 MB en FP64
    a = np.ones(n); b = np.empty(n)
    t = mejor_tiempo(lambda: np.copyto(b, a))
    # una copia lee n*8 bytes y escribe n*8 bytes
    return {"GBs_copia": round(2 * n * 8 / t / 1e9, 1)}


def bench_gpu():
    try:
        import torch
    except ImportError:
        return {"error": "PyTorch no está instalado"}
    if not torch.cuda.is_available():
        return {"error": "PyTorch sin CUDA"}
    d = torch.device("cuda"); res = {"gpu": torch.cuda.get_device_name(0), "torch": torch.__version__}
    torch.backends.cuda.matmul.allow_tf32 = False

    def mm(dtype, n=8192):
        a = torch.randn(n, n, device=d, dtype=dtype); b = torch.randn(n, n, device=d, dtype=dtype)

        def f():
            for _ in range(10):
                a @ b
            torch.cuda.synchronize()
        t = mejor_tiempo(f) / 10
        return round(2 * n ** 3 / t / 1e12, 2)
    res["TFLOPS_FP32"] = mm(torch.float32)
    res["TFLOPS_FP16_tensor"] = mm(torch.float16)
    x = torch.empty(256 * 1024 * 1024, device=d, dtype=torch.float32)  # 1 GB
    y = torch.empty_like(x)

    def cp():
        for _ in range(10):
            y.copy_(x)
        torch.cuda.synchronize()
    t = mejor_tiempo(cp) / 10
    res["GBs_copia"] = round(2 * x.numel() * 4 / t / 1e9, 1)
    return res


if __name__ == "__main__":
    import numpy as np
    try:
        import threadpoolctl  # noqa
    except ImportError:
        sys.exit("Falta threadpoolctl: pip install threadpoolctl")
    from threadpoolctl import threadpool_info
    info = {"cpu": cpu_nombre(), "hilos_logicos": os.cpu_count(), "python": sys.version.split()[0],
            "numpy": np.__version__, "blas": [(i.get("internal_api"), i.get("num_threads")) for i in threadpool_info()]}
    print("Equipo:", info)
    print("CPU, todos los hilos..."); cpu_todos = bench_cpu(os.cpu_count())
    print(cpu_todos)
    print("CPU, 1 hilo..."); cpu_uno = bench_cpu(1)
    print(cpu_uno)
    print("Memoria..."); mem = bench_mem(); print(mem)
    print("GPU..."); gpu = bench_gpu(); print(gpu)
    out = {"equipo": info, "cpu_todos_los_hilos": cpu_todos, "cpu_un_hilo": cpu_uno, "memoria_cpu": mem, "gpu": gpu,
           "fecha": time.strftime("%Y-%m-%d %H:%M")}
    p = Path(__file__).with_name("rpeak_rmax_resultados.json")
    p.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nListo. Resultados en", p)
    print(json.dumps(out, indent=2, ensure_ascii=False))
