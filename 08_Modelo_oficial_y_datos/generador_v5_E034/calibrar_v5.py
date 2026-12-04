# Calibración por momentos de la v5 (E034). Dos parámetros, dos momentos (Infonavit, estados financieros a dic-2025):
#   stayer_frac      -> participación de REA en el saldo = 26.7%
#   p_paga_rea_base  -> mora en saldo REA = 64.95%
#   p_ponerse_roa    -> mora en saldo ROA = 5.27% (quien regresa al empleo con atrasos no siempre se pone al corriente)
# Validación (no objetivo): IMOR 21.68%, créditos vencidos 16.46%.
import subprocess, json, sys, csv, time
from pathlib import Path
AQUI = Path(__file__).resolve().parent; RAIZ = AQUI.parents[1]
ENTRADA = RAIZ / 'originales/trabajo/v2/base_sintetica_infonavit_cdmx_2017_2025.csv'
TMP = Path(__import__('tempfile').gettempdir()) / 'e34'; OBJ_REA_SALDO, OBJ_MORA_REA, OBJ_MORA_ROA = 26.7, 64.95, 5.27
REG = RAIZ / 'resultados/E034_v5/calibracion_corridas.csv'; REG.parent.mkdir(parents=True, exist_ok=True)
def correr(st, prea, q=1.0, semilla=42):
    out = TMP / f's{semilla}_st{st:.4f}_rea{prea:.4f}_q{q:.4f}'
    cmd = [sys.executable, str(AQUI / 'generador_infonavit_v5.py'), '--entrada', str(ENTRADA), '--salida', str(out), '--guardar_panel', '0',
           '--transiciones', 'enoe', '--etiqueta', 'v5', '--semilla', str(semilla), '--p_paga_rea_base', f'{prea:.4f}', '--stayer_frac', f'{st:.4f}', '--p_ponerse_roa', f'{q:.4f}']
    subprocess.run(cmd, check=True, capture_output=True); r = json.load(open(out / 'validacion_v5.json'))
    with open(REG, 'a', newline='') as fh:
        csv.writer(fh).writerow([time.strftime('%Y-%m-%d %H:%M'), semilla, f'{st:.4f}', f'{prea:.4f}', f'{q:.4f}', r['saldo_rea_pct'], r['mora_rea_saldo_pct'],
                                 r['mora_roa_saldo_pct'], r['imor_saldo_pct'], r['vencidos_pct'], ' '.join(cmd[2:])])
    print(f'stayer={st:.3f} p_paga_rea={prea:.4f} q={q:.3f} -> REA saldo {r["saldo_rea_pct"]:.1f} | mora REA {r["mora_rea_saldo_pct"]:.1f} ROA {r["mora_roa_saldo_pct"]:.2f} IMOR {r["imor_saldo_pct"]:.1f}', flush=True)
    return r
def bis(f, lo, hi, obj, creciente, tol, it=7):
    for _ in range(it):
        mid = (lo + hi) / 2; v = f(mid)
        if abs(v - obj) < tol: break
        if (v < obj) == creciente: lo = mid
        else: hi = mid
    return mid, v
if __name__ == '__main__':
    if not REG.exists():
        with open(REG, 'w', newline='') as fh:
            csv.writer(fh).writerow(['fecha', 'semilla', 'stayer_frac', 'p_paga_rea_base', 'p_ponerse_roa', 'saldo_rea', 'mora_rea_saldo', 'mora_roa_saldo', 'imor', 'vencidos', 'argumentos'])
    st, prea, q = 0.386, 0.559, 0.5
    for ronda in range(4):
        q, _ = bis(lambda x: correr(st, prea, x)['mora_roa_saldo_pct'], 0.0, 1.0, OBJ_MORA_ROA, False, 0.25)
        st, _ = bis(lambda x: correr(x, prea, q)['saldo_rea_pct'], 0.0, 0.95, OBJ_REA_SALDO, True, 0.5)
        prea, _ = bis(lambda x: correr(st, x, q)['mora_rea_saldo_pct'], 0.10, 0.80, OBJ_MORA_REA, False, 0.5)
        r = correr(st, prea, q)
        if abs(r['saldo_rea_pct'] - OBJ_REA_SALDO) < 0.7 and abs(r['mora_rea_saldo_pct'] - OBJ_MORA_REA) < 0.7 and abs(r['mora_roa_saldo_pct'] - OBJ_MORA_ROA) < 0.4: break
    json.dump({'stayer_frac': round(st, 4), 'p_paga_rea_base': round(prea, 4), 'p_ponerse_roa': round(q, 4), 'objetivos': {'saldo_rea_pct': OBJ_REA_SALDO, 'mora_rea_saldo_pct': OBJ_MORA_REA, 'mora_roa_saldo_pct': OBJ_MORA_ROA},
               'resultado_s42': r}, open(REG.parent / 'parametros_calibrados.json', 'w'), indent=1, ensure_ascii=False)
