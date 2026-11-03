"""B-A3: ANDES ieee39 varyantı ile MATPOWER case39 karşılaştırması (yalnız kayıt; TDS yok)."""
import sys, re, json, os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
mfile, gen_dir, out = sys.argv[1], sys.argv[2], sys.argv[3]
txt = open(mfile, encoding='utf-8').read()
def block(name):
    m = re.search(r'mpc\.' + name + r'\s*=\s*\[(.*?)\];', txt, re.S)
    rows = []
    for line in m.group(1).splitlines():
        line = line.split('%')[0].strip().rstrip(';')
        if line: rows.append([float(x) for x in line.split()])
    return rows
bus, gen = block('bus'), block('gen')
mp_load = {int(r[0]): (r[2] / 100, r[3] / 100) for r in bus if r[2] or r[3]}
mp_gen = {int(r[0]): dict(qmax=r[3] / 100, qmin=r[4] / 100, pmax=r[8] / 100, pg=r[1] / 100) for r in gen}
sys.path.insert(0, gen_dir)
import gen_core39 as g
n = g._net
an_load = {}
for b, p, q in zip(n.PQ.bus.v, n.PQ.p0.v, n.PQ.q0.v):
    pp, qq = an_load.get(int(b), (0.0, 0.0)); an_load[int(b)] = (pp + p, qq + q)
an_gen = {int(n.Slack.bus.v[0]): dict(qmax=n.Slack.qmax.v[0], qmin=n.Slack.qmin.v[0], pmax=n.Slack.pmax.v[0])}
for b, qa, qb, pm in zip(n.PV.bus.v, n.PV.qmin.v, n.PV.qmax.v, n.PV.pmax.v): an_gen[int(b)] = dict(qmax=qb, qmin=qa, pmax=pm)
rows = []
for b in sorted(set(mp_load) | set(an_load)):
    a, m = an_load.get(b, (0, 0)), mp_load.get(b, (0, 0))
    rows.append(dict(bus=b, P_andes=round(a[0], 5), P_mp=round(m[0], 5), Q_andes=round(a[1], 5), Q_mp=round(m[1], 5)))
grows = []
for b in sorted(set(mp_gen) | set(an_gen)):
    a, m = an_gen.get(b, {}), mp_gen.get(b, {})
    grows.append(dict(bus=b, **{f'{k}_andes': round(a.get(k, float('nan')), 5) for k in ('pmax', 'qmin', 'qmax')}, **{f'{k}_mp': round(m.get(k, float('nan')), 5) for k in ('pmax', 'qmin', 'qmax')}))
tot = dict(P_andes=sum(v[0] for v in an_load.values()), P_mp=sum(v[0] for v in mp_load.values()), Q_andes=sum(v[1] for v in an_load.values()), Q_mp=sum(v[1] for v in mp_load.values()))
ld = [r for r in rows if abs(r['P_andes'] - r['P_mp']) > 1e-4 or abs(r['Q_andes'] - r['Q_mp']) > 1e-4]
gd = [r for r in grows if any(abs(r[f'{k}_andes'] - r[f'{k}_mp']) > 1e-4 for k in ('pmax', 'qmin', 'qmax'))]
res = dict(source=dict(file=mfile, note='MATPOWER case39.m, raw.githubusercontent.com/MATPOWER/matpower/master/data/case39.m, 3 Kasım 2026'),
           totals_pu={k: round(v, 5) for k, v in tot.items()}, n_load_buses_andes=len(an_load), n_load_buses_mp=len(mp_load),
           load_diffs=ld, gen_diffs=gd, loads=rows, gens=grows)
json.dump(res, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(json.dumps(dict(totals=res['totals_pu'], n_load=(len(an_load), len(mp_load)), n_load_diff=len(ld), n_gen_diff=len(gd)), ensure_ascii=False))
for r in ld[:8]: print('load', r)
for r in gd[:12]: print('gen', r)
