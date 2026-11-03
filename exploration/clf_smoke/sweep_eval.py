# Event-type identifiability vs size: physics GLRT (injection-change signatures) vs pair-view MLP.
from common import *
exec(open('phys.py').read().split("def feats")[1].join(["",""]) if False else "")
src=open('phys.py').read(); exec(src[src.index("def fit_softmax"):src.index("print(f\"records")])
scale=float(sys.argv[1]); R=np.load(f'sweep_rec_{scale}.npy',allow_pickle=True)
s_=sig.copy(); s_[~np.isin(np.arange(m),zi)]*=scale
CL={'normal':0,'loadstep':1,'dispatch':2}; y=np.array([CL[r['typ']] for r in R]); dd=np.array([r['d'] for r in R]); busv=np.array([r['bus'] for r in R])
rng=np.random.default_rng(1); aids=np.unique([r['aid'] for r in R]); rng.shuffle(aids); test_a=set(aids[:int(0.3*len(aids))])
te=np.array([r['aid'] in test_a for r in R])
# ---- physics GLRT ----
bus_ids=np.array(ss.Bus.idx.v); PVset=set(PVb.tolist())
keepP=[i for i in range(nb) if i!=REF]; keepQ=[i for i in range(nb) if i!=REF and i not in PVset]
def obs(r):
    zt=h(*unpack(r['xh']),r['u']); z0=h(*unpack(r['xh0']),r['u'])
    dP=zt[nb:2*nb]-z0[nb:2*nb]; dQ=zt[2*nb:3*nb]-z0[2*nb:3*nb]; return np.r_[dP[keepP],dQ[keepQ]]
O=np.array([obs(r) for r in R]); sd=O[(~te)&(y==0)].std(0)+1e-9; Wd=1/sd**2
H=[]  # (class, bus_id, signature)
for k,b in enumerate(PQb):
    sP=np.zeros(nb); sQ=np.zeros(nb); sP[b]=-1; sQ[b]=-Q0[k]/P0[k]; H.append((1,b,np.r_[sP[keepP],sQ[keepQ]]))
for g,b in enumerate(PVb):
    sP=np.zeros(nb); sP[b]=1; H.append((2,b,np.r_[sP[keepP],np.zeros(nb)[keepQ]]))
S=np.array([h_[2] for h_ in H]); gain=(O@(S*Wd).T)**2/np.sum(S**2*Wd,1)   # matched-filter statistic per hypothesis
best=gain.argmax(1); gmax=gain.max(1)
def glrt(tau): return np.where(gmax<tau,0,np.array([H[i][0] for i in best])), np.array([H[i][1] for i in best])
taus=np.quantile(gmax[~te],np.linspace(0.05,0.95,91)); acc=[np.mean(glrt(t)[0][~te]==y[~te]) for t in taus]; tau=taus[int(np.argmax(acc))]
pg,pbus=glrt(tau)
# ---- pair MLP ----
X=np.array([np.r_[(r['z']-r['z0'])/s_,r['xh']-r['xh0'],r['rn']] for r in R]); mu=X[~te].mean(0); sdX=X[~te].std(0)+1e-9; X=(X-mu)/sdX
K=3; pm=fit_softmax(X[~te],y[~te],hdim=64)(X[te])
yt=y[te]; dt=dd[te]; bt=busv[te]; pgt=pg[te]; pbt=pbus[te]
mixed=np.isin(bt,[bidx[2],bidx[3],bidx[6]])  # buses with both load and PV gen (internal index)
print(f"=== sigma scale {scale} (test records {te.sum()}) | normal recall GLRT {np.mean(pgt[yt==0]==0):.2f} MLP {np.mean(pm[yt==0]==0):.2f}")
print(" size(MW)  | GLRT(non-mixed) loadstep dispatch  bus-loc(ok type) | MLP loadstep dispatch | GLRT type acc at non-mixed buses")
for d in sorted(set(dt[yt>0])):
    L_=(yt==1)&(dt==d); G_=(yt==2)&(dt==d); E=(yt>0)&(dt==d); ok=E&(pgt==yt)
    print(f" {d*100:6.0f}    |   {np.mean(pgt[L_&~mixed]==1):.2f}       {np.mean(pgt[G_&~mixed]==2):.2f}       {np.mean(pbt[ok]==bt[ok]):.2f}          |   {np.mean(pm[L_]==1):.2f}     {np.mean(pm[G_]==2):.2f}   |   {np.mean(pgt[E&~mixed]==yt[E&~mixed]):.2f}")
E=(yt>0)&mixed; print(f" mixed-bus events (2,3,6): GLRT type acc {np.mean(pgt[E]==yt[E]):.2f}, MLP type acc {np.mean(pm[E]==yt[E]):.2f}  (n={E.sum()})")
