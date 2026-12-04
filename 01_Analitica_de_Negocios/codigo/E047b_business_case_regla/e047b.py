# E047 — Igual que E041, con el ΔVPN corregido de la propuesta: E046b, A5 = A3 a vulnerables o a quien alerta el modelo y A2 al resto (−29.4 mdp, base).
# E041 usaba +415.73 mdp de A3 con el simulador sin regularización (E029). Ver E041/PREREGISTRO.md.
# Importa el modelo financiero entregado SIN modificarlo y solo reemplaza los insumos listados.
import importlib.util, json, sys
from pathlib import Path
import numpy as np, pandas as pd
RAIZ = Path(__file__).resolve().parents[2]; SAL = RAIZ / 'resultados/E047b_business_case_regla'; SAL.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location('bc', RAIZ / 'originales/entregados/modelo_business_case.py')
BC = importlib.util.module_from_spec(spec); spec.loader.exec_module(BC)

def correr(etiqueta):
    out = {}
    for e in BC.ESC:
        f = BC.flujo(e); ind = BC.indicadores(f); ind['tir'] = BC.tir(f['Flujo neto'].values); out[e] = ind
        f.assign(escenario=e, version=etiqueta).to_csv(SAL / f'flujo_{etiqueta}_{e}.csv', index=False)
    return out, {k: round(v) for k, v in BC.valor(2).items()}

orig, val_orig = correr('entregado')            # control: debe dar ROI base 601%
# ---- insumos v5 (PREREGISTRO)
f = pd.read_csv(RAIZ / 'datos_generados/v5/s42/fotos_anuales_infonavit_v5.csv', encoding='utf-8-sig')
cae = f[(f.anio_foto >= 2022) & (f.vence_12m == 1)]
VP_V5 = json.load(open(RAIZ / 'resultados/E040_crisis_analitica_v5/regla_prerregistrada.json'))  # validez A = E037
M = pd.read_csv(RAIZ / 'resultados/E040_crisis_analitica_v5/metricas_escenarios.csv'); vp = int(M.loc[0, 'VP'])
BC.TP_ANUAL = vp / 3 * BC.UNIVERSO_INF
BC.MENSUALIDAD = float(cae.mensualidad_pesos.mean()); BC.SALDO = float(cae.saldo_pesos.mean())
BC.AHORRO_FOCAL_VPN = 21.4e6  # E047b: la regla decide (A3 a vulnerables, A2 al resto), +21.4 mdp (E046b)
BC.CASOS = 43218
v5, val_v5 = correr('v5')
# ---- sensibilidad: prevención 1% en el escenario base
BC.ESC['Base, prevención 1%'] = dict(BC.ESC['Base'], prevencion=0.01)
f1 = BC.flujo('Base, prevención 1%'); s1 = BC.indicadores(f1); s1['tir'] = BC.tir(f1['Flujo neto'].values)
# ---- prevención mínima para VPN >= 0 en la prueba de estrés del PDF (costos x1.2, automatización 50%, sin focalización)
def vpn_estres(p):
    BC.ESC['estres'] = dict(prevencion=p, atrib_focal=0.0, automat=0.50, fc=1.20); return BC.indicadores(BC.flujo('estres'))['vpn']
lo, hi = 0.0, 0.5
for _ in range(60):
    m = (lo + hi) / 2; lo, hi = (lo, m) if vpn_estres(m) >= 0 else (m, hi)
umbral = hi
res = {'insumos_v5': {'moras_detectadas_prueba': vp, 'TP_anual_universo': BC.TP_ANUAL, 'mensualidad': BC.MENSUALIDAD, 'saldo': BC.SALDO,
                      'ahorro_focal_vpn': BC.AHORRO_FOCAL_VPN, 'casos': BC.CASOS},
       'entregado': orig, 'v5': v5, 'valor_anual_plena_operacion': {'entregado': val_orig, 'v5': val_v5},
       'base_prevencion_1pct': s1, 'prevencion_minima_vpn0_estres': umbral}
json.dump(res, open(SAL / 'resumen.json', 'w'), indent=1, ensure_ascii=False, default=float)
pd.set_option('display.width', 200)
for k in ('entregado', 'v5'):
    print(k, pd.DataFrame(res[k]).T[['costos', 'beneficios', 'roi', 'vpn', 'break_even_anios', 'tir']].round(3).to_string())
print('valor anual', res['valor_anual_plena_operacion']); print('base 1%', {k: (round(v, 3) if v is not None else None) for k, v in s1.items()}); print('prevención mínima estrés', round(umbral, 4))
print(res['insumos_v5'])

# ---- ADICIONAL (no prerregistrado, solo descomposición para conciliar con E035b; no cambia los escenarios oficiales)
desc = {}
for nom, kw in {'Base sin focalización (A3 no se atribuye al sistema)': dict(atrib_focal=0.0),
                'Base sin focalización, prevención 1%': dict(atrib_focal=0.0, prevencion=0.01),
                'Base sin focalización ni prevención (solo ahorro operativo)': dict(atrib_focal=0.0, prevencion=0.0)}.items():
    BC.ESC[nom] = dict(BC.ESC['Base'], **kw); ff = BC.flujo(nom); ii = BC.indicadores(ff); desc[nom] = ii
res['descomposicion_adicional'] = desc
json.dump(res, open(SAL / 'resumen.json', 'w'), indent=1, ensure_ascii=False, default=float)
print(pd.DataFrame(desc).T[['costos', 'beneficios', 'roi', 'vpn', 'break_even_anios']].round(3).to_string())
