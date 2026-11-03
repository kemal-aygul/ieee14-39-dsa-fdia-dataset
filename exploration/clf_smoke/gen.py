from common import *
NA=int(sys.argv[1]) if len(sys.argv)>1 else 200
LJ_LO,LJ_HI=(float(sys.argv[2]),float(sys.argv[3])) if len(sys.argv)>3 else (0.95,1.05)
reasons={}; rows=[]; T0=time.time()
def rand_pv(): return rng.uniform(0.1,0.5,4)
aid=0
while aid<NA:
    alpha=rng.uniform(0.9,1.1); lj=rng.uniform(LJ_LO,LJ_HI,len(P0)); pv=rand_pv()
    A,why=set_point(alpha,lj,pv); reasons[why]=reasons.get(why,0)+1
    if A is None: continue
    nbrs=[('none',A)]
    tries={'drift':0,'loadstep':0,'dispatch':0,'n1':0}
    for typ in tries:
        for _ in range(8):
            if typ=='drift': B,w2=set_point(alpha*rng.uniform(0.98,1.02),lj*rng.uniform(0.99,1.01,len(P0)),np.clip(pv+rng.normal(0,0.01,4),0.1,0.5))
            elif typ=='loadstep':
                k=rng.integers(len(P0)); dp=rng.choice([-1,1])*rng.uniform(0.05,0.20); dp=max(dp,-0.8*P0[k]*alpha*lj[k])
                B,w2=set_point(alpha,lj,pv,lstep=(k,dp))
            elif typ=='dispatch':
                pv2=pv.copy(); i,j=rng.choice(4,2,replace=False); d=rng.uniform(0.05,0.15); pv2[i]+=d; pv2[j]-=rng.uniform(0,d)
                if np.any(pv2<0.1) or np.any(pv2>0.5): continue
                B,w2=set_point(alpha,lj,pv2)
            else: B,w2=set_point(alpha,lj,pv,uline=int(rng.choice(N1)))
            reasons[typ+':'+w2]=reasons.get(typ+':'+w2,0)+1
            if B is not None: nbrs.append((typ,B)); break
    rows.append(dict(aid=aid,A=A,nbrs=nbrs)); aid+=1
print("anchors",NA,"PF time s",round(time.time()-T0,1)); print("reasons",reasons)
np.save('points.npy',np.array(rows,dtype=object),allow_pickle=True)
np.savez('meta.npz',kind=kind,rtu=rtu,sig=sig,attackable=attackable,sha=SHA)
