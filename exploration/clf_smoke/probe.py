import andes, numpy as np, time, hashlib
andes.config_logger(stream_level=40)
case=andes.get_case('ieee14/ieee14_full.xlsx'); print("sha",hashlib.sha256(open(case,'rb').read()).hexdigest()[:12])
t=time.time(); ss=andes.load(case,no_output=True,default_config=True,setup=True); print("load s",round(time.time()-t,2))
print("models with devices:",[k for k,m in ss.models.items() if m.n>0])
L=ss.Line
for f in ['idx','bus1','bus2','r','x','b','g','b1','g1','b2','g2','tap','phi','u','trans']:
    print(f, getattr(L,f).v if hasattr(L,f) else None)
for f in ['idx','bus','p0','q0','pmin','pmax','qmin','qmax','v0']: print('PV',f,ss.PV.get(f,ss.PV.idx.v) if hasattr(ss.PV,f) else None)
for f in ['idx','bus','p0','pmin','pmax','qmin','qmax']: print('Slack',f,getattr(ss.Slack,f).v)
print('PQ bus',ss.PQ.bus.v,'p0',np.round(ss.PQ.p0.v,3),'q0',np.round(ss.PQ.q0.v,3))
print('Shunt', ss.Shunt.bus.v if ss.Shunt.n else None, ss.Shunt.b.v if ss.Shunt.n else None, ss.Shunt.g.v if ss.Shunt.n else None)
t=time.time(); ss.PFlow.run(); print("pf conv",ss.PFlow.converged,round(time.time()-t,3))
t=time.time()
for k in range(10):
    ss.PQ.set('p0',ss.PQ.idx.v[0],'v',ss.PQ.p0.v[0]*1.001); ss.PFlow.run()
print("10 reruns s",round(time.time()-t,3), ss.PFlow.converged)
print("PV q",np.round(ss.PV.get('q',ss.PV.idx.v),3),"slack p,q",np.round(ss.Slack.get('p',ss.Slack.idx.v),3),np.round(ss.Slack.get('q',ss.Slack.idx.v),3))
ss.Line.set('u',ss.Line.idx.v[3],'v',0); ss.PFlow.run(); print("N-1 line",ss.Line.idx.v[3],"conv",ss.PFlow.converged)
