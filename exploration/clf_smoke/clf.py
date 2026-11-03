# Simple classifiers (numpy only): logistic regression + 1-hidden-layer MLP; anchor-grouped split.
import numpy as np
R=np.load('records.npy',allow_pickle=True); meta=np.load('meta.npz'); sig=meta['sig']
rng=np.random.default_rng(1); aids=np.unique([r['aid'] for r in R]); rng.shuffle(aids)
test_a=set(aids[:int(0.3*len(aids))]); val_a=set(aids[int(0.3*len(aids)):int(0.45*len(aids))])
te=np.array([r['aid'] in test_a for r in R]); va=np.array([r['aid'] in val_a for r in R]); tr=~te&~va; y=np.array([r['y'] for r in R]); fam=np.array([r['fam'] for r in R]); pt=np.array([r['ptype'] for r in R])
def feats(r,view):
    rn=r['rn']; f=[rn,np.abs(rn),[r['J'],np.max(np.abs(rn))]]
    if view in ('snap','pair'): f+=[r['z']/sig,1-r['u']]
    if view=='zonly': f=[r['z']/sig,1-r['u']]
    if view=='snap_noZI': f=[np.delete(rn,ZI),np.abs(np.delete(rn,ZI)),r['z']/sig,1-r['u']]
    if view=='pair': f+=[(r['z']-r['z0'])/sig,1-r['u0'],r['xh']-r['xh0']]
    return np.concatenate(f)
def auc(s,yy):
    o=np.argsort(s); rk=np.empty(len(s)); rk[o]=np.arange(1,len(s)+1); p=yy==1
    return (rk[p].sum()-p.sum()*(p.sum()+1)/2)/(p.sum()*(~p).sum())
def fit_lr(X,yy,Xv=None,yv=None,lam=1e-2,it=300,lr=0.1):
    wcl=np.where(yy==1,0.5/yy.mean(),0.5/(1-yy.mean())); wv=np.zeros(X.shape[1]); b=0.0; mW=np.zeros_like(wv); vW=np.zeros_like(wv); mb=vb=0
    for k in range(1,it*5+1):
        p=1/(1+np.exp(-(X@wv+b))); g=wcl*(p-yy); gw=X.T@g/len(yy)+lam*wv; gb=g.mean()
        mW=0.9*mW+0.1*gw; vW=0.999*vW+0.001*gw**2; mb=0.9*mb+0.1*gb; vb=0.999*vb+0.001*gb**2
        wv-=lr*0.1*(mW/(1-0.9**k))/(np.sqrt(vW/(1-0.999**k))+1e-8); b-=lr*0.1*(mb/(1-0.9**k))/(np.sqrt(vb/(1-0.999**k))+1e-8)
    return lambda Z: Z@wv+b
def fit_mlp(X,yy,Xv,yv,hdim=64,ep=1500,lr=3e-3,wd=1e-3,seed=0):
    best=(-1,None)
    r=np.random.default_rng(seed); W1=r.normal(0,1/np.sqrt(X.shape[1]),(X.shape[1],hdim)); b1=np.zeros(hdim); W2=r.normal(0,1/np.sqrt(hdim),hdim); b2=0.0
    P=[W1,b1,W2,np.array(b2)]; M=[np.zeros_like(q) for q in P]; V=[np.zeros_like(q) for q in P]
    wcl=np.where(yy==1,0.5/yy.mean(),0.5/(1-yy.mean()))
    for k in range(1,ep+1):
        Hh=np.maximum(0,X@P[0]+P[1]); s=Hh@P[2]+P[3]; p=1/(1+np.exp(-s)); g=wcl*(p-yy)/len(yy)
        gW2=Hh.T@g+wd*P[2]; gb2=g.sum(); gH=np.outer(g,P[2])*(Hh>0); gW1=X.T@gH+wd*P[0]; gb1=gH.sum(0)
        for i,gr in enumerate([gW1,gb1,gW2,np.array(gb2)]):
            M[i]=0.9*M[i]+0.1*gr; V[i]=0.999*V[i]+0.001*gr**2; P[i]=P[i]-lr*(M[i]/(1-0.9**k))/(np.sqrt(V[i]/(1-0.999**k))+1e-8)
        if k%50==0:
            a=auc(np.maximum(0,Xv@P[0]+P[1])@P[2]+P[3],yv)
            if a>best[0]: best=(a,[q.copy() for q in P])
    Q=best[1]; return lambda Z: np.maximum(0,Z@Q[0]+Q[1])@Q[2]+Q[3]
ZI=np.where(meta['sig']<1e-3)[0]
FN=['C1_offset','C2_xhat_full','C2_xhat_Vtrusted','C2o_xstar_full']; PN=['none','drift','loadstep','dispatch','n1']
def report(name,s_va,s_te):
    thr=np.quantile(s_va[y[va]==0],0.95)  # 5% FPR on validation clean
    yt=y[te]; ft=fam[te]; ptt=pt[te]
    out=f"{name:24s} AUC/TPR@5%: "+" ".join(f"{FN[i-1][:12]} {auc(s_te[(ft==0)|(ft==i)],yt[(ft==0)|(ft==i)]):.2f}/{np.mean(s_te[ft==i]>thr):.2f}" for i in range(1,5))
    out+=" | FPR: "+" ".join(f"{PN[i]} {np.mean(s_te[(ft==0)&(ptt==i)]>thr):.2f}" for i in range(5))
    print(out)
print(f"records {len(R)}, train/val/test anchors {len(aids)-len(test_a)-len(val_a)}/{len(val_a)}/{len(test_a)}, clean {np.sum(y==0)}, attacked {np.sum(y==1)}")
J=np.array([r['J'] for r in R]); lnr=np.array([np.max(np.abs(r['rn'])) for r in R])
report("BDD chi2 (J)",J[va],J[te]); report("BDD LNR",lnr[va],lnr[te])
for view in ('res','zonly','snap','snap_noZI','pair'):
    X=np.array([feats(r,view) for r in R]); mu=X[tr].mean(0); sd=X[tr].std(0)+1e-9; X=(X-mu)/sd
    for nm,fit in (('LR',fit_lr),('MLP',fit_mlp)):
        mdl=fit(X[tr],y[tr],X[va],y[va]); report(f"{nm} view={view}",mdl(X[va]),mdl(X[te]))
