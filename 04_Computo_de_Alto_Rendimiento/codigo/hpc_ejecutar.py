# Ejecuta el benchmark completo y guarda resultados_<equipo>.csv. Uso:
#   python hpc_ejecutar.py --datos ruta/fotos_anuales_infonavit_v2.csv --equipo laptop_equipo
# En Windows debe correrse así (como script) o desde el notebook; el bloque if __name__ == '__main__' es obligatorio.
import argparse, json, os, time
from pathlib import Path
import numpy as np, pandas as pd
import hpc_bench as hb
from joblib import Parallel, delayed
from threadpoolctl import threadpool_limits

def calentar(P):
    """Crea el grupo de procesos antes de medir (el arranque se reporta aparte como sobrecosto)."""
    t0 = time.perf_counter(); Parallel(n_jobs=P, backend='loky')(delayed(abs)(-i) for i in range(4 * P)); return time.perf_counter() - t0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--datos', required=True); ap.add_argument('--equipo', default='equipo')
    ap.add_argument('--B', type=int, default=30); ap.add_argument('--N_fuerte', type=int, default=917_000)
    ap.add_argument('--N_debil_por_proceso', type=int, default=100_000); ap.add_argument('--muestra_bucle', type=int, default=300)
    ap.add_argument('--P', default='');  ap.add_argument('--rapido', action='store_true')
    a = ap.parse_args()
    out = Path(__file__).resolve().parent / 'resultados'; out.mkdir(exist_ok=True)
    nl = os.cpu_count() or 1
    P_list = [int(x) for x in a.P.split(',')] if a.P else sorted({p for p in [1, 2, 4, 6, 8, 12, 16] if p <= nl} | {nl})
    if a.rapido: a.B, a.N_fuerte, a.N_debil_por_proceso, a.muestra_bucle = 8, 100_000, 20_000, 50
    f = hb.cargar(a.datos); filas = []
    info = hb.info_equipo(); print(info, 'P =', P_list, flush=True)
    def reg(etapa, version, P, N, t, ts, extra=None):
        filas.append({'equipo': a.equipo, **info, 'etapa': etapa, 'version': version, 'P': P, 'N': N, 'segundos': t, 'repeticiones': json.dumps([round(x, 4) for x in ts]), **(extra or {})})
        print(f'{etapa:28s} {version:22s} P={P:<3d} N={N:<9,d} {t:9.3f} s', flush=True)

    # Referencia «1 proceso con BLAS multihilo» (lo que pasa si no se controla el número de hilos)
    (_, _), t, ts = hb.cronometrar(hb.entrenar_ensamble, f, a.B, 1, repeticiones=1)
    reg('E1_ensamble_bootstrap', '1proc_BLAS_multihilo', 1, a.B, t, ts)
    # E1 — conjunto bootstrap, escalamiento FUERTE (B fijo). Cada proceso usa 1 hilo de BLAS para que la comparación sea justa.
    ens_ref = None
    for P in P_list:
        arranque = calentar(P) if P > 1 else 0.0
        with threadpool_limits(1):
            (ens, _), t, ts = hb.cronometrar(hb.entrenar_ensamble, f, a.B, P, repeticiones=1)
        reg('E1_ensamble_bootstrap', 'procesos', P, a.B, t, ts, {'arranque_procesos_s': arranque})
        if ens_ref is None: ens_ref = ens
    # E1 optimizado: datos como arreglos NumPy compartidos por memoria mapeada
    ref_opt = None
    for P in P_list:
        arranque = calentar(P) if P > 1 else 0.0
        with threadpool_limits(1):
            (res, _), t, ts = hb.cronometrar(hb.entrenar_ensamble_opt, f, a.B, P, repeticiones=1)
        reg('E1_ensamble_bootstrap', 'procesos_optimizado', P, a.B, t, ts, {'arranque_procesos_s': arranque})
        if ref_opt is None: ref_opt = res
    same_opt = all(np.allclose(c1, c2) for (c1, _), (c2, _) in zip(ref_opt, res))
    print('E1 optimizado idéntico con 1 y', P_list[-1], 'procesos:', same_opt, flush=True)
    opt_igual_ingenuo = all(np.allclose(m.named_steps['m'].coef_[0], c, atol=1e-6) for (m, _), (c, _) in zip(ens_ref, ref_opt))
    print('E1 optimizado = ingenuo (mismos coeficientes):', opt_igual_ingenuo, flush=True); same_opt = same_opt and opt_igual_ingenuo
    # verificación: mismos coeficientes con 1 y P procesos (semilla por miembro)
    same = all(np.allclose(m1.named_steps['m'].coef_, m2.named_steps['m'].coef_) for (m1, _), (m2, _) in zip(ens_ref, ens))
    print('E1 resultados idénticos con 1 y', P_list[-1], 'procesos:', same, flush=True)

    # E2 — puntuar cartera
    ref = f[(f.anio_foto <= 2021)][hb.NUM + hb.CAT + ['vence_12m']]
    M = hb.preparar_matrices(ens_ref, ref[hb.NUM + hb.CAT].sample(2000, random_state=1))
    X_all = f[hb.NUM + hb.CAT]
    Xm = X_all.sample(a.muestra_bucle, random_state=3)
    rb, tb, tsb = hb.cronometrar(hb.puntuar_bucle, M, Xm, repeticiones=1)
    reg('E2_puntuar', 'a_bucle_SISD', 1, len(Xm), tb, tsb, {'seg_por_credito': tb / len(Xm)})
    rv, tv, tsv = hb.cronometrar(hb.puntuar_vectorizado, M, Xm)
    iguales = bool(np.allclose(rb[:, :3], rv[:, :3]) and (rb[:, 3] == rv[:, 3]).all()); print('E2 bucle = vectorizado:', iguales, flush=True)
    Xf = hb.replicar(X_all, a.N_fuerte)
    with threadpool_limits(1):
        rv, tv, tsv = hb.cronometrar(hb.puntuar_vectorizado, M, Xf, repeticiones=1)
    reg('E2_puntuar', 'b_vectorizado_SIMD', 1, len(Xf), tv, tsv, {'seg_por_credito': tv / len(Xf)})
    for P in P_list:   # escalamiento FUERTE: cartera fija de N_fuerte créditos
        calentar(P)
        with threadpool_limits(1):
            rp, t, ts = hb.cronometrar(hb.puntuar_paralelo, M, Xf, P, repeticiones=1)
        reg('E2_puntuar_fuerte', 'c_vectorizado+procesos', P, len(Xf), t, ts, {'iguales_a_vectorizado': bool(np.allclose(rp, rv))})
    # E2 optimizado (núcleo NumPy puro): escalamiento FUERTE con la misma cartera
    Pn = hb.parametros_numpy(M); num, cod = hb.codificar(Xf, Pn)
    with threadpool_limits(1):
        r1, t, ts = hb.cronometrar(hb.puntuar_numpy_paralelo, Pn, num, cod, 1, repeticiones=1)
    igual_np = bool(np.allclose(r1, rv)); print('E2 núcleo NumPy = vectorizado:', igual_np, flush=True)
    reg('E2_puntuar_fuerte', 'd_numpy_optimizado+procesos', 1, len(Xf), t, ts, {'iguales_a_vectorizado': igual_np})
    for P in [p for p in P_list if p > 1]:
        calentar(P)
        with threadpool_limits(1):
            rp, t, ts = hb.cronometrar(hb.puntuar_numpy_paralelo, Pn, num, cod, P, repeticiones=1)
        reg('E2_puntuar_fuerte', 'd_numpy_optimizado+procesos', P, len(Xf), t, ts, {'iguales_a_vectorizado': bool(np.allclose(rp, rv))})
    for P in P_list:   # escalamiento DÉBIL: N crece con P (N_debil_por_proceso por proceso)
        Xw = hb.replicar(X_all, a.N_debil_por_proceso * P); calentar(P)
        with threadpool_limits(1):
            _, t, ts = hb.cronometrar(hb.puntuar_paralelo, M, Xw, P, repeticiones=1)
        reg('E2_puntuar_debil', 'c_vectorizado+procesos', P, len(Xw), t, ts)
        nw, cw = hb.codificar(Xw, Pn)
        with threadpool_limits(1):
            _, t, ts = hb.cronometrar(hb.puntuar_numpy_paralelo, Pn, nw, cw, P, repeticiones=1)
        reg('E2_puntuar_debil', 'd_numpy_optimizado+procesos', P, len(Xw), t, ts)

    # E3 — casos parecidos (consulta de 2,000 créditos contra la referencia)
    Q = f[f.anio_foto >= 2022].sample(2000, random_state=5)
    r1, t1, ts1 = hb.cronometrar(hb.parecidos_bucle, Q, ref, repeticiones=1)
    r2, t2, ts2 = hb.cronometrar(hb.parecidos_vectorizado, Q, ref)
    ok = bool(np.allclose(r1, r2, equal_nan=True)); print('E3 bucle = vectorizado:', ok, flush=True)
    reg('E3_parecidos', 'a_bucle_SISD', 1, len(Q), t1, ts1); reg('E3_parecidos', 'b_vectorizado_SIMD', 1, len(Q), t2, ts2)

    R = pd.DataFrame(filas); R['verificaciones'] = json.dumps({'E1_identico': same, 'E1_opt_identico': same_opt, 'E2_bucle_igual_vectorizado': iguales, 'E3_igual': ok})
    destino = out / f'resultados_{a.equipo}.csv'; R.to_csv(destino, index=False); print('Guardado en', destino)

if __name__ == '__main__':
    main()
