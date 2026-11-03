# Shortcut check: does a hand-made "operating-point plausibility" score explain the MLP's stealthy-FDIA signal?
from common import *
exec(open('clf.py').read().split("def fit_lr")[0])   # reuse split, auc
FN=['C1_offset','C2_xhat_full','C2_xhat_Vtrusted','C2o_xstar_full']; PN=['none','drift','loadstep','dispatch','n1']
def score(r):
    th,V=unpack(r['xh']); zz=h(th,V,r['u']); Pinj=zz[nb:2*nb]; Qinj=zz[2*nb:3*nb]
    ratio=-Pinj[PQb]/P0                          # implied load / base load per PQ bus (bus 2,3,6 mix gen: use pure-load buses)
    pure=[i for i,b in enumerate(PQb) if b not in PVb and b!=REF]
    rr=ratio[pure]; med=np.median(rr)
    gen=Pinj[PVb]+(-0 if True else 0)            # PV-bus net injection = gen - load
    return np.max(np.abs(rr/med-1)) 
s=np.array([score(r) for r in R]); yt=y[te]; ft=fam[te]
print("plausibility score (max load-ratio deviation) AUC on test:",
      " ".join(f"{FN[i-1][:12]} {auc(s[te][(ft==0)|(ft==i)],yt[(ft==0)|(ft==i)]):.2f}" for i in range(1,5)))
for p in range(5): print(PN[p], "clean median score", round(np.median(s[(y==0)&(pt==p)]),3))
print("attacked median score", round(np.median(s[y==1]),3))
