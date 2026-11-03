# Controlled-size physical events per anchor: normal (none, drift), load step and PV dispatch change at sizes D (pu, 100 MVA base).
from common import *
rng=np.random.default_rng(31); NA=int(sys.argv[1]); D=[0.02,0.05,0.10,0.20,0.30]
rows=[]; rej={}
while len(rows)<NA:
    alpha=rng.uniform(0.9,1.1); lj=rng.uniform(0.95,1.05,len(P0)); pv=rng.uniform(0.1,0.5,4)
    A,why=set_point(alpha,lj,pv)
    if A is None: continue
    nb_=[('normal',0.0,-1,A)]
    B,_=set_point(alpha*rng.uniform(0.98,1.02),lj*rng.uniform(0.99,1.01,len(P0)),np.clip(pv+rng.normal(0,0.01,4),0.1,0.5))
    if B is not None: nb_.append(('normal',0.0,-1,B))
    for d in D:
        for typ in ('loadstep','dispatch'):
            for _ in range(10):
                s=rng.choice([-1,1])
                if typ=='loadstep':
                    k=int(rng.integers(len(P0)))
                    if s<0 and d>0.8*P0[k]*alpha*lj[k]: s=1
                    B,w2=set_point(alpha,lj,pv,lstep=(k,s*d)); bus=int(PQb[k])
                else:
                    g=int(rng.integers(4)); pv2=pv.copy(); pv2[g]+=s*d
                    if not 0.1<=pv2[g]<=0.5: pv2[g]=pv[g]-s*d
                    if not 0.1<=pv2[g]<=0.5: continue
                    B,w2=set_point(alpha,lj,pv2); bus=int(PVb[g])
                if B is None: rej[typ+':'+w2]=rej.get(typ+':'+w2,0)+1; continue
                nb_.append((typ,d,bus,B)); break
    rows.append(dict(aid=len(rows),A=A,nbrs=nb_))
cnt={}
for r in rows:
    for typ,d,_,_ in r['nbrs']: cnt[(typ,d)]=cnt.get((typ,d),0)+1
print("anchors",len(rows),"rejections",rej); print("counts",sorted(cnt.items()))
np.save('sweep_points.npy',np.array(rows,dtype=object),allow_pickle=True)
