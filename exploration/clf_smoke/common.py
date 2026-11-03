# Classifier smoke test data: static operating points (ANDES PF) -> measurements -> flat-start WLS SSE -> cyber overlays.
# Exploratory feasibility only (not a registered experiment).
import andes, numpy as np, hashlib, time, sys
andes.config_logger(stream_level=40)
rng=np.random.default_rng(20261030)
case=andes.get_case('ieee14/ieee14_full.xlsx'); SHA=hashlib.sha256(open(case,'rb').read()).hexdigest()
ss=andes.load(case,no_output=True,default_config=True,setup=True)
L=ss.Line; nb=ss.Bus.n; bidx={b:i for i,b in enumerate(ss.Bus.idx.v)}
f=np.array([bidx[b] for b in L.bus1.v]); t=np.array([bidx[b] for b in L.bus2.v]); nl=L.n
r,x,bc,tap,phi=[np.array(getattr(L,k).v,float) for k in ('r','x','b','tap','phi')]
yhk=1/((r+1e-8)+1j*(x+1e-8)); ghk,bhk=yhk.real,yhk.imag; bh=0.5*bc
sh_bus=np.array([bidx[b] for b in ss.Shunt.bus.v]); sh_g=np.array(ss.Shunt.g.v); sh_b=np.array(ss.Shunt.b.v)
REF=bidx[ss.Slack.bus.v[0]]
PQb=np.array([bidx[b] for b in ss.PQ.bus.v]); P0=np.array(ss.PQ.p0.v); Q0=np.array(ss.PQ.q0.v)
PVb=np.array([bidx[b] for b in ss.PV.bus.v]); PVp0=np.array(ss.PV.p0.v)
QMIN=np.array([-0.40,0.0,-0.06,-0.06]); QMAX=np.array([0.50,0.40,0.24,0.24])  # standard IEEE14 gen limits (B3, to be source-checked)
def h(th,V,u):
    """[V(14), Pinj(14), Qinj(14), Pf(20), Qf(20)] with ANDES Line conventions; u = line status."""
    d=th[f]-th[t]-phi; it=1/tap
    Pf=u*(V[f]**2*ghk*it**2 - V[f]*V[t]*(ghk*np.cos(d)+bhk*np.sin(d))*it)
    Qf=u*(-V[f]**2*(bh+bhk)*it**2 - V[f]*V[t]*(ghk*np.sin(d)-bhk*np.cos(d))*it)
    Pt=u*(V[t]**2*ghk - V[f]*V[t]*(ghk*np.cos(d)-bhk*np.sin(d))*it)
    Qt=u*(-V[t]**2*(bh+bhk) + V[f]*V[t]*(ghk*np.sin(d)+bhk*np.cos(d))*it)
    P=np.zeros(nb); Q=np.zeros(nb)
    np.add.at(P,f,Pf); np.add.at(P,t,Pt); np.add.at(Q,f,Qf); np.add.at(Q,t,Qt)
    np.add.at(P,sh_bus,V[sh_bus]**2*sh_g); np.add.at(Q,sh_bus,-V[sh_bus]**2*sh_b)
    return np.r_[V,P,Q,Pf,Qf]
m=3*nb+2*nl; kind=np.array(['V']*nb+['P']*nb+['Q']*nb+['Pf']*nl+['Qf']*nl)
rtu=np.r_[np.arange(nb),np.arange(nb),np.arange(nb),f,f]
SIG={'V':0.01,'P':0.02,'Q':0.03,'Pf':0.02,'Qf':0.03}  # provisional (B7)
sig=np.array([SIG[k] for k in kind]); B7=bidx[7]
zi=np.where(((kind=='P')|(kind=='Q'))&(rtu==B7))[0]; sig[zi]=1e-4   # zero-injection virtual meas (B11)
attackable=np.ones(m,bool); attackable[zi]=False
def unpack(xs): th=np.insert(xs[:nb-1],REF,0.0); return th,xs[nb-1:]
def hx(xs,u): th,V=unpack(xs); return h(th,V,u)
def jac(xs,u,eps=1e-6):
    n=len(xs); J=np.empty((m,n))
    for k in range(n):
        e=np.zeros(n); e[k]=eps; J[:,k]=(hx(xs+e,u)-hx(xs-e,u))/(2*eps)
    return J
def wls(z,u,w,maxit=20,tol=1e-6):
    xs=np.r_[np.zeros(nb-1),np.ones(nb)]   # flat start
    for it in range(maxit):
        Hm=jac(xs,u); rr=z-hx(xs,u); G=Hm.T@(w[:,None]*Hm)
        dx=np.linalg.solve(G,Hm.T@(w*rr)); xs=xs+dx
        if np.max(np.abs(dx))<tol: break
    else: return None
    Hm=jac(xs,u); rr=z-hx(xs,u); G=Hm.T@(w[:,None]*Hm)
    Om=np.diag(1/w)-Hm@np.linalg.solve(G,Hm.T); dO=np.clip(np.diag(Om),1e-12,None)
    rn=np.where(dO>1e-10,rr/np.sqrt(dO),0.0)
    return xs,rr,float(np.sum(w*rr**2)),rn,it+1
# ---------- operating points ----------
def set_point(alpha,lj,pv,lstep=None,uline=None):
    p=P0*alpha*lj; q=Q0*alpha*lj
    if lstep is not None: k,dp=lstep; q[k]+=dp*Q0[k]/P0[k]; p[k]+=dp
    for i,ix in enumerate(ss.PQ.idx.v): ss.PQ.set('p0',ix,p[i],attr='v'); ss.PQ.set('q0',ix,q[i],attr='v')
    for i,ix in enumerate(ss.PV.idx.v): ss.PV.set('p0',ix,pv[i],attr='v')
    for i,ix in enumerate(L.idx.v): L.set('u',ix,1.0 if uline is None or i!=uline else 0.0,attr='v')
    ss.PFlow.run()
    if not ss.PFlow.converged: return None,'pf_nonconv'
    th=np.array(ss.Bus.a.v); V=np.array(ss.Bus.v.v); u=np.array(L.u.v,float)
    qg=np.array(ss.PV.get('q',ss.PV.idx.v)); ps=ss.Slack.get('p',ss.Slack.idx.v)[0]
    if np.any(qg<QMIN-1e-6) or np.any(qg>QMAX+1e-6): return None,'q_limit'
    if not (0.5<=ps<=2.0): return None,'slack_p'
    if np.any(V<0.94) or np.any(V>1.06): return None,'v_limit'
    # physics check: our h reproduces ANDES PF injections
    zz=h(th-th[REF],V,u); Pspec=np.zeros(nb); Qspec=np.zeros(nb)
    np.add.at(Pspec,PQb,-p); np.add.at(Qspec,PQb,-q); np.add.at(Pspec,PVb,pv); np.add.at(Qspec,PVb,qg)
    mis=np.delete(zz[nb:2*nb]-Pspec,REF); mis=np.r_[mis,np.delete(zz[2*nb:3*nb]-Qspec,np.r_[REF,PVb])]
    if np.max(np.abs(mis))>1e-5: return None,'h_mismatch'
    qs=ss.Slack.get('q',ss.Slack.idx.v)[0]
    return dict(th=th-th[REF],V=V,u=u,alpha=alpha,pg=np.r_[ps,pv],qg=np.r_[qs,qg]),'ok'  # gen outputs: slack, PV(2,3,6,8)
# lines whose outage keeps the network connected
def connected(skip):
    adj={i:set() for i in range(nb)}
    for k in range(nl):
        if k!=skip: adj[f[k]].add(t[k]); adj[t[k]].add(f[k])
    seen={0}; st=[0]
    while st:
        a=st.pop()
        for b in adj[a]-seen: seen.add(b); st.append(b)
    return len(seen)==nb
N1=[k for k in range(nl) if connected(k)]
