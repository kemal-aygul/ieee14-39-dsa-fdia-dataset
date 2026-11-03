# Physical event-type identification (none/drift/loadstep/dispatch/n1) on clean records; snapshot vs pair; with/without topology.
import numpy as np, sys
R=np.load(sys.argv[1] if len(sys.argv)>1 else 'records.npy',allow_pickle=True); sig=np.load('meta.npz')['sig']
R=[r for r in R if r['fam']==0] if '--with-attacks' not in sys.argv else list(R)
rng=np.random.default_rng(1); aids=np.unique([r['aid'] for r in R]); rng.shuffle(aids); test_a=set(aids[:int(0.3*len(aids))])
te=np.array([r['aid'] in test_a for r in R]); y=np.array([r['ptype'] for r in R]); K=5
PN=['none','drift','loadstep','dispatch','n1']
def feats(r,view):
    f=[]
    if view.startswith('snap'): f=[r['z']/sig,r['rn']]
    if view.startswith('pair'): f=[(r['z']-r['z0'])/sig,r['xh']-r['xh0'],r['rn']]
    if view.endswith('+topo'): f+=[1-r['u'],1-r['u0']]
    return np.concatenate(f)
def fit_softmax(X,yy,hdim=0,ep=2000,lr=3e-3,wd=1e-3,seed=0):
    r=np.random.default_rng(seed); Y=np.eye(K)[yy]; d=X.shape[1]
    P=[r.normal(0,1/np.sqrt(d),(d,hdim)),np.zeros(hdim),r.normal(0,1/np.sqrt(hdim),(hdim,K)),np.zeros(K)] if hdim else [r.normal(0,0.01,(d,K)),np.zeros(K)]
    M=[np.zeros_like(q) for q in P]; V=[np.zeros_like(q) for q in P]
    def fwd(Z,P):
        if hdim: H=np.maximum(0,Z@P[0]+P[1]); return H,H@P[2]+P[3]
        return None,Z@P[0]+P[1]
    for k in range(1,ep+1):
        H,s=fwd(X,P); s-=s.max(1,keepdims=True); p=np.exp(s); p/=p.sum(1,keepdims=True); g=(p-Y)/len(yy)
        if hdim: gH=(g@P[2].T)*(H>0); G=[X.T@gH+wd*P[0],gH.sum(0),H.T@g+wd*P[2],g.sum(0)]
        else: G=[X.T@g+wd*P[0],g.sum(0)]
        for i in range(len(P)):
            M[i]=0.9*M[i]+0.1*G[i]; V[i]=0.999*V[i]+0.001*G[i]**2; P[i]=P[i]-lr*(M[i]/(1-0.9**k))/(np.sqrt(V[i]/(1-0.999**k))+1e-8)
    return lambda Z: fwd(Z,P)[1].argmax(1)
print(f"records {len(R)} (test anchors {len(test_a)})")
for view in ('snap','snap+topo','pair','pair+topo'):
    X=np.array([feats(r,view) for r in R]); mu=X[~te].mean(0); sd=X[~te].std(0)+1e-9; X=(X-mu)/sd
    for nm,hd in (('LR',0),('MLP',64)):
        pr=fit_softmax(X[~te],y[~te],hdim=hd)(X[te]); yt=y[te]
        cm=np.array([[np.sum((yt==i)&(pr==j)) for j in range(K)] for i in range(K)])
        rec=" ".join(f"{PN[i]} {cm[i,i]/cm[i].sum():.2f}" for i in range(K))
        print(f"{nm:3s} {view:10s} acc {np.mean(pr==yt):.2f} | recall: {rec}")
        if nm=='MLP' and view in ('snap+topo','pair+topo'): print("    confusion (rows true, cols pred: "+"/".join(PN)+")\n    "+str(cm).replace('\n','\n    '))
