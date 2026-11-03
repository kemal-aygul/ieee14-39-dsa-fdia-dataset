# Noisy measurements, flat-start WLS SSE, cyber overlays; one record per (anchor, neighbour, family).
from common import *
rng=np.random.default_rng(7)
rows=np.load('points.npy',allow_pickle=True); w=1/sig**2; n=2*nb-1
def xs_of(P): return np.r_[np.delete(P['th'],REF),P['V']]
def meas(P): return h(P['th'],P['V'],P['u'])+rng.normal(0,sig)
# physical change magnitudes -> attack magnitude distribution (overlap requirement)
mags=[np.linalg.norm((h(B['th'],B['V'],B['u'])-h(r['A']['th'],r['A']['V'],r['A']['u']))/sig)
      for r in rows for typ,B in r['nbrs'] if typ in ('loadstep','dispatch','drift')]
mags=np.array(mags); print("physical ||dh/sig|| pct 10/50/90:",np.round(np.percentile(mags,[10,50,90]),1))
def stealthy(x0,u,angle_only):
    Hm=jac(x0,u); nt=rng.integers(1,4); tb=rng.choice([i for i in range(nb) if i!=REF],nt,replace=False)
    cols=[ (i if i<REF else i-1) for i in tb]+([] if angle_only else [nb-1+i for i in tb])
    allowed=np.zeros(n,bool); allowed[:nb-1]=True
    if not angle_only: allowed[:]=True
    c=np.zeros(n); c[cols]=rng.normal(0,1,len(cols))
    # keep zero-injection (non-attackable) channels unchanged to first order, within allowed state directions
    Hz=Hm[zi][:,allowed]; ca=c[allowed]; ca=ca-np.linalg.pinv(Hz)@(Hz@ca); c=np.zeros(n); c[allowed]=ca
    target=rng.choice(mags)
    for _ in range(3):
        a=hx(x0+c,u)-hx(x0,u); a[zi]=0; nrm=np.linalg.norm(a/sig); c*=target/max(nrm,1e-12)
    for _ in range(5):  # Newton correction: keep zero-injection channels exactly unchanged (nonlinear)
        dz=hx(x0+c,u)[zi]-hx(x0,u)[zi]; Hz=jac(x0+c,u)[zi][:,allowed]; c[allowed]-=np.linalg.pinv(Hz)@dz
    a=hx(x0+c,u)-hx(x0,u); leak=np.max(np.abs(a[zi])/sig[zi]); a[zi]=0
    return a,leak,target
def offset():
    a=np.zeros(m); k=rng.integers(1,4); ch=rng.choice(np.where(attackable)[0],k,replace=False)
    a[ch]=rng.choice([-1,1],k)*rng.uniform(10,20,k)*sig[ch]; return a
ptype={'none':0,'drift':1,'loadstep':2,'dispatch':3,'n1':4}; fam_id={'clean':0,'C1_offset':1,'C2_xhat_full':2,'C2_xhat_Vtrusted':3,'C2o_xstar_full':4}
X=[]; T0=time.time(); fails=0; leaks=[]
for r in rows:
    A=r['A']; z0=meas(A); s0=wls(z0,A['u'],w)
    if s0 is None: fails+=1; continue
    for typ,B in r['nbrs']:
        zc=meas(B); sc=wls(zc,B['u'],w)
        if sc is None: fails+=1; continue
        for fam in fam_id:
            if fam=='clean': a=np.zeros(m)
            elif fam=='C1_offset': a=offset()
            elif fam=='C2_xhat_full': a,lk,_=stealthy(sc[0],B['u'],False); leaks.append(lk)
            elif fam=='C2_xhat_Vtrusted': a,lk,_=stealthy(sc[0],B['u'],True); leaks.append(lk)
            else: a,lk,_=stealthy(xs_of(B),B['u'],False); leaks.append(lk)
            z=zc+a; s=sc if fam=='clean' else wls(z,B['u'],w)
            if s is None: fails+=1; continue
            X.append(dict(aid=r['aid'],ptype=ptype[typ],fam=fam_id[fam],y=int(fam!='clean'),
                z=z,z0=z0,u=B['u'],u0=A['u'],rn=s[3],J=s[2],xh=s[0],xh0=s0[0],anorm=np.linalg.norm(a/sig)))
print("records",len(X),"SSE fails",fails,"time s",round(time.time()-T0,1),"max zero-inj leak (sigma units)",round(max(leaks),3))
np.save('records.npy',np.array(X,dtype=object),allow_pickle=True)
