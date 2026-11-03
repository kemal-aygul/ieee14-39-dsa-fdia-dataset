# Flat-run rejection rate over random anchors (alpha 0.9-1.2, pv2pq=1, standard Q limits).
from a1_qpolicy import *
from multiprocessing import Pool
def job(args):
    k,a,lj,pv=args; r=point(a,lj,pv,pv2pq=1,tds=True); r.update(k=k,alpha=a,pv=list(pv)); return r
if __name__=='__main__':
    rng=np.random.default_rng(7); J=[(k,rng.uniform(0.9,1.2),rng.uniform(0.95,1.05,11),rng.uniform(0.1,0.5,4)) for k in range(60)]
    with Pool(6) as p: R=p.map(job,J)
    R=[r for r in R if r['conv'] and r['ok']]
    flat=lambda r: r['tds_exit']==0 and r['flat_ddeg']<0.1 and r['flat_dw']<1e-4
    print('PF-accepted',len(R),'flat pass',sum(flat(r) for r in R))
    for lo,hi in ((0.9,1.0),(1.0,1.1),(1.1,1.2)):
        b=[r for r in R if lo<=r['alpha']<hi]; print(f' alpha[{lo},{hi}) n={len(b)} pass {sum(flat(r) for r in b)}')
    for r in R:
        if not flat(r): print('  fail',round(r['alpha'],3),np.round(r['pv'],2),'slackP',round(r['slack_p'],2),'conv',r['converted'],'ddeg',round(r['flat_ddeg'],1))
    print('  pass slackP range',round(min(r['slack_p'] for r in R if flat(r)),2),round(max(r['slack_p'] for r in R if flat(r)),2))
