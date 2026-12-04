"""E043 - Rpeak, Rmax y modelo roofline del hardware del proyecto.

Rpeak = núcleos x frecuencia x operaciones de punto flotante por ciclo (FLOPs/ciclo).
Rmax  = lo que se logra de verdad (aquí, multiplicación de matrices con NumPy/OpenBLAS,
        medida en la laptop con rpeak_rmax_bench.py -> rpeak_rmax_resultados.json).
Roofline (Williams et al., 2009): rendimiento alcanzable = min(Rpeak, intensidad x ancho de banda),
donde la intensidad aritmética es FLOPs por byte leído de memoria.

Especificaciones usadas (fuentes en el documento final, sección 6.5):
- i7-13620H: 6 núcleos P (Golden Cove) 2.4-4.9 GHz, 4 núcleos E (Gracemont) 1.8-3.6 GHz,
  todo núcleo P hasta 4.7 GHz (Notebookcheck). FLOPs/ciclo FP64: P = 2 FMA x 256 bits = 16,
  E = 2 FMA x 128 bits = 8 (FP32: el doble). DDR5-5200, dos canales: 5200e6 x 8 B x 2 = 83.2 GB/s.
- RTX 5060 Laptop: 3,328 núcleos CUDA, 1.455-2.31 GHz, 384 GB/s (Notebookcheck).
  Rpeak FP32 = 3328 x 2 x f.
- A10G (AWS g5): 35 TFLOPS FP32, 600 GB/s (Flopper).
- Whisper small, medido (sección 6.5): 2.37 s en CPU, 0.53 s en la RTX 5060.
"""
import json
from pathlib import Path
import numpy as np, pandas as pd

AQUI = Path(__file__).parent
OUT = AQUI / "resultados"; OUT.mkdir(exist_ok=True)
med = json.loads((AQUI / "rpeak_rmax_resultados.json").read_text(encoding="utf-8"))

# ---------- Rpeak de la CPU ----------
P, E = 6, 4
FL64_P, FL64_E = 16, 8
rpeak_cpu = {
    "base": (P * 2.4 * FL64_P + E * 1.8 * FL64_E),
    "turbo_todos": (P * 4.7 * FL64_P + E * 3.6 * FL64_E),
}
rpeak_1n = 4.9 * FL64_P  # un núcleo P a 4.9 GHz
# Mediana de tres corridas (rpeak_rmax_corridas.json); la GPU solo se midió en la tercera
cor = json.loads((AQUI / "rpeak_rmax_corridas.json").read_text(encoding="utf-8"))["corridas"]
med_ = lambda k: float(np.median([c[k] for c in cor]))
rmax64, rmax32, rmax1 = med_("FP64_16"), med_("FP32_16"), med_("FP64_1")
gpu = med["gpu"]; gpu32 = gpu["TFLOPS_FP32"] * 1000; gpu16 = gpu["TFLOPS_FP16_tensor"] * 1000; bw_gpu = gpu["GBs_copia"]
bw_cpu_teo = 5200e6 * 8 * 2 / 1e9
bw_cpu_1h = med["memoria_cpu"]["GBs_copia"]
mh = json.loads((AQUI / "memoria_hilos_resultados.json").read_text(encoding="utf-8"))["GBs_por_hilos"]
bw_cpu_med = max(mh.values())  # ancho de banda medido con varios hilos (memoria_hilos_bench.py)

tabla = pd.DataFrame([
    {"equipo": "i7-13620H, 1 núcleo P (FP64)", "Rpeak_GFLOPS": rpeak_1n, "Rmax_GFLOPS": rmax1},
    {"equipo": "i7-13620H, 16 hilos (FP64)", "Rpeak_GFLOPS": f"{rpeak_cpu['base']:.0f}-{rpeak_cpu['turbo_todos']:.0f}",
     "Rmax_GFLOPS": rmax64},
    {"equipo": "i7-13620H, 16 hilos (FP32)", "Rpeak_GFLOPS": f"{2*rpeak_cpu['base']:.0f}-{2*rpeak_cpu['turbo_todos']:.0f}",
     "Rmax_GFLOPS": rmax32},
    {"equipo": "RTX 5060 Laptop (FP32)", "Rpeak_GFLOPS": f"{3328*2*1.455:.0f}-{3328*2*2.31:.0f}", "Rmax_GFLOPS": gpu32},
    {"equipo": "RTX 5060 Laptop (FP16, núcleos tensor)", "Rpeak_GFLOPS": "≈35750 (estimado: 572 AI TOPS FP4 con dispersión /2 /2 /2 /2)", "Rmax_GFLOPS": gpu16},
    {"equipo": "A10G (FP32)", "Rpeak_GFLOPS": 35000, "Rmax_GFLOPS": None},
])
tabla.to_csv(OUT / "rpeak_rmax_tabla.csv", index=False)

# ---------- Cocientes GPU / CPU ----------
gpu_lo, gpu_hi = 3328 * 2 * 1.455, 3328 * 2 * 2.31
r = {
    "eficiencia_1_nucleo": rmax1 / rpeak_1n,
    "eficiencia_16_hilos_vs_turbo": rmax64 / rpeak_cpu["turbo_todos"],
    "eficiencia_16_hilos_vs_base": rmax64 / rpeak_cpu["base"],
    "escalamiento_16_hilos_vs_1": rmax64 / rmax1,
    "cociente_calculo_GPU_CPU": (gpu_lo / rmax32, gpu_hi / rmax32),
    "cociente_memoria_GPU_CPU": (384 / bw_cpu_teo, 384 / bw_cpu_med),
    "cociente_memoria_medido": bw_gpu / bw_cpu_med,
    "cociente_calculo_medido": (gpu32 / rmax32, gpu16 / rmax32),
    "gpu_medida": gpu, "eficiencia_gpu_fp32_vs_rpeak": (gpu32 / gpu_hi, gpu32 / gpu_lo), "eficiencia_memoria_gpu": bw_gpu / 384,
    "cpu_medianas": {"FP64_16": rmax64, "FP32_16": rmax32, "FP64_1": rmax1}, "cpu_rango_FP64_16": (min(c["FP64_16"] for c in cor), max(c["FP64_16"] for c in cor)),
    "speedup_whisper_observado": 2.37 / 0.53,
    "balance_CPU_FLOP_por_byte": (rmax32 / bw_cpu_teo, rmax32 / bw_cpu_med),
    "balance_RTX_FLOP_por_byte": (gpu_lo / 384, gpu_hi / 384),
    "bw_cpu_teorico": bw_cpu_teo, "bw_cpu_medido_1_hilo": bw_cpu_1h, "bw_cpu_medido_max": bw_cpu_med, "bw_por_hilos": mh,
    "rpeak_cpu_fp64": rpeak_cpu, "rpeak_1_nucleo": rpeak_1n,
}
(OUT / "rpeak_roofline_resumen.json").write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
print(tabla.to_string(index=False)); print(json.dumps(r, indent=1, ensure_ascii=False))
