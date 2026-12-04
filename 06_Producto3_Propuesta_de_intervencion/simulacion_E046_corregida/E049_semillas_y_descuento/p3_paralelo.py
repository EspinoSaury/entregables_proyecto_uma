"""CC-17 · Corre el simulador p3_semillas.py con VARIAS semillas en paralelo (un proceso por semilla) y, con --verificar,
comprueba que cada semilla da EXACTAMENTE los mismos archivos que la corrida serial.
Uso (PowerShell, en la carpeta de p3_semillas.py):
    python p3_paralelo.py --semillas 1 2 3 4 5 6 7 8 --procesos 8 --argumentos "--base v5 --transiciones enoe"
    python p3_paralelo.py --semillas 1 2 --procesos 2 --verificar          (compara contra la corrida serial)
Cada semilla escribe en salida_par/sN/. Mide el tiempo total y por semilla."""
import argparse, subprocess, sys, time, os, hashlib, glob, shlex
from concurrent.futures import ThreadPoolExecutor
ap = argparse.ArgumentParser(); ap.add_argument('--semillas', type=int, nargs='+', required=True); ap.add_argument('--procesos', type=int, default=2)
ap.add_argument('--argumentos', default='--base v5 --transiciones enoe'); ap.add_argument('--verificar', action='store_true'); ap.add_argument('--salida', default='salida_par'); A = ap.parse_args()
AQUI = os.path.dirname(os.path.abspath(__file__))
def una(sd, raiz):
    t = time.time(); d = os.path.join(raiz, f's{sd}'); os.makedirs(d, exist_ok=True)
    r = subprocess.run([sys.executable, os.path.join(AQUI, 'p3_semillas.py')] + shlex.split(A.argumentos) + ['--seed', str(sd), '--salida', d], capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    if r.returncode: print(r.stderr[-400:])
    return sd, time.time() - t
def correr(p, raiz):
    t = time.time()
    with ThreadPoolExecutor(p) as ex: res = list(ex.map(lambda s: una(s, raiz), A.semillas))
    return time.time() - t, res
def huellas(raiz):
    h = {}
    for f in sorted(glob.glob(os.path.join(raiz, '**', '*.csv'), recursive=True)): h[os.path.relpath(f, raiz)] = hashlib.sha256(open(f, 'rb').read()).hexdigest()[:12]
    return h
t_par, res = correr(A.procesos, os.path.join(A.salida, 'paralelo'))
print(f'paralelo ({A.procesos} procesos): {t_par:.1f} s; por semilla: ' + ', '.join(f's{s}={t:.1f}s' for s, t in res))
if A.verificar:
    t_ser, _ = correr(1, os.path.join(A.salida, 'serial')); print(f'serial: {t_ser:.1f} s; speedup {t_ser / t_par:.2f}x; eficiencia {t_ser / t_par / A.procesos:.0%}')
    a, b = huellas(os.path.join(A.salida, 'serial')), huellas(os.path.join(A.salida, 'paralelo'))
    print('archivos comparados:', len(a), '| idénticos:', a == b and len(a) > 0)
