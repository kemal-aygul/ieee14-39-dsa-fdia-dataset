# κ pre-scan: CCT at the base operating point for 3-phase faults at either end of each non-islanding branch,
# cleared by removing the fault and tripping the branch. Stability: COI-referenced rotor angle |δ_i-δ_COI| > 180°
# within TPOST s after clearing; ANDES criteria off; solver failure kept separate (never "unstable").
import andes, numpy as np, hashlib, json, sys, time
from multiprocessing import Pool
andes.config_logger(stream_level=50)
CASE=andes.get_case('ieee14/ieee14_full.xlsx'); TF=1.0; TPOST=5.0; LO,HI,TOL=0.02,0.60,0.005; LIM=180.0; XF=float(sys.argv[2]) if len(sys.argv)>2 else 1e-4
def run(line,fbus,tcl,tstep=1/120,events=True):
    ss=andes.load(CASE,no_output=True,default_config=True,setup=False)
    if events:
        ss.add('Fault',dict(idx='F1',name='F1',bus=fbus,tf=TF,tc=TF+tcl,xf=XF,rf=0.0))
        ss.add('Toggle',dict(idx='T1',name='T1',model='Line',dev=line,t=TF+tcl))
    ss.setup(); ss.PFlow.run()
    if not ss.PFlow.converged: return 'fail_pf',np.nan
    c=ss.TDS.config; c.tf=TF+tcl+TPOST; c.tstep=tstep; c.criteria=0; c.no_tqdm=1
    ss.TDS.run()
    t=np.array(ss.dae.ts.t); x=np.array(ss.dae.ts.x)
    d=x[:,ss.GENROU.delta.a]; M=np.array(ss.GENROU.M.v); coi=(d@M)/M.sum()
    dev=np.degrees(np.max(np.abs(d-coi[:,None]))) if len(t) else np.nan
    finished=ss.exit_code==0 and t[-1]>=c.tf-1e-6 and np.isfinite(x).all()
    if dev>LIM: return 'unstable',dev
    return ('stable' if finished else f'fail_exit{ss.exit_code}'),dev
def cct(args):
    line,fbus,tstep=args; T0=time.time(); log=[]
    def ev(tc):
        s,dv=run(line,fbus,tc,tstep); log.append((round(tc,4),s,round(float(dv),1))); return s
    s=ev(LO)
    if s!='stable': return dict(line=line,fbus=fbus,status='below_range' if s=='unstable' else s,lo=None,hi=LO,log=log,wall=time.time()-T0)
    s=ev(HI)
    if s!='unstable': return dict(line=line,fbus=fbus,status='above_range' if s=='stable' else s,lo=HI,hi=None,log=log,wall=time.time()-T0)
    lo,hi=LO,HI
    while hi-lo>TOL:
        mid=(lo+hi)/2; s=ev(mid)
        if s=='stable': lo=mid
        elif s=='unstable': hi=mid
        else: return dict(line=line,fbus=fbus,status=s,lo=lo,hi=hi,log=log,wall=time.time()-T0)
    return dict(line=line,fbus=fbus,status='ok',lo=lo,hi=hi,log=log,wall=time.time()-T0)
def candidates():
    ss=andes.load(CASE,no_output=True,default_config=True)
    L=ss.Line; out=[]
    for i,(ix,b1,b2) in enumerate(zip(L.idx.v,L.bus1.v,L.bus2.v)):
        if {b1,b2}=={7,8}: continue   # radial: tripping islands bus 8
        out+= [(ix,b1),(ix,b2)]
    return out
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='check':
        s,dv=run(None,None,0,events=False); print('no-fault flat run:',s,'max COI dev deg',round(dv,3))
        r=cct(('Line_1',1,1/120)); print(json.dumps(r,indent=0))
    else:
        C=[(l,b,1/120) for l,b in candidates()]
        print('candidates',len(C),'case sha',hashlib.sha256(open(CASE,'rb').read()).hexdigest()[:12],flush=True)
        with Pool(6) as p: R=p.map(cct,C)
        json.dump(R,open(f'cct_prescan_xf{XF:g}.json','w'),indent=1)
        print('runs',sum(len(r['log']) for r in R))
