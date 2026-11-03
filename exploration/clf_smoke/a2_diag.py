import sys; sys.argv=['x','info']
exec(open('mini_scan.py').read().split("if __name__=='__main__':")[0])
def diag(op,line,fbus,tcl,h):
    ss=build(op,line,fbus,tcl); c=ss.TDS.config; c.tf=TF+tcl+TPOST; c.tstep=h; c.criteria=0; c.no_tqdm=1; ss.TDS.run()
    t=np.array(ss.dae.ts.t); x=np.array(ss.dae.ts.x); y=np.array(ss.dae.ts.y)
    d=x[:,ss.GENROU.delta.a]; M=np.array(ss.GENROU.M.v); coi=(d@M)/M.sum(); dev=np.degrees(np.abs(d-coi[:,None])).max(1)
    v=y[:,ss.Bus.v.a]; vf=v[:,ss.Bus.idx.v.index(fbus)]
    print(f"{op} {line}@{fbus} tcl={tcl} h=1/{round(1/h)}: exit {ss.exit_code} t_end {t[-1]:.4f} (clear at {TF+tcl:.4f}) maxdev {dev.max():.1f} dev@end {dev[-1]:.1f} minV {v.min():.3f} Vfault@end {vf[-1]:.3f}",flush=True)
if __name__=='__main__':
    for args in [('light a0.9','Line_1',1,0.51),('west-low a1.0','Line_17',4,0.755)]:
        for h in (1/120,1/480): diag(*args,h)
