# CCT of the 5 proposed κ at 5 operating points (base point known from pre-scan). Same criterion as cct_scan.py; xf=0.01, range 20-1000 ms.
import andes, numpy as np, json, sys, time
from multiprocessing import Pool
andes.config_logger(stream_level=50)
CASE=andes.get_case('ieee14/ieee14_full.xlsx'); TF=1.0; TPOST=5.0; LO,HI,TOL=0.02,0.65,0.005; H=1/float(sys.argv[2]) if len(sys.argv)>2 else 1/120; LIM=180.0; XF=0.01
QMIN=np.array([-0.40,0.0,-0.06,-0.06]); QMAX=np.array([0.50,0.40,0.24,0.24])
KAPPA=[('Line_1',1),('Line_1',2),('Line_4',2),('Line_7',5),('Line_17',4)]
OPS={'base a1.0':(1.0,[0.40,0.40,0.30,0.35]),'light a0.9':(0.9,[0.40,0.40,0.30,0.35]),'heavy a1.1':(1.1,[0.40,0.40,0.30,0.35]),'stress a1.2':(1.2,[0.40,0.40,0.30,0.35]),
     'west-high a1.1':(1.1,[0.50,0.10,0.10,0.10]),'west-low a1.0':(1.0,[0.10,0.50,0.50,0.50])}
def build(op,line=None,fbus=None,tcl=None):
    a,pv=OPS[op]; ss=andes.load(CASE,no_output=True,default_config=True,setup=False)
    if line:
        ss.add('Fault',dict(idx='F1',bus=fbus,tf=TF,tc=TF+tcl,xf=XF,rf=0.0)); ss.add('Toggle',dict(idx='T1',model='Line',dev=line,t=TF+tcl))
    ss.setup()
    for ix,p,q in zip(ss.PQ.idx.v,ss.PQ.p0.v.copy(),ss.PQ.q0.v.copy()): ss.PQ.set('p0',ix,a*p,attr='v'); ss.PQ.set('q0',ix,a*q,attr='v')
    for ix,p in zip(ss.PV.idx.v,pv): ss.PV.set('p0',ix,p,attr='v')
    ss.PFlow.run(); return ss
def opinfo(op):
    ss=build(op); qg=np.array(ss.PV.get('q',ss.PV.idx.v)); v=np.array(ss.Bus.v.v)
    return dict(op=op,pf=bool(ss.PFlow.converged),slack_p=float(ss.Slack.get('p',ss.Slack.idx.v)[0]),q_viol=bool(np.any(qg<QMIN-1e-6)|np.any(qg>QMAX+1e-6)),
                qg=np.round(qg,3).tolist(),vmin=float(v.min()),vmax=float(v.max()))
def run(op,line,fbus,tcl):
    ss=build(op,line,fbus,tcl)
    if not ss.PFlow.converged: return 'fail_pf',np.nan
    c=ss.TDS.config; c.tf=TF+tcl+TPOST; c.tstep=H; c.criteria=0; c.no_tqdm=1; ss.TDS.run()
    t=np.array(ss.dae.ts.t); x=np.array(ss.dae.ts.x); d=x[:,ss.GENROU.delta.a]; M=np.array(ss.GENROU.M.v); coi=(d@M)/M.sum()
    dev=np.degrees(np.max(np.abs(d-coi[:,None]))); fin=ss.exit_code==0 and t[-1]>=c.tf-1e-6 and np.isfinite(x).all()
    if dev>LIM: return 'unstable',dev
    return ('stable' if fin else f'fail_exit{ss.exit_code}'),dev
def cct(args):
    op,line,fbus=args; log=[]
    def ev(tc): s,dv=run(op,line,fbus,tc); log.append((round(tc,4),s,round(float(dv),1))); return s
    s=ev(LO)
    if s!='stable': return dict(op=op,line=line,fbus=fbus,status='below_range' if s=='unstable' else s,log=log)
    s=ev(HI)
    if s!='unstable': return dict(op=op,line=line,fbus=fbus,status='above_range' if s=='stable' else s,log=log)
    lo,hi=LO,HI
    while hi-lo>TOL:
        mid=(lo+hi)/2; s=ev(mid)
        if s=='stable': lo=mid
        elif s=='unstable': hi=mid
        else: return dict(op=op,line=line,fbus=fbus,status=s,lo=lo,hi=hi,log=log)
    return dict(op=op,line=line,fbus=fbus,status='ok',lo=lo,hi=hi,log=log)
if __name__=='__main__':
    info=[opinfo(op) for op in OPS]
    for i in info: print(i,flush=True)
    if sys.argv[1]=='full':
        jobs=[(op,l,b) for op in ('base a1.0','heavy a1.1') for l,b in KAPPA]
        with Pool(6) as p: R=p.map(cct,jobs)
        json.dump(dict(info=info,res=R),open(f'cct_step_{sys.argv[2]}.json','w'),indent=1); print('runs',sum(len(r['log']) for r in R))
