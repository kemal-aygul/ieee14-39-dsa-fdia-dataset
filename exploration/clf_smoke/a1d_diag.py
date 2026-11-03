import andes, numpy as np
from a1_qpolicy import QMIN,QMAX,CASE
if __name__=='__main__':
    andes.config_logger(stream_level=30)
    a=0.91; pv=[0.35,0.31,0.26,0.42]
    import numpy as np
    rng=np.random.default_rng(7)
    J=[(k,rng.uniform(0.9,1.2),rng.uniform(0.95,1.05,11),rng.uniform(0.1,0.5,4)) for k in range(60)]
    k,a,lj,pv=[j for j in J if np.allclose(np.round(j[3],2),[0.35,0.31,0.26,0.42])][0]; print('k',k,'alpha',round(a,3))
    ss=andes.load(CASE,no_output=True,default_config=True,config_option=["PV.pv2pq=1"])
    for i,ix in enumerate(ss.PV.idx.v):
        ss.PV.set('qmax',ix,QMAX[i],attr='v'); ss.PV.set('qmin',ix,QMIN[i],attr='v'); ss.PV.set('p0',ix,pv[i],attr='v')
    for i,(ix,p,q) in enumerate(zip(ss.PQ.idx.v,ss.PQ.p0.v.copy(),ss.PQ.q0.v.copy())):
        ss.PQ.set('p0',ix,a*lj[i]*p,attr='v'); ss.PQ.set('q0',ix,a*lj[i]*q,attr='v')
    ss.PFlow.run(); print('PV p after PF',np.round(ss.PV.get('p',ss.PV.idx.v),3),'set',np.round(pv,3))
    c=ss.TDS.config; c.tf=10; c.tstep=1/120; c.criteria=0; c.no_tqdm=1; ss.TDS.run()
    t=np.array(ss.dae.ts.t); x=np.array(ss.dae.ts.x); d=x[:,ss.GENROU.delta.a]
    print('gen bus',ss.GENROU.bus.v); print('delta drift at t=0.1,0.5,1,3 (deg):'); 
    for tt in (1,3,4,5,6,8,10): i=np.argmin(abs(t-tt)); print(tt,np.round(np.degrees(d[i]-d[0]),2))
    tg=ss.TGOV1; print('TGOV1 pref0?',[n for n in tg.__dict__ if 'pref' in n.lower()][:5])
    print('TGOV1 VMAX',tg.VMAX.v,'VMIN',tg.VMIN.v,'R',tg.R.v,'Sn',ss.GENROU.Sn.v)
    print('gen Pm init',np.round(ss.GENROU.tm.v,3) if hasattr(ss.GENROU,'tm') else None)
    ss.EIG.run(); ev=np.array(ss.EIG.mu); print('max real eig',np.round(np.sort(ev.real)[-6:],4))
