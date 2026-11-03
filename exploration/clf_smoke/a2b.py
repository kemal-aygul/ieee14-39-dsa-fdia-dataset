import sys; sys.argv=['x','info']
exec(open('mini_scan.py').read().split("if __name__=='__main__':")[0])
def run2(op,line,fbus,tcl,dtrip):
    a,pv=OPS[op]; ss=andes.load(CASE,no_output=True,default_config=True,setup=False)
    ss.add('Fault',dict(idx='F1',bus=fbus,tf=TF,tc=TF+tcl,xf=XF,rf=0.0)); ss.add('Toggle',dict(idx='T1',model='Line',dev=line,t=TF+tcl+dtrip))
    ss.setup()
    for ix,p,q in zip(ss.PQ.idx.v,ss.PQ.p0.v.copy(),ss.PQ.q0.v.copy()): ss.PQ.set('p0',ix,a*p,attr='v'); ss.PQ.set('q0',ix,a*q,attr='v')
    for ix,p in zip(ss.PV.idx.v,pv): ss.PV.set('p0',ix,p,attr='v')
    ss.PFlow.run(); c=ss.TDS.config; c.tf=TF+tcl+TPOST; c.tstep=1/120; c.criteria=0; c.no_tqdm=1; ss.TDS.run()
    t=np.array(ss.dae.ts.t); x=np.array(ss.dae.ts.x); d=x[:,ss.GENROU.delta.a]; M=np.array(ss.GENROU.M.v); coi=(d@M)/M.sum()
    dev=np.degrees(np.abs(d-coi[:,None])).max(1)
    print(f"{op} {line}@{fbus} tcl={tcl} trip offset {dtrip*1000:+.0f} ms: exit {ss.exit_code} t_end {t[-1]:.3f} maxdev {dev.max():.1f}",flush=True)
if __name__=='__main__':
    for args in [('light a0.9','Line_1',1,0.51),('west-low a1.0','Line_17',4,0.755)]:
        for dt in (0.001,-0.001): run2(*args,dt)
