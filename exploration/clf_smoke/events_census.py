# Census of discrete physical-event scenarios on ieee14_full and their PF feasibility (base point + random anchors).
from common import *
import itertools
rng=np.random.default_rng(11); D=[0.02,0.05,0.10,0.20,0.30]; NANC=int(sys.argv[1])
bus_id=lambda i: ss.Bus.idx.v[i]
N1=[k for k in range(nl) if connected(k)]; ISL=[k for k in range(nl) if k not in N1]
print("branches:",nl,"(transformers:",int(sum(L.trans.v)),") | islanding outages:",[(bus_id(f[k]),bus_id(t[k])) for k in ISL])
def gen_trip(alpha,lj,pv,g):
    ix=ss.PV.idx.v[g]; ss.PV.set('u',ix,0.0,attr='v')
    try: A,why=set_point(alpha,lj,pv)
    finally: ss.PV.set('u',ix,1.0,attr='v')
    return A,why
def anchors():
    yield 'base',1.0,np.ones(len(P0)),PVp0.copy()
    n=0
    while n<NANC:
        a=rng.uniform(0.9,1.1); lj=rng.uniform(0.95,1.05,len(P0)); pv=rng.uniform(0.1,0.5,4)
        if set_point(a,lj,pv)[0] is None: continue
        n+=1; yield 'rand',a,lj,pv
res={}  # scenario -> list of outcome strings
def rec(key,out): res.setdefault(key,[]).append(out)
for kind_,a,lj,pv in anchors():
    tag=kind_
    for k in range(len(P0)):
        for d in D:
            for s in (1,-1):
                key=('loadstep',bus_id(PQb[k]),s*d)
                if s<0 and d>0.8*P0[k]*a*lj[k]: rec(key,(tag,'impossible')); continue
                rec(key,(tag,set_point(a,lj,pv,lstep=(k,s*d))[1]))
    for g in range(4):
        for d in D:
            for s in (1,-1):
                key=('dispatch',bus_id(PVb[g]),s*d); pv2=pv.copy(); pv2[g]+=s*d
                if not 0.1<=pv2[g]<=0.5: rec(key,(tag,'pmin_pmax')); continue
                rec(key,(tag,set_point(a,lj,pv2)[1]))
    for k in N1: rec(('n1',(bus_id(f[k]),bus_id(t[k])),0),(tag,set_point(a,lj,pv,uline=k)[1]))
    for g in range(4): rec(('gentrip',bus_id(PVb[g]),0),(tag,gen_trip(a,lj,pv,g)[1]))
    for j in range(ss.Shunt.n):
        ix=ss.Shunt.idx.v[j]; ss.Shunt.set('u',ix,0.0,attr='v')
        try: rec(('shunt_off',ss.Shunt.bus.v[j],0),(tag,set_point(a,lj,pv)[1]))
        finally: ss.Shunt.set('u',ix,1.0,attr='v')
set_point(1.0,np.ones(len(P0)),PVp0)
np.save('events_census.npy',np.array([res],dtype=object),allow_pickle=True)
from collections import Counter
for typ in ('loadstep','dispatch','n1','gentrip','shunt_off'):
    keys=[k for k in res if k[0]==typ]
    base_ok=sum(1 for k in keys if res[k][0]==('base','ok'))
    frac=np.mean([np.mean([o=='ok' for tg,o in res[k] if tg=='rand']) for k in keys])
    why=Counter(o for k in keys for tg,o in res[k] if tg=='rand' and o!='ok')
    print(f"\n{typ}: discrete scenarios {len(keys)} | feasible at base {base_ok} | mean feasible share over {NANC} random anchors {frac:.2f} | rejections {dict(why)}")
    if typ in ('loadstep','dispatch'):
        for b in sorted(set(k[1] for k in keys)):
            row=[]
            for d in D:
                for s in (1,-1):
                    o=[x for tg,x in res[(typ,b,s*d)] if tg=='rand']; row.append(f"{'+' if s>0 else '-'}{int(d*100)}:{np.mean([x=='ok' for x in o]):.2f}")
            print(f"  bus {b:2d}: "+" ".join(row))
    else:
        for k in keys:
            o=[x for tg,x in res[k] if tg=='rand']; print(f"  {k[1]}: base {res[k][0][1]}, random-anchor feasible {np.mean([x=='ok' for x in o]):.2f} {dict(Counter(x for x in o if x!='ok'))}")
