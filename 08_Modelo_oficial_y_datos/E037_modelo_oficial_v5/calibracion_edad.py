# E037 complemento: mora observada contra mora predicha por grupo de edad (prueba 2022-2024, v5 s42), modelos A y B calibrados.
import sys, numpy as np, pandas as pd
from pathlib import Path
sys.argv = ['e037.py', '--datos', 's42', '--B', '1']
src = open(Path(__file__).with_name('e037.py')).read().split('# ---------------- referencias')[0]
exec(src)
ed = pd.cut(f.loc[te, 'edad'], [17, 24, 29, 34, 39, 44, 49, 54, 59, 64, 69, 99],
            labels=['18-24', '25-29', '30-34', '35-39', '40-44', '45-49', '50-54', '55-59', '60-64', '65-69', '70+']).values
R = pd.DataFrame({'edad': ed, 'y': yte, 'A': pA, 'B': pB}).groupby('edad', observed=True).agg(fotos=('y', 'size'), observada=('y', 'mean'), pred_A=('A', 'mean'), pred_B=('B', 'mean'))
R[['observada', 'pred_A', 'pred_B']] *= 100
R['error_A_pp'] = R.pred_A - R.observada; R['error_B_pp'] = R.pred_B - R.observada
R.round(1).to_csv(RAIZ / 'resultados/E037_oficial_v5/s42/calibracion_por_edad.csv')
print(R.round(1).to_string()); print('Error absoluto medio ponderado (pp): A %.2f  B %.2f' % tuple((R[c].abs() * R.fotos).sum() / R.fotos.sum() for c in ['error_A_pp', 'error_B_pp']))
