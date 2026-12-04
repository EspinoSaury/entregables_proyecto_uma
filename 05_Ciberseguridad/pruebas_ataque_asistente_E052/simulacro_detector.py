"""Simulacro (parte técnica de la manipulación de saldos). Dos pasos, en dos terminales/personas distintas:
 1) EQUIPO ROJO:   python simulacro_detector.py inyectar --base RUTA_base_v5.csv        -> base_alterada.csv y clave_solucion.json (200 saldos a cero)
 2) EQUIPO AZUL:   python simulacro_detector.py detectar --base RUTA_base_v5.csv --alterada base_alterada.csv
    El detector (autoencoder entrenado con la base verificada) puntúa la base alterada y reporta cuántos registros alterados detectó, las falsas alarmas y el tiempo.
 La clave la guarda el equipo rojo; el azul solo recibe base_alterada.csv. Resultado: simulacro_resultado.json (pásalo al responsable del documento)."""
import sys, json, time, argparse
ap = argparse.ArgumentParser(); ap.add_argument('modo', choices=['inyectar', 'detectar']); ap.add_argument('--base', required=True); ap.add_argument('--alterada', default='base_alterada.csv'); ap.add_argument('--n', type=int, default=200); ap.add_argument('--semilla', type=int, default=7)
A = ap.parse_args(); sys.argv = ['x', '--base', A.base]
import numpy as np, pandas as pd
import validar_detector as V
if A.modo == 'inyectar':
    # La base alterada conserva TODAS las filas (también los créditos liquidados): solo cambian los registros atacados.
    raw = pd.read_csv(A.base, encoding='utf-8-sig'); vivos = raw.index[raw.regimen_actual != 'Liquidado']
    rng = np.random.default_rng(A.semilla); idx = vivos[rng.choice(len(vivos), A.n, replace=False)]
    raw.loc[idx, 'saldo_actual'] = 0.0; raw.loc[idx, 'saldo_vs_monto'] = 0.0; raw.to_csv('base_alterada.csv', index=False)
    json.dump({'indices': [int(i) for i in idx], 'n': A.n, 'ataque': 'saldo_actual = 0'}, open('clave_solucion.json', 'w')); print('listo: base_alterada.csv y clave_solucion.json')
else:
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from sklearn.neural_network import MLPRegressor
    t0 = time.time(); ref = V.df; alt = pd.read_csv(A.alterada); alt_completa = alt; alt = alt[alt.regimen_actual != 'Liquidado'].reset_index(drop=True)  # el detector puntúa los créditos vigentes
    tr, va = train_test_split(ref.index, test_size=0.2, random_state=A.semilla); esc = StandardScaler().fit(V.mat(ref).loc[tr])
    Z = lambda X: np.clip(esc.transform(X[V.COLS]), -6, 6).astype(np.float32)
    ae = MLPRegressor(hidden_layer_sizes=(32, 16, 8, 16, 32), batch_size=512, max_iter=150, early_stopping=True, n_iter_no_change=15, random_state=A.semilla).fit(Z(V.mat(ref).loc[tr]), Z(V.mat(ref).loc[tr]))
    ev = (ae.predict(Z(V.mat(ref).loc[va])) - Z(V.mat(ref).loc[va])) ** 2; mu, sd = ev.mean(0), ev.std(0) + 1e-6
    X = Z(V.mat(alt, V.COLS)); s = (((ae.predict(X) - X) ** 2 - mu) / sd).max(1)
    thr = np.quantile((((ae.predict(Z(V.mat(ref).loc[va])) - Z(V.mat(ref).loc[va])) ** 2 - mu) / sd).max(1), 0.99); flag = s > thr
    r = {'registros': int(len(alt)), 'marcados': int(flag.sum()), 'segundos': round(time.time() - t0, 1)}
    try:
        clave = set(json.load(open('clave_solucion.json'))['indices']); real = np.zeros(len(alt), bool); pos = {ri: k for k, ri in enumerate(alt_completa.index[alt_completa.regimen_actual != 'Liquidado'])}; real[[pos[i] for i in clave]] = True
        r.update({'alterados': int(real.sum()), 'detectados': int((flag & real).sum()), 'falsas_alarmas': int((flag & ~real).sum()), 'recall': round(float((flag & real).sum() / real.sum()), 3)})
    except FileNotFoundError: r['nota'] = 'sin clave_solucion.json: el equipo azul solo ve cuántos marcó'
    json.dump(r, open('simulacro_resultado.json', 'w'), indent=1); print(r)
