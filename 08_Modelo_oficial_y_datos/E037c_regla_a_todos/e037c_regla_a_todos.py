"""E037c · La regla prerregistrada de E037 (5 condiciones) aplicada a TODOS los modelos candidatos, no solo a la logística con curvas.
Cada candidato se compara contra A (logística lineal calibrada, oficial). Todos se calibran con isotónica en 2021 (igual que A) para que el Brier sea comparable.
Uso:  python e037c_regla_a_todos.py --fotos RUTA\\fotos_anuales_infonavit_v5.csv --etiqueta s42 --B 500
Requiere: pandas, scikit-learn, xgboost, tensorflow. Resultado: E037c_<etiqueta>_resultados.csv y .json"""
import argparse, json, os, time, warnings
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','3'); warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder, SplineTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import roc_auc_score, brier_score_loss
ap=argparse.ArgumentParser(); ap.add_argument('--fotos',required=True); ap.add_argument('--etiqueta',default='s42'); ap.add_argument('--B',type=int,default=500); ap.add_argument('--semillas',default='42,1,2'); a=ap.parse_args()
UMA_D={2016:73.04,2017:75.49,2018:80.60,2019:84.49,2020:86.88,2021:89.62,2022:96.22,2023:103.74,2024:108.57,2025:113.14}
NUM=['edad','antiguedad_credito_anios','pti','ingreso_umas','meses_rea_racha','mensualidades_vencidas']; CAT=['situacion_laboral','tipo_credito','producto']
SPL=['edad','meses_rea_racha']; LIN=[c for c in NUM if c not in SPL]
f=pd.read_csv(a.fotos,encoding='utf-8-sig')
f['edad']=f.edad_originacion+(f.anio_foto-f.anio_originacion); f['antiguedad_credito_anios']=(f.meses_credito/12).round(2)
f['ingreso_umas']=f.salario_mensual/(f.anio_foto.map(UMA_D)*30.4)
f['situacion_laboral']=f.regimen.map({'ROA':'Con empleo formal','REA':'Sin empleo formal','Prórroga':'Sin empleo formal (en prórroga)'})
f['tipo_credito']=f.unidad_vigente.map({'VSM (UMI)':'En veces salario mínimo (VSM)','Pesos creciente':'En pesos, mensualidad creciente','Pesos fijo':'En pesos, pago fijo'})
assert f[NUM+CAT].notna().all().all()
tr,va,te=(f.anio_foto<=2020).values,(f.anio_foto==2021).values,(f.anio_foto>=2022).values
X,y=f[NUM+CAT],f.vence_12m.values; yte=y[te]; ids=f.id_credito.values[te]
def pre(spl=False):
    t=[('n',StandardScaler(),NUM if not spl else LIN),('c',OneHotEncoder(handle_unknown='ignore'),CAT)]
    return ColumnTransformer(([('s',SplineTransformer(n_knots=5,degree=3),SPL)] if spl else [])+t)
def u80(sv): return float(np.quantile(sv[y[va]==1],0.20))
def listo(sv,st):
    iso=IsotonicRegression(out_of_bounds='clip').fit(sv,y[va]); return st,iso.predict(st),u80(sv)
mA=Pipeline([('p',pre()),('m',LogisticRegression(max_iter=3000))]).fit(X[tr],y[tr]); SA=listo(mA.predict_proba(X[va])[:,1],mA.predict_proba(X[te])[:,1])
k=int((SA[0]>=SA[2]).sum()); print(f'[{a.etiqueta}] A: AUC {roc_auc_score(yte,SA[0]):.4f} | k={k:,} ({k/te.sum():.1%}) eventos={yte.sum():,}',flush=True)
cand={}
mB=Pipeline([('p',pre(True)),('m',LogisticRegression(max_iter=3000))]).fit(X[tr],y[tr]); cand['B. Logística con curvas']=listo(mB.predict_proba(X[va])[:,1],mB.predict_proba(X[te])[:,1])
from xgboost import XGBClassifier
import tensorflow as tf; from tensorflow import keras; from tensorflow.keras import layers
tf.config.threading.set_intra_op_parallelism_threads(2)
pp=ColumnTransformer([('num',StandardScaler(),NUM),('cat',OneHotEncoder(handle_unknown='ignore',sparse_output=False),CAT)])
A_tr=pp.fit_transform(X[tr]).astype('float32'); A_va=pp.transform(X[va]).astype('float32'); A_te=pp.transform(X[te]).astype('float32')
lg=lambda p:np.log(np.clip(p,1e-6,1-1e-6)/(1-np.clip(p,1e-6,1-1e-6)))
for seed in [int(s) for s in a.semillas.split(',')]:
    t0=time.time(); tf.keras.utils.set_random_seed(seed); es=np.random.default_rng(seed).random(len(A_tr))<0.15
    rf=Pipeline([('p',pre()),('m',RandomForestClassifier(n_estimators=300,min_samples_leaf=50,max_features='sqrt',n_jobs=-1,random_state=seed))]).fit(X[tr],y[tr])
    xgb=XGBClassifier(n_estimators=400,max_depth=4,learning_rate=0.05,subsample=0.8,colsample_bytree=0.8,min_child_weight=20,eval_metric='logloss',random_state=seed,n_jobs=-1).fit(A_tr,y[tr])
    r1=MLPClassifier(hidden_layer_sizes=(32,16),activation='relu',solver='adam',learning_rate_init=0.001,alpha=1e-4,batch_size=512,max_iter=200,early_stopping=True,validation_fraction=0.15,n_iter_no_change=10,random_state=seed).fit(A_tr,y[tr])
    paro=lambda:keras.callbacks.EarlyStopping(monitor='val_loss',patience=10,restore_best_weights=True)
    r2=keras.Sequential([keras.Input(shape=(A_tr.shape[1],)),layers.Dense(64,activation='relu'),layers.BatchNormalization(),layers.Dropout(0.3),layers.Dense(32,activation='relu'),layers.Dropout(0.2),layers.Dense(16,activation='relu'),layers.Dense(1,activation='sigmoid')])
    r2.compile(optimizer=keras.optimizers.Adam(0.001),loss='binary_crossentropy'); r2.fit(A_tr[~es],y[tr][~es],validation_data=(A_tr[es],y[tr][es]),epochs=200,batch_size=512,callbacks=[paro()],verbose=0)
    ent=keras.Input(shape=(A_tr.shape[1],)); wide=layers.Dense(1)(ent); deep=layers.Dense(64,activation='relu')(ent); deep=layers.Dropout(0.3)(deep); deep=layers.Dense(32,activation='relu')(deep); deep=layers.Dense(1)(deep)
    r3=keras.Model(ent,layers.Activation('sigmoid')(layers.Add()([wide,deep]))); r3.compile(optimizer=keras.optimizers.Adam(0.001),loss='binary_crossentropy'); r3.fit(A_tr[~es],y[tr][~es],validation_data=(A_tr[es],y[tr][es]),epochs=200,batch_size=512,callbacks=[paro()],verbose=0)
    P=lambda Z:np.column_stack([r1.predict_proba(Z)[:,1],r2.predict(Z,verbose=0,batch_size=8192).ravel(),r3.predict(Z,verbose=0,batch_size=8192).ravel()])
    Pv,Pt=P(A_va),P(A_te); meta=LogisticRegression(C=1.0,max_iter=1000).fit(lg(Pv),y[va])
    for nom,(sv,st) in {'Random Forest':(rf.predict_proba(X[va])[:,1],rf.predict_proba(X[te])[:,1]),'XGBoost':(xgb.predict_proba(A_va)[:,1],xgb.predict_proba(A_te)[:,1]),'Red 1 MLP':(Pv[:,0],Pt[:,0]),'Red 2 profunda':(Pv[:,1],Pt[:,1]),'Red 3 Wide & Deep':(Pv[:,2],Pt[:,2]),'Stacking (3 redes + logística)':(meta.predict_proba(lg(Pv))[:,1],meta.predict_proba(lg(Pt))[:,1])}.items():
        cand[f'{nom} [semilla del modelo {seed}]']=listo(sv,st)
    print('semilla',seed,f'{time.time()-t0:.0f} s',flush=True)
def top_k(s,kk):
    m=np.zeros(len(s),bool); m[np.argsort(-s,kind='stable')[:kk]]=True; return m
def met(yy,s,p,kk):
    m=top_k(s,kk); return roc_auc_score(yy,s),(m&(yy==1)).sum()/yy.sum(),brier_score_loss(yy,p)
uc,inv=np.unique(ids,return_inverse=True); filas=pd.Series(np.arange(len(ids))).groupby(inv).apply(np.array).values
rng=np.random.default_rng(2037); draws=[]
for _ in range(a.B):
    idx=np.concatenate([filas[i] for i in rng.integers(0,len(filas),len(filas))]); draws.append((idx,max(1,int(round(k*len(idx)/len(yte))))))
A_b=np.array([met(yte[i],SA[0][i],SA[1][i],kk) for i,kk in draws])
g=f.loc[te,['sexo','situacion_laboral','tipo_credito']].copy(); g['edad_g']=pd.cut(f.loc[te,'edad'],[0,29,59,200],labels=['<30','30-59','60+']); g['ing']=np.where(f.loc[te,'ingreso_umas']<=2.6,'≤2.6','>2.6'); g['y']=yte; alA=top_k(SA[0],k)
out=[]
for nom,(s,p,u) in cand.items():
    t0=time.time(); Bb=np.array([met(yte[i],s[i],p[i],kk) for i,kk in draws]); D=Bb-A_b
    ic=lambda j:(float(np.quantile(D[:,j],.025)),float(np.quantile(D[:,j],.975)))
    alB=top_k(s,k); peor=0.0; pg=''
    for col in ['sexo','situacion_laboral','tipo_credito','edad_g','ing']:
        for v,d in g.assign(alA=alA,alB=alB).groupby(col,observed=True):
            ev=d[d.y==1]
            if len(ev):
                dif=(ev.alB.mean()-ev.alA.mean())*100
                if dif<peor: peor,pg=dif,f'{col}={v}'
    c1,c2,c3,c5=ic(0)[0]>0.005,ic(1)[0]>0,ic(2)[1]<=0,peor>=-5
    al_u=(s>=u); pt=met(yte,s,p,k)
    out.append({'modelo':nom,'AUC':pt[0],'dAUC':pt[0]-roc_auc_score(yte,SA[0]),'dAUC_li':ic(0)[0],'dAUC_ls':ic(0)[1],'dSens_k_li':ic(1)[0],'dSens_k_ls':ic(1)[1],'dBrier':pt[2]-brier_score_loss(yte,SA[1]),'dBrier_li':ic(2)[0],'dBrier_ls':ic(2)[1],
                'peor_grupo_pp':peor,'peor_grupo':pg,'c1_AUC':c1,'c2_sens':c2,'c3_Brier':c3,'c5_equidad':c5,'cumple_1235':c1 and c2 and c3 and c5,'alertas_pct_umbral_propio':al_u.mean()})
    print(f"{nom:45s} dAUC {pt[0]-roc_auc_score(yte,SA[0]):+.4f} [{ic(0)[0]:+.4f},{ic(0)[1]:+.4f}] dSens [{ic(1)[0]:+.4f}] dBrier ls {ic(2)[1]:+.5f} peor {peor:+.1f}pp ({pg}) -> c1{int(c1)} c2{int(c2)} c3{int(c3)} c5{int(c5)}  {time.time()-t0:.0f}s",flush=True)
R=pd.DataFrame(out); R.to_csv(f'E037c_{a.etiqueta}_resultados.csv',index=False); json.dump({'etiqueta':a.etiqueta,'B':a.B,'k':k,'resultados':out},open(f'E037c_{a.etiqueta}_resultados.json','w'),indent=1,default=float)
