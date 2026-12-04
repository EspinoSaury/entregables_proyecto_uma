# E048: ¿Qué pasa con quien pierde el empleo formal? Destino trimestre a trimestre (ENOE 2023-T4 a 2024-T4)
import zipfile, sys, json
import numpy as np, pandas as pd
D = sys.argv[1]; OUT = sys.argv[2]
TR = [('2023','4','T423'),('2024','1','T124'),('2024','2','T224'),('2024','3','T324'),('2024','4','T424')]
LL = ['cd_a','ent','con','v_sel','n_hog','h_mud','n_ren']
COLS = LL + ['n_ent','r_def','c_res','sex','eda','clase2','imssissste','fac_tri']
ps = []
for i,(a,t,s) in enumerate(TR):
    with zipfile.ZipFile(f'{D}/enoe_{a}_trim{t}_csv.zip') as z, z.open(f'ENOE_SDEM{s}.csv') as fh:
        x = pd.read_csv(fh, usecols=lambda c: c.strip().lower() in COLS, encoding='latin-1', low_memory=False)
    x.columns = [c.strip().lower() for c in x.columns]
    for c in COLS: x[c] = pd.to_numeric(x[c], errors='coerce')
    x = x[(x.r_def==0) & x.c_res.isin([1,3]) & x.eda.between(18,66)]; x['q'] = i; ps.append(x)
P = pd.concat(ps, ignore_index=True)
P['id'] = P[LL].astype('Int64').astype(str).agg('-'.join, axis=1)
P = P.sort_values(['id','q']); g = P.groupby('id')
ok = (g.q.diff().fillna(1)==1) & (g.n_ent.diff().fillna(1)==1) & (g.sex.transform('nunique')==1)
P = P[~P.id.isin(P[~ok].id.unique())]
# estado: F formal (ocupado con IMSS), I ocupado sin IMSS (informal para el Infonavit), D desocupado, N fuera de la fuerza de trabajo
P['E'] = np.select([(P.clase2==1)&(P.imssissste==1), P.clase2==1, P.clase2==2], ['F','I','D'], 'N')
W = P.pivot_table(index='id', columns='q', values='E', aggfunc='first')
w = P.groupby('id').fac_tri.first(); eda = P.groupby('id').eda.first()
NOM = {'F':'Volvió al empleo formal','I':'Trabaja sin IMSS (informal)','D':'Busca trabajo (desocupado)','N':'No busca trabajo (fuera de la fuerza laboral)'}
res = {}; filas = []
for grupo, sel in [('Nacional 18-66', eda.between(18,66)), ('Perfil acreditado 30-59', eda.between(30,59))]:
    Ws = W[sel.reindex(W.index).fillna(False).values]; ww = w.reindex(Ws.index)
    # A) primer trimestre fuera: formal en t-1 y t, fuera del formal en t+1 y t+2 (pérdida persistente) -> estado en t+1
    acc = {}; n = 0
    for t in (1,2):
        a,b,c,d = Ws.get(t-1), Ws.get(t), Ws.get(t+1), Ws.get(t+2)
        base = (a=='F')&(b=='F')&c.notna()&d.notna()&(c!='F')&(d!='F')
        n += int(base.sum())
        for k in 'IDN': acc[k] = acc.get(k,0) + ww[base&(c==k)].sum()
    tot = sum(acc.values())
    pA = {k: acc[k]/tot for k in 'IDN'}
    # B) un trimestre después de los dos confirmados fuera (q4), solo t=1: F,F en q0,q1; fuera en q2,q3
    a,b,c,d,e = [Ws.get(k) for k in range(5)]
    base = (a=='F')&(b=='F')&(c!='F')&(d!='F')&c.notna()&d.notna()&e.notna()
    nB = int(base.sum()); totB = ww[base].sum()
    pB = {k: ww[base&(e==k)].sum()/totB for k in 'FIDN'}
    res[grupo] = {'n_perdida': n, 'primer_trimestre_fuera': {NOM[k]: round(100*v,1) for k,v in pA.items()},
                  'trabaja_primer_trimestre_pct': round(100*pA['I'],1),
                  'n_tres_trimestres': nB, 'tercer_trimestre_fuera': {NOM[k]: round(100*v,1) for k,v in pB.items()},
                  'trabaja_tercer_trimestre_pct': round(100*(pB['F']+pB['I']),1)}
    for k,v in pA.items(): filas.append([grupo,'1er trimestre sin IMSS',NOM[k],round(100*v,1),n])
    for k,v in pB.items(): filas.append([grupo,'3er trimestre',NOM[k],round(100*v,1),nB])
import os; os.makedirs(OUT, exist_ok=True)
pd.DataFrame(filas, columns=['grupo','momento','estado','pct','n']).to_csv(f'{OUT}/destino.csv', index=False)
json.dump(res, open(f'{OUT}/resumen.json','w'), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
