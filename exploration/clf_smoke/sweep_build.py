# Noisy measurements + flat-start SSE for sweep points at a noise scale (zero-injection virtual σ unchanged).
from common import *
scale=float(sys.argv[1]); rng=np.random.default_rng(int(100*scale))
s_=sig.copy(); s_[~np.isin(np.arange(m),zi)]*=scale; w=1/s_**2
rows=np.load('sweep_points.npy',allow_pickle=True); out=[]; fails=0; T0=time.time()
def meas(P): return h(P['th'],P['V'],P['u'])+rng.normal(0,s_)
for r in rows:
    A=r['A']; z0=meas(A); s0=wls(z0,A['u'],w)
    if s0 is None: fails+=1; continue
    for typ,d,bus,B in r['nbrs']:
        z=meas(B); s=wls(z,B['u'],w)
        if s is None: fails+=1; continue
        out.append(dict(aid=r['aid'],typ=typ,d=d,bus=bus,z=z,z0=z0,rn=s[3],xh=s[0],xh0=s0[0],u=B['u']))
print(f"scale {scale}: records {len(out)} SSE fails {fails} time {time.time()-T0:.0f}s")
np.save(f'sweep_rec_{scale}.npy',np.array(out,dtype=object),allow_pickle=True)
