import andes, numpy as np
andes.config_logger(stream_level=50)
case=andes.get_case('ieee14/ieee14_full.xlsx')
ss=andes.load(case,setup=True,no_output=True,default_config=True)
print('load P sum',ss.PQ.p0.v.sum())
print('Slack p0',ss.Slack.p0.v,'pmax',ss.Slack.pmax.v,'bus',ss.Slack.bus.v)
print('PV bus',ss.PV.bus.v,'p0',ss.PV.p0.v,'pmax',ss.PV.pmax.v,'pmin',ss.PV.pmin.v)
print('TGOV1 syn',ss.TGOV1.syn.v,'VMAX',ss.TGOV1.VMAX.v,'VMIN',ss.TGOV1.VMIN.v,'R',ss.TGOV1.R.v)
print('GENROU Sn',ss.GENROU.Sn.v,'gen',ss.GENROU.gen.v)
for a in [0.9,1.0,1.1,1.2]:
  for pv in [0.5,0.6,0.8]:
    s=andes.load(case,setup=False,no_output=True,default_config=True)
    s.setup()
    s.PQ.p0.v[:]=ss.PQ.p0.v*a; s.PQ.q0.v[:]=ss.PQ.q0.v*a
    s.PV.p0.v[:]=pv
    s.PFlow.run()
    print(f'alpha {a} pv {pv}: conv {s.PFlow.converged} slackP {s.Slack.p.v[0]:.3f} Vmin {s.Bus.v.v.min():.3f}')
