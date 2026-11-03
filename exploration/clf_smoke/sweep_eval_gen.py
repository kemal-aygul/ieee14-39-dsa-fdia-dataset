# Same GLRT, measurement set extended with PV generator active-power output channels (telemetry, sigma = P sigma x scale).
import sys
src=open('sweep_eval.py').read(); src=src[:src.index("# ---- pair MLP ----")]; exec(src)
P=np.load('sweep_points.npy',allow_pickle=True); pairs=[(r['A'],B) for r in P for _,_,_,B in r['nbrs']]
assert len(pairs)==len(R)
g=np.random.default_rng(5); sgen=0.02*scale
G=np.array([(B['pg'][1:]+g.normal(0,sgen,4))-(A['pg'][1:]+g.normal(0,sgen,4)) for A,B in pairs])
O2=np.c_[O,G]; sd2=O2[(~te)&(y==0)].std(0)+1e-9; W2=1/sd2**2
S2=np.array([np.r_[sg,np.eye(4)[list(PVb).index(b)] if c==2 else np.zeros(4)] for c,b,sg in H])
gain2=(O2@(S2*W2).T)**2/np.sum(S2**2*W2,1); best2=gain2.argmax(1); gm2=gain2.max(1)
def glrt2(t): return np.where(gm2<t,0,np.array([H[i][0] for i in best2])),np.array([H[i][1] for i in best2])
taus=np.quantile(gm2[~te],np.linspace(0.05,0.95,91)); tau2=taus[int(np.argmax([np.mean(glrt2(t)[0][~te]==y[~te]) for t in taus]))]
p2,b2=glrt2(tau2); p2t=p2[te]; b2t=b2[te]; yt=y[te]; dt=dd[te]; bt=busv[te]; mixed=np.isin(bt,[bidx[2],bidx[3],bidx[6]])
print(f"=== sigma scale {scale}, with PV gen P channels | normal recall {np.mean(p2t[yt==0]==0):.2f}")
print(" size(MW) | type acc: non-mixed  mixed(2,3,6) | bus-loc (correct type)")
for d in sorted(set(dt[yt>0])):
    E=(yt>0)&(dt==d); ok=E&(p2t==yt)
    print(f" {d*100:6.0f}   |        {np.mean(p2t[E&~mixed]==yt[E&~mixed]):.2f}        {np.mean(p2t[E&mixed]==yt[E&mixed]):.2f}      |   {np.mean(b2t[ok]==bt[ok]):.2f}")
