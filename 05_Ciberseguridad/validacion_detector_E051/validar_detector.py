"""E051 · Revalidación del detector de integridad (10 semillas). Uso (PowerShell, en esta carpeta):
    python validar_detector.py --base RUTA\\base_sintetica_infonavit_cdmx_2017_2025_v5.csv --backend torch
    --backend sklearn (default) usa MLPRegressor; --backend torch usa un autoencoder de PyTorch (32-16-8-16-32, Adam 1e-3, parada temprana).
    Resultado: resultados_detector_<backend>.json. Con torch tarda más (CPU: unos 2-5 min por semilla)."""
import numpy as np, pandas as pd, json, time, warnings, sys, argparse
warnings.filterwarnings('ignore')
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
from sklearn.neural_network import MLPRegressor, MLPClassifier
from sklearn.ensemble import IsolationForest
from sklearn.decomposition import PCA
_ap=argparse.ArgumentParser(); _ap.add_argument('--base',default='../entregables_proyecto_uma/entregables_proyecto_uma/08_Modelo_oficial_y_datos/datos_v5_s42/base_sintetica_infonavit_cdmx_2017_2025_v5.csv')
_ap.add_argument('--backend',choices=['sklearn','torch'],default='sklearn'); _ap.add_argument('--semillas',type=int,default=10)
ARGS=_ap.parse_args(); ARCH=ARGS.base
class TorchAE:
    def __init__(self,seed,epochs=150,pac=15):
        import torch; self.t=torch; torch.manual_seed(seed); self.seed=seed; self.epochs=epochs; self.pac=pac
    def fit(self,X,_=None):
        t=self.t; n=X.shape[1]; nn=t.nn
        self.m=nn.Sequential(nn.Linear(n,32),nn.ReLU(),nn.Linear(32,16),nn.ReLU(),nn.Linear(16,8),nn.ReLU(),nn.Linear(8,16),nn.ReLU(),nn.Linear(16,32),nn.ReLU(),nn.Linear(32,n))
        rs=np.random.RandomState(self.seed); p=rs.permutation(len(X)); k=int(0.9*len(X)); tr,va=t.tensor(X[p[:k]]),t.tensor(X[p[k:]])
        opt=t.optim.Adam(self.m.parameters(),lr=1e-3); best=1e9; bad=0; bs=t.nn.functional.mse_loss; best_state=None
        for ep in range(self.epochs):
            self.m.train(); perm=t.randperm(len(tr))
            for i in range(0,len(tr),512):
                b=tr[perm[i:i+512]]; opt.zero_grad(); bs(self.m(b),b).backward(); opt.step()
            self.m.eval()
            with t.no_grad(): v=float(bs(self.m(va),va))
            if v<best-1e-6: best=v; bad=0; best_state={k_:x.clone() for k_,x in self.m.state_dict().items()}
            else:
                bad+=1
                if bad>=self.pac: break
        self.m.load_state_dict(best_state); return self
    def predict(self,X):
        with self.t.no_grad(): return self.m(self.t.tensor(X)).numpy()
df=pd.read_csv(ARCH,encoding='utf-8-sig'); df=df[df.regimen_actual!='Liquidado'].reset_index(drop=True)
LOG=['salario_mensual_actual','mensualidad_actual','monto_credito','valor_vivienda','saldo_actual','total_pagado']
LIN=['pti_actual','ltv_originacion','saldo_vs_monto','veces_pagado_vs_monto','edad_actual','pagos_esperados','plazo_meses','tasa_actual','salario_uma_originacion','meses_en_rea','mensualidades_vencidas','pagos_realizados','pagos_omitidos_acum']
CAT=['regimen_actual','unidad_actual']
def mat(d,cols=None):
    X=pd.DataFrame(index=d.index)
    for c in LOG: X[c]=np.log1p(d[c].clip(lower=0))
    for c in LIN: X[c]=d[c]
    X=X.join(pd.get_dummies(d[CAT],dtype=float))
    return X if cols is None else X.reindex(columns=cols,fill_value=0.0)
COLS=list(mat(df).columns)
ESC=['Saldo condonado','Ingreso inflado','Atraso borrado','Registro fabricado']
def ataque(nombre,d,frac,rng,ref,sev=None):
    d=d.copy(); idx=rng.choice(d.index,int(frac*len(d)),replace=False)
    if nombre==ESC[0]:
        hi=0.3 if sev is None else sev
        d.loc[idx,'saldo_actual']*=rng.uniform(0.0,hi,len(idx)); d.loc[idx,'saldo_vs_monto']=d.loc[idx,'saldo_actual']/d.loc[idx,'monto_credito']
    elif nombre==ESC[1]:
        lo,hi=(1.5,3.0) if sev is None else (sev,sev*1.5)
        d.loc[idx,'salario_mensual_actual']*=rng.uniform(lo,hi,len(idx)); d.loc[idx,'pti_actual']=d.loc[idx,'mensualidad_actual']/d.loc[idx,'salario_mensual_actual']
    elif nombre==ESC[2]:
        cand=d.index[d.mensualidades_vencidas>0]; idx=rng.choice(cand,min(len(idx),len(cand)),replace=False)
        d.loc[idx,['mensualidades_vencidas','pagos_omitidos_acum']]=0; d.loc[idx,'regimen_actual']='ROA'
    else:
        for c in LOG+LIN+CAT: d.loc[idx,c]=rng.choice(ref[c].values,len(idx))
    y=pd.Series(0,index=d.index); y.loc[idx]=1; return d,y
def run(seed,sweep=False):
    tr,tmp=train_test_split(df.index,test_size=0.30,random_state=seed); va,te=train_test_split(tmp,test_size=0.5,random_state=seed)
    Xa=mat(df); esc=StandardScaler().fit(Xa.loc[tr]); Z=lambda X:np.clip(esc.transform(X[COLS]),-6,6).astype(np.float32)
    Xtr,Xva,Xte=Z(Xa.loc[tr]),Z(Xa.loc[va]),Z(Xa.loc[te])
    ae=(TorchAE(seed).fit(Xtr) if ARGS.backend=='torch' else MLPRegressor(hidden_layer_sizes=(32,16,8,16,32),batch_size=512,learning_rate_init=1e-3,max_iter=150,early_stopping=True,n_iter_no_change=15,random_state=seed).fit(Xtr,Xtr))
    err=lambda X:(ae.predict(X)-X)**2
    ev=err(Xva); mu,sd=ev.mean(0),ev.std(0)+1e-6
    sc_ae=lambda X:((err(X)-mu)/sd).max(1)
    pca=PCA(n_components=8,random_state=seed).fit(Xtr)
    pe=(pca.inverse_transform(pca.transform(Xva))-Xva)**2; pmu,psd=pe.mean(0),pe.std(0)+1e-6
    sc_pca=lambda X:(((pca.inverse_transform(pca.transform(X))-X)**2-pmu)/psd).max(1)
    iso=IsolationForest(n_estimators=200,random_state=seed,n_jobs=2).fit(Xtr); sc_iso=lambda X:-iso.score_samples(X)
    rng=np.random.default_rng(seed)
    # supervisado: solo 2 ataques vistos
    parts,ys=[df.loc[tr]],[np.zeros(len(tr))]
    for e in ESC[:2]:
        d,y=ataque(e,df.loc[tr],0.05,rng,df.loc[tr]); s=y.index[y==1]; parts.append(d.loc[s]); ys.append(np.ones(len(s)))
    Xs=Z(mat(pd.concat(parts,ignore_index=True),COLS)); ysv=np.concatenate(ys)
    clf=MLPClassifier(hidden_layer_sizes=(64,32),batch_size=512,max_iter=100,early_stopping=True,n_iter_no_change=10,random_state=seed).fit(Xs,ysv)
    sc_mlp=lambda X:clf.predict_proba(X)[:,1]
    DET={'Autoencoder':sc_ae,'PCA (lineal)':sc_pca,'Isolation Forest':sc_iso,'MLP supervisado (2 ataques)':sc_mlp}
    thr={k:np.quantile(f(Xva),0.99) for k,f in DET.items()}
    out={'seed':seed,'mse_train':float((err(Xtr)).mean()),'mse_val':float(ev.mean()),'mse_test':float(err(Xte).mean()),'fpr_test':{k:float((f(Xte)>thr[k]).mean()) for k,f in DET.items()},'auc':{},'det':{}}
    rng2=np.random.default_rng(1000+seed)
    for e in ESC:
        d,y=ataque(e,df.loc[te],0.05,rng2,df.loc[tr]); X=Z(mat(d,COLS))
        for k,f in DET.items():
            s=f(X); out['auc'].setdefault(k,{})[e]=float(roc_auc_score(y,s)); out['det'].setdefault(k,{})[e]=float((s[y.values==1]>thr[k]).mean())
    if sweep:
        sw={}
        for e,levels in [(ESC[0],[0.9,0.6,0.3,0.1]),(ESC[1],[1.1,1.25,1.5,2.0])]:
            for lv in levels:
                d,y=ataque(e,df.loc[te],0.05,rng2,df.loc[tr],sev=lv); X=Z(mat(d,COLS)); s=sc_ae(X)
                sw[f'{e}|{lv}']={'auc':float(roc_auc_score(y,s)),'det':float((s[y.values==1]>thr['Autoencoder']).mean())}
        out['sweep']=sw
    return out
if __name__=='__main__':
    res=[]
    for sd in range(1,ARGS.semillas+1):
        t=time.time(); res.append(run(sd,sweep=(sd<=5))); print(sd,round(time.time()-t),'s',flush=True)
        json.dump(res,open(f'resultados_detector_{ARGS.backend}.json','w'))
