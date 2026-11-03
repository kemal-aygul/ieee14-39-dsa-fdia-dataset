# Merged classes (normal = none+drift / loadstep / dispatch / n1); pair+topo MLP; recall by size of the estimated change.
from common import h, unpack
import numpy as np, sys
sys.argv=[sys.argv[0],sys.argv[1]]; src=open('phys.py').read().split("print(f\"records")[0]
exec(src); y=np.where(y<=1,0,y-1); K=4; PN=['normal','loadstep','dispatch','n1']
mag=np.array([np.linalg.norm((h(*unpack(r['xh']),r['u'])-h(*unpack(r['xh0']),r['u0']))/sig) for r in R])
X=np.array([feats(r,'pair+topo') for r in R]); mu=X[~te].mean(0); sd=X[~te].std(0)+1e-9; X=(X-mu)/sd
pr=fit_softmax(X[~te],y[~te],hdim=64)(X[te]); yt=y[te]; mt=mag[te]
print("overall acc",round(np.mean(pr==yt),2))
for lo,hi in ((0,4),(4,8),(8,15),(15,1e9)):
    s=(mt>=lo)&(mt<hi)&(yt!=3)
    print(f"est. change norm [{lo},{hi if hi<1e9 else 'inf'}): n={s.sum():3d} acc(non-N1) {np.mean(pr[s]==yt[s]):.2f} | "+" ".join(f"{PN[c]} {np.mean(pr[s&(yt==c)]==c):.2f}({np.sum(s&(yt==c))})" for c in range(3)))
