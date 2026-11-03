# Do TGOV1 valve limits (VMIN/VMAX, system base) explain the flat-run failures?
import andes, numpy as np, re
from a1_qpolicy import QMIN,QMAX,CASE
if __name__=='__main__':
    andes.config_logger(stream_level=50)
    rng=np.random.default_rng(7); J=[(k,rng.uniform(0.9,1.2),rng.uniform(0.95,1.05,11),rng.uniform(0.1,0.5,4)) for k in range(60)]
    fails=[]
    for l in open('a1c_flat.log'):
        m=re.match(r'\s+fail ([\d.]+) \[([^\]]+)\]',l)
        if m: fails.append((float(m.group(1)),np.array([float(v) for v in m.group(2).split()])))
    ss0=andes.load(CASE,no_output=True,default_config=True)
    gb=ss0.TGOV1.syn.v; print('TGOV1 syn',gb,'VMIN',ss0.TGOV1.VMIN.v,'VMAX',ss0.TGOV1.VMAX.v)
    tab=[]
    for k,a,lj,pv in J:
        ss=andes.load(CASE,no_output=True,default_config=True,config_option=["PV.pv2pq=1"])
        for i,ix in enumerate(ss.PV.idx.v):
            ss.PV.set('qmax',ix,QMAX[i],attr='v'); ss.PV.set('qmin',ix,QMIN[i],attr='v'); ss.PV.set('p0',ix,pv[i],attr='v')
        for i,(ix,p,q) in enumerate(zip(ss.PQ.idx.v,ss.PQ.p0.v.copy(),ss.PQ.q0.v.copy())):
            ss.PQ.set('p0',ix,a*lj[i]*p,attr='v'); ss.PQ.set('q0',ix,a*lj[i]*q,attr='v')
        ss.PFlow.run()
        pg=np.r_[ss.Slack.get('p',ss.Slack.idx.v),ss.PV.get('p',ss.PV.idx.v)]   # buses 1,2,3,6,8 = GENROU order
        vlo=bool(np.any(pg<np.array(ss0.TGOV1.VMIN.v)-1e-6)); vhi=bool(np.any(pg>np.array(ss0.TGOV1.VMAX.v)+1e-6)); viol=vlo or vhi
        failed=any(abs(a-fa)<6e-4 and np.allclose(np.round(pv,2),fp) for fa,fp in fails)
        tab.append((viol,failed,vlo,vhi))
    t=np.array(tab); print('n',len(t),'| gov-limit violated & flat fail',int(np.sum(t[:,0]&t[:,1])),'| violated & pass',int(np.sum(t[:,0]&~t[:,1])),'| ok & fail',int(np.sum(~t[:,0]&t[:,1])),'| ok & pass',int(np.sum(~t[:,0]&~t[:,1])))
    for name,sel in (('VMIN only',lambda r:r[2] and not r[3]),('VMAX only',lambda r:r[3] and not r[2]),('both',lambda r:r[2] and r[3])):
        b=[r for r in tab if sel(r)]; print(name,'n',len(b),'flat fail',sum(r[1] for r in b))
