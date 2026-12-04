"""E053 · Mide tiempo y memoria de los procesos que quedaron «no medidos» (generador v5, análisis de sentimientos).
1) Cualquier comando (por ejemplo el generador v5):
     python medir_tiempos_pendientes.py cmd -- python generador_infonavit_v5.py --entrada RUTA --salida salida_v5 --semilla 42 --transiciones enoe --etiqueta v5
   (usa los mismos argumentos con los que se generó la base v5; están en el registro del experimento E034). Repite 3 veces con --rep 3.
2) Sentimientos (modelo RoBERTuito de pysentimiento), con el CSV de comentarios:
     python medir_tiempos_pendientes.py sentimientos --csv comentarios.csv --col texto --lotes 1 8 32
Resultado: tiempos_pendientes.json. Necesita: pip install psutil (y transformers, torch para sentimientos)."""
import sys, time, json, argparse, subprocess, statistics
ap = argparse.ArgumentParser(); ap.add_argument('modo', choices=['cmd', 'sentimientos']); ap.add_argument('--rep', type=int, default=1)
ap.add_argument('--csv'); ap.add_argument('--col', default='texto'); ap.add_argument('--lotes', type=int, nargs='+', default=[1, 8, 32]); ap.add_argument('resto', nargs=argparse.REMAINDER)
A = ap.parse_args(); import psutil
out = {}
if A.modo == 'cmd':
    cmd = [x for x in A.resto if x != '--']; tiempos = []; pico = 0
    for _ in range(A.rep):
        t = time.perf_counter(); p = subprocess.Popen(cmd); ps = psutil.Process(p.pid)
        while p.poll() is None:
            try: pico = max(pico, ps.memory_info().rss + sum(c.memory_info().rss for c in ps.children(recursive=True)))
            except Exception: pass
            time.sleep(0.2)
        if p.returncode != 0: sys.exit('ERROR: el comando terminó con código %s; la medición NO es válida y no se guarda.' % p.returncode)
        tiempos.append(time.perf_counter() - t)
    out = {'comando': ' '.join(cmd), 'segundos': [round(x, 1) for x in tiempos], 'mediana_s': round(statistics.median(tiempos), 1), 'pico_memoria_MB': round(pico / 1e6)}
else:
    import pandas as pd
    from transformers import pipeline
    txt = pd.read_csv(A.csv)[A.col].astype(str).tolist(); clf = pipeline('sentiment-analysis', model='pysentimiento/robertuito-sentiment-analysis', truncation=True, max_length=128)
    clf(txt[:4]); out = {'comentarios': len(txt), 'lotes': {}}
    for b in A.lotes:
        t = time.perf_counter(); clf(txt, batch_size=b); out['lotes'][b] = round(time.perf_counter() - t, 2)
print(json.dumps(out, ensure_ascii=False, indent=1)); json.dump(out, open('tiempos_pendientes.json', 'w'), ensure_ascii=False, indent=1)
