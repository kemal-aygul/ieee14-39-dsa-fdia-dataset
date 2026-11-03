# A1: PV->PQ conversion at standard IEEE14 Q limits (ANDES PV.pv2pq=1) vs old reject-on-Q policy; flat-run check on converted points.
import andes, numpy as np, sys, json
andes.config_logger(stream_level=50)
CASE=andes.get_case('ieee14/ieee14_full.xlsx')
QMIN=np.array([-0.40,0.0,-0.06,-0.06]); QMAX=np.array([0.50,0.40,0.24,0.24]); VLO,VHI=0.94,1.06
def point(alpha,lj,pv,pv2pq=1,tds=False):
    ss=andes.load(CASE,no_output=True,default_config=True,config_option=[f"PV.pv2pq={pv2pq}"])
    for i,ix in enumerate(ss.PV.idx.v):
        ss.PV.set('qmax',ix,QMAX[i],attr='v'); ss.PV.set('qmin',ix,QMIN[i],attr='v'); ss.PV.set('p0',ix,pv[i],attr='v')
    for i,(ix,p,q) in enumerate(zip(ss.PQ.idx.v,ss.PQ.p0.v.copy(),ss.PQ.q0.v.copy())):
        ss.PQ.set('p0',ix,alpha*lj[i]*p,attr='v'); ss.PQ.set('q0',ix,alpha*lj[i]*q,attr='v')
    ss.PFlow.run()
    out=dict(conv=bool(ss.PFlow.converged))
    if not out['conv']: return out
    V=np.array(ss.Bus.v.v); qg=np.array(ss.PV.get('q',ss.PV.idx.v)); vb=np.array([V[ss.Bus.idx.v.index(b)] for b in ss.PV.bus.v])
    ps=float(ss.Slack.get('p',ss.Slack.idx.v)[0]); qs=float(ss.Slack.get('q',ss.Slack.idx.v)[0])
    out.update(qg=qg.round(4).tolist(),qviol=bool(np.any(qg>QMAX+1e-4)|np.any(qg<QMIN-1e-4)),
               converted=int(np.sum(np.abs(vb-np.array(ss.PV.v0.v))>1e-4)),vmin=float(V.min()),vmax=float(V.max()),slack_p=ps,slack_q=qs,
               ok=bool(VLO<=V.min() and V.max()<=VHI and 0.5<=ps<=2.0))
    if tds:
        c=ss.TDS.config; c.tf=5; c.tstep=1/120; c.criteria=0; c.no_tqdm=1; ss.TDS.run()
        x=np.array(ss.dae.ts.x); d=x[:,ss.GENROU.delta.a]; w=x[:,ss.GENROU.omega.a]
        out.update(tds_exit=int(ss.exit_code),flat_ddeg=float(np.degrees(np.abs(d-d[0]).max())),flat_dw=float(np.abs(w-1).max()))
    return out
if __name__=='__main__':
    base_pv=np.array([0.40,0.40,0.30,0.35]); one=np.ones(11)
    print("== fixed points (base dispatch), pv2pq=1, with flat run")
    for a in (1.0,1.1,1.2,1.25,1.3): print(a,point(a,one,base_pv,tds=True))
    print("== same with pv2pq=0 (old: reject if Q outside limits)")
    for a in (1.1,1.2): print(a,point(a,one,base_pv,pv2pq=0))
    rng=np.random.default_rng(3); N=int(sys.argv[1]); S=[]
    for k in range(N):
        a=rng.uniform(0.9,1.2); lj=rng.uniform(0.95,1.05,11); pv=rng.uniform(0.1,0.5,4)
        r=point(a,lj,pv); r['alpha']=a; S.append(r)
    conv=[s for s in S if s['conv']]
    print(f"== random anchors N={N}: converged {len(conv)}; old policy accept (no Q viol & V/slack ok) {np.mean([(not s['qviol']) and s['ok'] for s in conv]):.2f}")
    print(f"   new policy accept (V/slack ok) {np.mean([s['ok'] for s in conv]):.2f}; any PV converted {np.mean([s['converted']>0 for s in conv]):.2f}; Q still outside after pv2pq {np.mean([s['qviol'] for s in conv]):.2f}")
    for lo,hi in ((0.9,1.0),(1.0,1.1),(1.1,1.2)):
        b=[s for s in conv if lo<=s['alpha']<hi]
        print(f"   alpha[{lo},{hi}) n={len(b)} old-accept {np.mean([(not s['qviol']) and s['ok'] for s in b]):.2f} new-accept {np.mean([s['ok'] for s in b]):.2f} converted {np.mean([s['converted']>0 for s in b]):.2f} vmin-min {min(s['vmin'] for s in b):.3f}")
    rej=[s for s in conv if not s['ok']]; print("   new-policy rejections:",len(rej),"slack out",sum(not(0.5<=s['slack_p']<=2) for s in rej),"V out",sum(not(0.94<=s['vmin'] and s['vmax']<=1.06) for s in rej))
    # flat run on a few converted random points
    cv=[(k,s) for k,s in enumerate(S) if s.get('converted',0)>0 and s['ok']][:4]
    rng=np.random.default_rng(3); P=[(rng.uniform(0.9,1.2),rng.uniform(0.95,1.05,11),rng.uniform(0.1,0.5,4)) for _ in range(N)]
    for k,s in cv: a,lj,pv=P[k]; r=point(a,lj,pv,tds=True); print("   flat run converted point",k,{x:r[x] for x in ('converted','tds_exit','flat_ddeg','flat_dw')})
