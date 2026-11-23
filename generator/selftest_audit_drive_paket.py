# -*- coding: utf-8 -*-
"""audit_drive_paket.py oz sinamasi (kart v0.3.1 par. 4, D7).

Sentetik mini depo + mini paket, gecici dizinde. Gercek veri, gercek test/kalibrasyon satirlari kullanilmaz.
Temiz durum PASS; D7'deki 15 bozulmanin her biri FAIL vermelidir (bazilari birden cok varyantla).
Bu dosya uretici kodunu (drive_paket.py) okumaz/ice aktarmaz; mini paketi KENDI kucuk yazicisiyla kurar
(karttaki kurallar: sinif/turev adlari/suzme/karartma). generator/ altindan yalniz audit_drive_paket.py ice aktarilir.

Kullanim:  selftest_audit_drive_paket.py [--workdir DIR] [--log runs/drive_paket_v1/selftest.log] [--keep]
Cikis kodu 0: butun beklentiler karsilandi.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import OrderedDict, Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_drive_paket as AU  # noqa: E402

PY_FLAGS = ['-B']
N = 12
SPLITS = {
    'ieee14': ['train', 'test', 'train', 'val', 'cal', 'train', 'train', 'val', 'test', 'train', 'cal', 'train'],
    'ieee39': ['test', 'train', 'train', 'cal', 'train', 'val', 'cal', 'train', 'train', 'val', 'train', 'test'],
}
RUNS = {
    'ieee14': [('runs/full_v1', 'runs/full_v1/split_assignment.json', range(0, 6)),
               ('runs/full_v1_ext_1342feda', 'on_kayit/split_assignment_ext.json', range(6, 12))],
    'ieee39': [('runs/ieee39_full_v1', 'on_kayit/split_assignment_ieee39.json', range(0, 6)),
               ('runs/ieee39_full_v1_ext_297bb456', 'on_kayit/split_assignment_ieee39_ext.json', range(6, 12))],
}
GPAT = {
    'ieee14': [('runs/static_a_0411896d', 'records', 'npz'), ('runs/static_b_0411896d', 'records', 'npz'),
               ('runs/static_b_0411896d', 'attack_log', 'jsonl'), ('runs/ieee14_graph_v1', 'graph_records_sa', 'npz'),
               ('runs/ieee14_graph_v1', 'graph_records_sb', 'npz'), ('runs/ieee14_localization_v1', 'labels_loc_sa', 'npz'),
               ('runs/ieee14_localization_v1', 'labels_loc_sb', 'npz')],
    'ieee39': [('runs/ieee39_static_a_88d748d4', 'records', 'npz'), ('runs/ieee39_static_b_88d748d4', 'records', 'npz'),
               ('runs/ieee39_static_b_88d748d4', 'attack_log', 'jsonl'), ('runs/ieee39_graph_v1_88d748d4', 'graph_records_sa', 'npz'),
               ('runs/ieee39_graph_v1_88d748d4', 'graph_records_sb', 'npz'), ('runs/ieee39_localization_v1', 'labels_loc_sa', 'npz'),
               ('runs/ieee39_localization_v1', 'labels_loc_sb', 'npz')],
}
K4_14 = ['runs/ieee14_graph_v1/graph_static.npz', 'runs/ieee14_graph_v1/channel_map.json', 'runs/ieee14_graph_v1/graph_schema_1.0.json',
         'runs/ieee14_graph_v1/norm_train.json', 'runs/ieee14_localization_v1/schema.json', 'runs/static_a_0411896d/constants.json',
         'runs/static_b_0411896d/constants.json', 'feature_schema.json', 'feature_schema_1.3.0.json']
K4_39 = ['runs/ieee39_graph_v1_88d748d4/graph_static.npz', 'runs/ieee39_graph_v1_88d748d4/channel_map.json',
         'runs/ieee39_graph_v1_88d748d4/graph_schema_1.0.json', 'runs/ieee39_graph_v1_88d748d4/norm_train.json',
         'runs/ieee39_localization_v1/schema.json', 'runs/ieee39_static_a_88d748d4/constants.json',
         'runs/ieee39_static_b_88d748d4/constants.json', 'feature_schema_ieee39.json', 'feature_schema_ieee39_1.3.0.json']
K4 = {'ieee14': K4_14, 'ieee39': K4_39}
KIND = {'tv': 'egitim_dogrulama', 'cal': 'kalibrasyon'}
ALLOWED = {'tv': ('train', 'val'), 'cal': ('cal',)}
GIT_TRACKED_39 = ['feature_schema_ieee39.json', 'feature_schema_ieee39_1.3.0.json']


def sha(b):
    return hashlib.sha256(b).hexdigest()


def rm_tree(path):
    import stat

    def onerr(func, pth, exc):
        try:
            os.chmod(pth, stat.S_IWRITE)
            func(pth)
        except Exception:
            pass
    if Path(path).exists():
        shutil.rmtree(path, onerror=onerr)


def dumps(o):
    return json.dumps(o, ensure_ascii=False, indent=1)


def wr(root, rel, data):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode('utf-8')
    p.write_bytes(data)
    return data


def npz_bytes(**arrs):
    bio = io.BytesIO()
    np.savez(bio, **arrs)
    return bio.getvalue()


def deriv(path, kind):
    b, e = os.path.splitext(path)
    return f"{b}.{KIND[kind]}{e}"


# --------------------------------------------------------------------------------------------------------------------
# mini depo
def map_items(sysn, rng):
    return [OrderedDict(group_id=g, band=g % 3, alpha=round(0.8 + 0.01 * g, 4), lj=[1.0 + 0.001 * g, 0.99], split=SPLITS[sysn][g]) for g in rng]


def points_rows(sysn, g, rnd):
    s = SPLITS[sysn][g]
    base = f"g{g}_d0"
    rows = []
    for k, (suf, ev, G) in enumerate((('', 'none', 1), ('_loadstep1', 'loadstep', 1), ('_drift0', 'drift', 1), ('_n14', 'n1', 0))):
        r = OrderedDict(alpha=round(rnd.random(), 5), pv=[round(rnd.random(), 4) for _ in range(3)], op_id=base + suf, group_id=g,
                        band=g % 3, split=s, dispatch_id=0, event_type=ev, G=G, limiter_changes={}, h_true=[round(rnd.random(), 4) for _ in range(2)])
        if suf:
            r['parent_id'] = base
        rows.append(r)
    return rows


def build_k2(sysn, run, rng, rnd):
    pts, labels, s4 = [], OrderedDict(), []
    n1_groups = list(rng)[:4]
    for g in rng:
        s = SPLITS[sysn][g]
        rows = points_rows(sysn, g, rnd)
        pts += rows
        keys = [r['op_id'] for r in rows[:3]] + ([rows[3]['op_id']] if g in n1_groups else [])
        for k in keys:
            labels[k] = OrderedDict(unit='cyc', group_id=g, split=s, y_star=round(rnd.random(), 5), nested={'ref': f"g{g}_d0"})
            kappas = [''] if sysn == 'ieee14' else ['|Line_4@2', '|Line_11@6']
            for kp in kappas:
                s4.append(OrderedDict(kappa=1.0, cct_status='ok', cct_lo=round(rnd.random(), 4), key=k + kp, cct_probes=[0.1, 0.2]))
    if sysn == 'ieee39' and run.endswith('ext_297bb456'):
        s4.pop()  # 4637 benzeri: bir satir eksik
    n1 = Counter(SPLITS[sysn][g] for g in n1_groups)
    plan = OrderedDict(g1={}, n1_subset=[], n1_split={k: n1.get(k, 0) for k in ('train', 'val', 'cal', 'test')})
    pb = json.dumps({'points': pts}).encode()
    lb = json.dumps(labels).encode()
    sb = ('\n'.join(json.dumps(r) for r in s4) + '\n').encode()
    return pb, lb, sb, json.dumps(plan).encode(), len(pts), len(labels), len(s4)


def build_repo(root: Path):
    import random
    rnd = random.Random(7)
    info = {'p': {}}
    tracked = []
    # bolme haritalari
    maps = {}
    for sysn in ('ieee14', 'ieee39'):
        for (run, mp, rng) in RUNS[sysn]:
            b = wr(root, mp, dumps(map_items(sysn, rng)))
            maps[mp] = b
            if sysn == 'ieee14' or True:
                tracked.append(mp)
            if mp != f"{run}/split_assignment.json":
                wr(root, f"{run}/split_assignment.json", b)
    # K2 kaynaklari
    k2sizes = {}
    for sysn in ('ieee14', 'ieee39'):
        for (run, mp, rng) in RUNS[sysn]:
            pb, lb, sb, plan, npts, nlab, ns4 = build_k2(sysn, run, rng, rnd)
            wr(root, f"{run}/points.json", pb)
            wr(root, f"{run}/labels.json", lb)
            wr(root, f"{run}/s4_cct.jsonl", sb)
            wr(root, f"{run}/s4_plan.json", plan)
            k2sizes[(sysn, run)] = (npts, nlab, ns4)
            if sysn == 'ieee14':
                tracked += [f"{run}/points.json", f"{run}/labels.json", f"{run}/s4_cct.jsonl", f"{run}/s4_plan.json", f"{run}/split_assignment.json"]
    # G dosyalari
    for sysn in ('ieee14', 'ieee39'):
        for (d, pre, ext) in GPAT[sysn]:
            for g in range(N):
                if ext == 'npz':
                    data = npz_bytes(op_id=np.array([f"g{g}_d0", f"g{g}_d0_loadstep1"]), x=np.array([rnd.random() for _ in range(5)]))
                else:
                    data = ('\n'.join(json.dumps({'op_id': f"g{g}_d0", 'v': round(rnd.random(), 4)}) for _ in range(3)) + '\n').encode()
                wr(root, f"{d}/{pre}_g{g}.{ext}", data)
    # K4 kaynaklari
    for sysn in ('ieee14', 'ieee39'):
        for p in K4[sysn]:
            base = os.path.basename(p)
            if base == 'graph_static.npz':
                data = npz_bytes(edge_attr=np.zeros((2, 2)), edge_attr_names=np.array(['a', 'b']), edge_index=np.zeros((2, 2), dtype=int),
                                 gen_bus=np.arange(2), line_idx=np.arange(2), node_attr=np.zeros((2, 2)), node_attr_names=np.array(['v', 'w']),
                                 ref_bus=np.array([0]), zi_buses=np.arange(2), zi_channels=np.arange(2))
            elif base == 'constants.json':
                splits = SPLITS[sysn]
                c = OrderedDict(NB=14, NL=20, SIG=[1.0] * 5, F=[1, 2], T=[2, 3], thr={'a': 1.0}, flat_start=[0.0] * 3, n_groups=N, n_points=N * 4)
                if sysn == 'ieee39':
                    c['ALPHA_MAX'] = 1.0
                c['group_splits'] = {str(g): splits[g] for g in range(N)}
                c['group_band'] = {str(g): g % 3 for g in range(N)}
                if sysn == 'ieee39':
                    c['points_per_group'] = {str(g): 4 for g in range(N)}
                data = json.dumps(c).encode()
            elif base == 'norm_train.json':
                data = json.dumps({'groups': [g for g in range(N) if SPLITS[sysn][g] == 'train'], 'n_records': 5,
                                   'scope': 'S-a train only (mini)', 'schema_version': '1.0', 'z': {'mean': [0.0]}}).encode()
            else:
                data = json.dumps({'schema': base, 'sistem': sysn, 'fields': ['a', 'b'], 'forbidden': ['features_primary']}).encode()
            wr(root, p, data)
            if sysn == 'ieee14' or p in GIT_TRACKED_39:
                tracked.append(p)
    # X dosyalari
    xs14 = ['runs/static_a_0411896d/features_primary.npz', 'runs/static_b_0411896d/features_primary.npz', 'runs/static_a_0411896d/t13b_repro_records.npz',
            'runs/static_b_0411896d/t13b_repro_records.npz', 'runs/static_b_0411896d/attack_log.jsonl', 'runs/ieee14_join_v1/join_table.npz',
            'runs/ieee14_strata_v1/strata_ids.npz']
    for p in xs14:
        wr(root, p, npz_bytes(op_id=np.array([f"g{g}_d0" for g in range(N)])) if p.endswith('.npz') else b'{"op_id":"g1_d0"}\n')
    stale = 'runs/ieee39_static_a_1e2ab319'
    for g in range(N):
        wr(root, f"{stale}/records_g{g}.npz", npz_bytes(op_id=np.array([f"g{g}_d0"])))
    for n in ('access_log.jsonl', 'audit.json', 'env_pip_freeze.txt', 'features_primary.npz', 'manifest.json', 'records_index.jsonl', 'report.json',
              'run_log.jsonl', 't13b_repro.jsonl', 't13b_repro_records.npz'):
        wr(root, f"{stale}/{n}", npz_bytes(a=np.arange(3)) if n.endswith('.npz') else b'{"x":1}\n')
    wr(root, f"{stale}/constants.json", (root / 'runs/ieee39_static_a_88d748d4/constants.json').read_bytes())  # K4 ile ayni bayt
    xs39 = ['runs/ieee39_full_v1/audit.json', 'runs/ieee39_full_v1/manifest.json', 'runs/ieee39_static_a_88d748d4/features_primary.npz',
            'runs/ieee39_static_b_88d748d4/attack_log.jsonl']
    for p in xs39:
        wr(root, p, npz_bytes(a=np.arange(4)) if p.endswith('.npz') else b'{"y":2}\n')
    # kilitler, FROZEN, kartlar
    sm = {p: sha(b) for p, b in maps.items()}
    lock14 = {'files': {'runs/full_v1/split_assignment.json': sm['runs/full_v1/split_assignment.json'],
                        'on_kayit/split_assignment_ext.json': sm['on_kayit/split_assignment_ext.json'],
                        'runs/full_v1_ext_1342feda/split_assignment.json': sm['on_kayit/split_assignment_ext.json'],
                        'runs/full_v1/labels.json': sha((root / 'runs/full_v1/labels.json').read_bytes())}}
    lock39 = {'files': {'on_kayit/split_assignment_ieee39.json': sm['on_kayit/split_assignment_ieee39.json'],
                        'on_kayit/split_assignment_ieee39_ext.json': sm['on_kayit/split_assignment_ieee39_ext.json'],
                        'runs/ieee39_full_v1/split_assignment.json': sm['on_kayit/split_assignment_ieee39.json'],
                        'runs/ieee39_full_v1/points.json': sha((root / 'runs/ieee39_full_v1/points.json').read_bytes())}}
    wr(root, 'on_kayit/analiz_kumesi_kilidi_ieee14.json', dumps(lock14))
    tracked.append('on_kayit/analiz_kumesi_kilidi_ieee14.json')
    wr(root, 'on_kayit/analiz_kumesi_kilidi_ieee39.json', dumps(lock39))  # git disi
    wr(root, 'verify_locks.py', "FROZEN = {\n" + ''.join(f"    '{p}': '{sm[p]}',\n" for p in
                                                       ('on_kayit/split_assignment_ieee39.json', 'on_kayit/split_assignment_ieee39_ext.json', 'on_kayit/split_assignment_ext.json')) + "}\n")
    tracked.append('verify_locks.py')
    # kisitli release zip'leri (yer tutucu) ve kartlar
    rz = {}
    rr = np.random.RandomState(3)
    (root / '_restricted').mkdir(exist_ok=True)
    for z in ('ieee14_v2.zip', 'ieee39_v1_core.zip', 'ieee39_v1_static_b.zip'):
        bio = io.BytesIO()
        with zipfile.ZipFile(bio, 'w') as zf:
            zf.writestr('x.bin', rr.bytes(64))
        (root / '_restricted' / z).write_bytes(bio.getvalue())
        rz[z] = sha(bio.getvalue())
    wr(root, 'VERI_KARTI_IEEE14.md', f"# kart\nRelease `ieee14_v2.zip` (847 dosya; SHA-256 `{rz['ieee14_v2.zip']}`).\n")
    wr(root, 'VERI_KARTI_IEEE39.md', f"# kart\n`ieee39_v1_core.zip` (840 dosya; SHA-256 `{rz['ieee39_v1_core.zip']}`) ve `ieee39_v1_static_b.zip` (252 dosya; SHA-256 `{rz['ieee39_v1_static_b.zip']}`).\n")
    # release listeleri
    rel14, rel39 = {}, {}
    for (d, pre, ext) in GPAT['ieee14']:
        for g in range(N):
            rel14[f"{d}/{pre}_g{g}.{ext}"] = sha((root / f"{d}/{pre}_g{g}.{ext}").read_bytes())
    for p in xs14:
        rel14[p] = sha((root / p).read_bytes())
    for (d, pre, ext) in GPAT['ieee39']:
        for g in range(N):
            rel39[f"{d}/{pre}_g{g}.{ext}"] = sha((root / f"{d}/{pre}_g{g}.{ext}").read_bytes())
    for (run, mp, rng) in RUNS['ieee39']:
        for f in ('labels.json', 'points.json', 's4_cct.jsonl', 'split_assignment.json', 's4_plan.json'):
            rel39[f"{run}/{f}"] = sha((root / f"{run}/{f}").read_bytes())
    for p in K4_39[:7]:
        rel39[p] = sha((root / p).read_bytes())
    for g in range(N):
        rel39[f"{stale}/records_g{g}.npz"] = sha((root / f"{stale}/records_g{g}.npz").read_bytes())
    for n in ('access_log.jsonl', 'audit.json', 'constants.json', 'env_pip_freeze.txt', 'features_primary.npz', 'manifest.json', 'records_index.jsonl',
              'report.json', 'run_log.jsonl', 't13b_repro.jsonl', 't13b_repro_records.npz'):
        rel39[f"{stale}/{n}"] = sha((root / f"{stale}/{n}").read_bytes())
    for p in xs39 + ['on_kayit/analiz_kumesi_kilidi_ieee39.json']:
        rel39[p] = sha((root / p).read_bytes())
    wr(root, 'release_sha256_ieee14_v2.json', dumps(rel14))
    wr(root, 'release_sha256_ieee39_v1.json', dumps(rel39))
    # git
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM='1')
    g = lambda *a: subprocess.run(['git', '-c', 'safe.directory=*', '-c', 'core.autocrlf=false', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
                                   '-C', str(root)] + list(a), capture_output=True, text=True, env=env)
    g('init', '-q')
    for i in range(0, len(tracked), 40):
        r = g('add', '--', *tracked[i:i + 40])
        assert r.returncode == 0, r.stderr
    r = g('commit', '-q', '-m', 'mini')
    assert r.returncode == 0, r.stderr
    commit = g('rev-parse', 'HEAD').stdout.strip()
    # profil
    prof = {
        'n_groups': N, 'split_counts': {'train': 6, 'val': 2, 'cal': 2, 'test': 2},
        'release_total': {'ieee14': len(rel14), 'ieee39': len(rel39)},
        'x_ieee14': 7, 'x_ieee39_stale_other': 11, 'x_ieee39_other': 7,
        'points_per_group': 4, 'g1_labels_per_group': 3, 'points_per_run': 24, 'labels_per_run': 22, 'n1_per_run': 4,
        'sys_points': 48, 'sys_labels': 44, 's4_rows': {'ieee39': [44, 43]},
        'constants_keys': {'ieee14': 11, 'ieee39': 13},
        'map_prefixes': {p: sm[p][:8] for p in ('runs/full_v1/split_assignment.json', 'on_kayit/split_assignment_ext.json',
                                                'on_kayit/split_assignment_ieee39.json', 'on_kayit/split_assignment_ieee39_ext.json')},
    }
    assert len(rel39) == 129 and len(rel14) == 91, (len(rel14), len(rel39))
    wr(root, '_profile.json', json.dumps(prof))
    info.update(root=root, commit=commit, rz=rz, prof=str(root / '_profile.json'), g=g)
    return info


# --------------------------------------------------------------------------------------------------------------------
# mini paket
class Model:
    def __init__(self):
        self.arch = {}          # (sys, kind) -> OrderedDict(member -> bytes)
        self.sums_mut = None
        self.man_mut = None
        self.repo_restore = []
        self.no_restricted = False
        self.sema = OrderedDict()
        self.root_extra = {}
        self.doc_override = {}
        self.man_style = 'flat'


def read_json(root, rel):
    return json.loads((Path(root) / rel).read_text(encoding='utf-8'))


def group_of(ident):
    import re
    m = re.match(r'^g(\d+)_', ident)
    return int(m.group(1)) if m else None


def build_model(info, scope=None, split_override=None):
    root = info['root']
    M = Model()
    for sysn in ('ieee14', 'ieee39'):
        spl = dict(enumerate(SPLITS[sysn]))
        if split_override and sysn in split_override:
            spl = dict(enumerate(split_override[sysn]))
        for kind in ('tv', 'cal'):
            A = OrderedDict()
            rt = f"{sysn}_{KIND[kind]}"
            allowed = ALLOWED[kind]
            ins = lambda g: scope is None or g in scope.get(sysn, set())
            for (d, pre, ext) in GPAT[sysn]:
                for g in range(N):
                    if spl[g] in allowed and ins(g):
                        A[f"{rt}/{d}/{pre}_g{g}.{ext}"] = (Path(root) / f"{d}/{pre}_g{g}.{ext}").read_bytes()
            for p in K4[sysn]:
                A[f"{rt}/{p}"] = (Path(root) / p).read_bytes()
            for (run, mp, rng) in RUNS[sysn]:
                # points
                pts = read_json(root, f"{run}/points.json")['points']
                keep = [r for r in pts if spl[r['group_id']] in allowed and ins(r['group_id'])]
                A[f"{rt}/{deriv(run + '/points.json', kind)}"] = dumps({'points': keep}).encode('utf-8')
                lab = read_json(root, f"{run}/labels.json")
                keepl = OrderedDict((k, v) for k, v in lab.items() if spl[group_of(k)] in allowed and ins(group_of(k)))
                A[f"{rt}/{deriv(run + '/labels.json', kind)}"] = dumps(keepl).encode('utf-8')
                lines = (Path(root) / f"{run}/s4_cct.jsonl").read_bytes().split(b'\n')
                lines = [l for l in lines if l]
                kl = [l for l in lines if spl[group_of(json.loads(l)['key'])] in allowed and ins(group_of(json.loads(l)['key']))]
                A[f"{rt}/{deriv(run + '/s4_cct.jsonl', kind)}"] = b''.join(l + b'\n' for l in kl)
                items = json.loads((Path(root) / mp).read_text(encoding='utf-8'), object_pairs_hook=OrderedDict)
                keep_sp = ('train', 'val') if kind == 'tv' else ('train', 'val', 'cal')
                out = []
                for it in items:
                    if it['split'] in keep_sp:
                        out.append(it)
                    else:
                        out.append(OrderedDict(group_id=it['group_id'], band=it['band'], split=it['split']))
                A[f"{rt}/{deriv(run + '/split_assignment.json', kind)}"] = dumps(out).encode('utf-8')
            M.arch[(sysn, kind)] = A
        for p in K4[sysn]:
            b = os.path.basename(p)
            if b.startswith('feature_schema') or b in ('graph_schema_1.0.json', 'schema.json'):
                M.sema[f"{sysn}__{b}"] = (Path(root) / p).read_bytes()
    return M


def write_package(info, M, pkg: Path):
    root = Path(info['root'])
    if pkg.exists():
        rm_tree(pkg)
    (pkg / 'veri').mkdir(parents=True)
    (pkg / 'ajan').mkdir()
    if not M.no_restricted:
        (pkg / 'KISITLI_tam_veri').mkdir()
    entries, zsha = [], {}
    sums = []
    for (sysn, kind), A in M.arch.items():
        name = f"{sysn}_{KIND[kind]}.zip"
        with zipfile.ZipFile(pkg / 'veri' / name, 'w', zipfile.ZIP_STORED) as zf:
            for m, b in A.items():
                zi = zipfile.ZipInfo(m, date_time=(2026, 11, 23, 0, 0, 0))
                zf.writestr(zi, b)
                entries.append({'archive': name, 'path': m.split('/', 1)[1], 'sha256': sha(b)})
        zsha[name] = sha((pkg / 'veri' / name).read_bytes())
        sums.append((zsha[name], name))
    sumtxt = ''.join(f"{h}  {n}\n" for h, n in sums)
    if M.sums_mut:
        sumtxt = M.sums_mut(sumtxt)
    (pkg / 'veri' / 'SHA256SUMS.txt').write_text(sumtxt, encoding='utf-8')
    excluded = []
    spl = SPLITS
    for sysn in ('ieee14', 'ieee39'):
        for (d, pre, ext) in GPAT[sysn]:
            for g in range(N):
                if spl[sysn][g] == 'test':
                    excluded.append({'path': f"{d}/{pre}_g{g}.{ext}", 'sha256': sha((root / f"{d}/{pre}_g{g}.{ext}").read_bytes()), 'split': 'test'})
    man = {'commit': info['commit'], 'zips': [{'name': n, 'sha256': h} for h, n in sums], 'files': entries, 'excluded_test_files': excluded}
    if M.man_style == 'arsivler':
        # kok ajanin gercek kod sinamasi yapisi: arsivler[zip] altinda kok/sha256/boyut/girdiler[].arsiv_ici_yol
        arsivler = OrderedDict()
        for (h, nm) in sums:
            rt = nm[:-4]
            gl = [e for e in entries if e['archive'] == nm]
            arsivler[nm] = OrderedDict(kok=rt + '/', sha256=h, boyut=(pkg / 'veri' / nm).stat().st_size, girdi_sayisi=len(gl),
                                       g_dosya_sayisi=sum(1 for e in gl if '_g' in e['path'].rsplit('/', 1)[-1]),
                                       girdiler=[{'arsiv_ici_yol': e['path'], 'sha256': e['sha256'], 'sinif': 'x'} for e in gl])
        man = {'commit': info['commit'], 'arsivler': arsivler, 'hariç_tutulan_test': excluded}
    if M.man_mut:
        man = M.man_mut(man)
    (pkg / 'ajan' / 'manifest.json').write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding='utf-8')
    lines = []
    if not M.no_restricted:
        for z in ('ieee14_v2.zip', 'ieee39_v1_core.zip', 'ieee39_v1_static_b.zip'):
            shutil.copy(root / '_restricted' / z, pkg / 'KISITLI_tam_veri' / z)
            lines.append(f"{info['rz'][z]}  {z}\n")
        (pkg / 'KISITLI_tam_veri' / 'SHA256SUMS.txt').write_text(''.join(lines), encoding='utf-8')
        (pkg / 'KISITLI_tam_veri' / 'KISITLI_OKU_BENI.md').write_text('# kisitli (sentetik)\n', encoding='utf-8')
    # belgeler, ajan dosyalari, sema
    for nm in ('00_OKU_BENI', '01_ALAN_BAGLAMI', '02_IEEE14_VERI_KUMESI', '03_IEEE39_VERI_KUMESI', '04_KULLANIM_VE_HIJYEN'):
        (pkg / f"{nm}.md").write_text('# belge (sentetik)\n', encoding='utf-8')
        (pkg / f"{nm}.pdf").write_bytes(b'%PDF-1.4 sentetik\n')
    (pkg / 'ajan' / 'AJAN_REHBERI.md').write_text('# ajan rehberi (sentetik)\n', encoding='utf-8')
    (pkg / 'ajan' / 'ornek_yukleme.py').write_text('# sentetik\n', encoding='utf-8')
    (pkg / 'ajan' / 'sema').mkdir()
    for nm, b in M.sema.items():
        (pkg / 'ajan' / 'sema' / nm).write_bytes(b)
    for rel, b in M.root_extra.items():
        (pkg / rel).parent.mkdir(parents=True, exist_ok=True)
        (pkg / rel).write_bytes(b)
    for rel, b in M.doc_override.items():
        (pkg / rel).write_bytes(b)


# --------------------------------------------------------------------------------------------------------------------
# bozulmalar: her biri Model'i degistirir (paket sonradan tutarli manifest/SHA ile yazilir; yalniz amaclanan kusur kalir)
def memb(sysn, kind, rel):
    return f"{sysn}_{KIND[kind]}/{rel}"


def mut_json(M, key, fn, ser=True):
    A = M.arch[key[:2]]
    name = key[2]
    obj = json.loads(A[name].decode('utf-8'), object_pairs_hook=OrderedDict)
    obj = fn(obj)
    A[name] = dumps(obj).encode('utf-8')


def c01(info, M):  # eksik dosya
    del M.arch[('ieee14', 'tv')][memb('ieee14', 'tv', 'runs/static_a_0411896d/records_g0.npz')]


def c02(info, M):  # tabloda olmayan dosya
    M.arch[('ieee14', 'tv')][memb('ieee14', 'tv', 'runs/extra/notlar.txt')] = b'merhaba\n'


def c03(info, M):  # yanlis SHA (SHA256SUMS)
    def f(t):
        l = t.splitlines()
        h, n = l[0].split('  ')
        l[0] = ('0' if h[0] != '0' else '1') + h[1:] + '  ' + n
        return '\n'.join(l) + '\n'
    M.sums_mut = f


def c03b(info, M):  # yanlis SHA (manifest uyesi)
    def f(man):
        e = man['files'][5]
        e['sha256'] = ('0' if e['sha256'][0] != '0' else '1') + e['sha256'][1:]
        return man
    M.man_mut = f


def c03c(info, M):  # yanlis SHA (release listesi, depoda)
    p = Path(info['root']) / 'release_sha256_ieee14_v2.json'
    orig = p.read_bytes()
    d = json.loads(orig)
    k = 'runs/static_a_0411896d/records_g2.npz'
    d[k] = ('0' if d[k][0] != '0' else '1') + d[k][1:]
    p.write_text(dumps(d), encoding='utf-8')
    M.repo_restore.append((p, orig))


def c04(info, M):  # test grubu dosyasi ekip arsivinde
    rel = 'runs/static_a_0411896d/records_g1.npz'   # ieee14 grup 1 = test
    M.arch[('ieee14', 'tv')][memb('ieee14', 'tv', rel)] = (Path(info['root']) / rel).read_bytes()


def c05(info, M):  # kalibrasyon grubu dosyasi egitim + dogrulama arsivinde
    rel = 'runs/static_a_0411896d/records_g4.npz'   # ieee14 grup 4 = cal
    M.arch[('ieee14', 'tv')][memb('ieee14', 'tv', rel)] = (Path(info['root']) / rel).read_bytes()


def c06(info, M):  # K2 turevinde test satiri
    root = Path(info['root'])
    par = read_json(root, 'runs/full_v1/points.json')['points']
    trow = next(r for r in par if r['split'] == 'test')
    mut_json(M, ('ieee14', 'tv', memb('ieee14', 'tv', 'runs/full_v1/points.egitim_dogrulama.json')), lambda o: (o['points'].append(trow), o)[1])


def c07a(info, M):  # key alaninda test kimligi
    A = M.arch[('ieee14', 'tv')]
    n = memb('ieee14', 'tv', 'runs/full_v1/s4_cct.egitim_dogrulama.jsonl')
    lines = A[n].split(b'\n')
    o = json.loads(lines[0])
    o['key'] = 'g1_d0'
    lines[0] = json.dumps(o).encode()
    A[n] = b'\n'.join(lines)


def c07b(info, M):  # ic ice alanda test kimligi (parent_id)
    def f(o):
        for r in o['points']:
            if 'parent_id' in r:
                r['parent_id'] = 'g1_d0'
                break
        return o
    mut_json(M, ('ieee14', 'tv', memb('ieee14', 'tv', 'runs/full_v1/points.egitim_dogrulama.json')), f)


def c07c(info, M):  # ic ice alanda (labels degerinin ic sozlugu) test kimligi
    def f(o):
        k = next(iter(o))
        o[k]['nested']['ref'] = 'g1_d0'
        return o
    mut_json(M, ('ieee14', 'tv', memb('ieee14', 'tv', 'runs/full_v1/labels.egitim_dogrulama.json')), f)


def c08(info, M):  # K4 dosyasinda kimliksiz, test grubu basina deger listesi
    mut_json(M, ('ieee14', 'tv', memb('ieee14', 'tv', 'runs/static_a_0411896d/constants.json')),
             lambda o: (o.__setitem__('per_group_extra', [0.1 * i for i in range(12)]), o)[1])


def c09(info, M):  # IEEE14 haritasiyla IEEE39 paketi
    pass  # build_model(split_override=...) ile yapilir


def c10(info, M):  # satir sirasi degisimi
    def f(o):
        p = o['points']
        p[0], p[1] = p[1], p[0]
        return o
    mut_json(M, ('ieee14', 'tv', memb('ieee14', 'tv', 'runs/full_v1/points.egitim_dogrulama.json')), f)


def c10b(info, M):  # satir sirasi degisimi (JSONL)
    A = M.arch[('ieee39', 'tv')]
    n = memb('ieee39', 'tv', 'runs/ieee39_full_v1/s4_cct.egitim_dogrulama.jsonl')
    ls = [l for l in A[n].split(b'\n') if l]
    ls[0], ls[1] = ls[1], ls[0]
    A[n] = b''.join(l + b'\n' for l in ls)


def c11(info, M):  # yinelenen satir
    mut_json(M, ('ieee14', 'tv', memb('ieee14', 'tv', 'runs/full_v1/points.egitim_dogrulama.json')),
             lambda o: (o['points'].insert(1, copy.deepcopy(o['points'][0])), o)[1])


def c12(info, M):  # suzulmus parcada deger degisikligi
    def f(o):
        o['points'][3]['alpha'] = o['points'][3]['alpha'] + 0.001
        return o
    mut_json(M, ('ieee14', 'tv', memb('ieee14', 'tv', 'runs/full_v1/points.egitim_dogrulama.json')), f)


def c12b(info, M):  # deger degisikligi (kalibrasyon turevi, labels)
    def f(o):
        k = list(o)[0]
        o[k]['y_star'] = o[k]['y_star'] + 0.01
        return o
    mut_json(M, ('ieee39', 'cal', memb('ieee39', 'cal', 'runs/ieee39_full_v1/labels.kalibrasyon.json')), f)


def c13(info, M):  # eksik satir
    mut_json(M, ('ieee14', 'tv', memb('ieee14', 'tv', 'runs/full_v1/points.egitim_dogrulama.json')), lambda o: (o['points'].pop(), o)[1])


def c14(info, M):  # K2b'de test grubunda alpha kalmasi
    def f(o):
        for it in o:
            if it['split'] == 'test':
                it['alpha'] = 0.5
                break
        return o
    mut_json(M, ('ieee14', 'tv', memb('ieee14', 'tv', 'runs/full_v1/split_assignment.egitim_dogrulama.json')), f)


def c15(info, M):  # turev adinin kilitli yolla cakismasi
    A = M.arch[('ieee14', 'tv')]
    old = memb('ieee14', 'tv', 'runs/full_v1/labels.egitim_dogrulama.json')
    new = memb('ieee14', 'tv', 'runs/full_v1/labels.json')
    A[new] = A.pop(old)


def cT(info, M):  # arsivler[...] bicimli manifestte uye SHA'si yanlis
    M.man_style = 'arsivler'

    def f(man):
        e = man['arsivler']['ieee14_egitim_dogrulama.zip']['girdiler'][3]
        e['sha256'] = ('0' if e['sha256'][0] != '0' else '1') + e['sha256'][1:]
        return man
    M.man_mut = f


def cK(info, M):  # tam kipte KISITLI yok
    M.no_restricted = True


def cS(info, M):  # sema kopyasi bozuk
    k = next(iter(M.sema))
    M.sema[k] = M.sema[k] + b' '


def cS2(info, M):  # sema'da tanimsiz dosya
    M.sema['ieee14__baska.json'] = b'{"x": 1}'


def cR1(info, M):  # manifestte arsive atifli hayalet kayit
    def f(man):
        man['files'].append({'archive': 'ieee14_egitim_dogrulama.zip', 'path': 'runs/yok/hayalet.npz', 'sha256': 'a' * 64})
        return man
    M.man_mut = f


def cR2(info, M):  # uye arsivden silindi, manifestte duruyor
    rel = 'runs/static_a_0411896d/records_g0.npz'
    b = M.arch[('ieee14', 'tv')].pop(memb('ieee14', 'tv', rel))

    def f(man):
        man['files'].append({'archive': 'ieee14_egitim_dogrulama.zip', 'path': rel, 'sha256': sha(b)})
        return man
    M.man_mut = f


def c11b(info, M):  # JSON turevinde yinelenen anahtar
    A = M.arch[('ieee14', 'tv')]
    n = memb('ieee14', 'tv', 'runs/full_v1/labels.egitim_dogrulama.json')
    obj = json.loads(A[n].decode('utf-8'), object_pairs_hook=OrderedDict)
    parts = [json.dumps(k) + ':' + json.dumps(v) for k, v in obj.items()]
    parts.insert(1, parts[0])
    A[n] = ('{' + ','.join(parts) + '}').encode('utf-8')


def cRoot(info, M):  # paket kokunda izin listesinde olmayan dosya
    M.root_extra['notlar.txt'] = b'x\n'


def cDoc(info, M):  # MD belgede test grubu belirteci
    M.doc_override['00_OKU_BENI.md'] = b'# belge\nornek kimlik g1_d0 burada\n'


CASES = [
    # (kimlik, aciklama, mutator, beklenen basarisiz kontroller (alt kume), build secenekleri)
    ('01', 'eksik dosya', c01, {'D1', 'D4'}, {}),
    ('02', 'tabloda olmayan dosya', c02, {'D1', 'D4'}, {}),
    ('03', 'yanlis SHA (SHA256SUMS)', c03, {'D6'}, {}),
    ('03b', 'yanlis SHA (manifest uyesi)', c03b, {'D6'}, {}),
    ('03c', 'yanlis SHA (release listesi)', c03c, {'D0', 'D2'}, {}),
    ('04', 'test grubu dosyasi ekip arsivinde', c04, {'D1', 'D5'}, {}),
    ('05', 'kal grubu dosyasi egitim+dogrulama arsivinde', c05, {'D1', 'D5'}, {}),
    ('06', 'K2 turevinde test satiri', c06, {'D3', 'D5'}, {}),
    ('07a', 'key alaninda test kimligi', c07a, {'D3', 'D5'}, {}),
    ('07b', 'ic ice alanda test kimligi (parent_id)', c07b, {'D3', 'D5'}, {}),
    ('07c', 'ic ice alanda test kimligi (labels ic sozluk)', c07c, {'D3', 'D5'}, {}),
    ('08', 'K4 dosyasinda kimliksiz test grubu basina deger listesi', c08, {'D2', 'D5'}, {}),
    ('09', 'IEEE14 haritasiyla IEEE39 paketi', c09, {'D1', 'D5'}, {'split_override': {'ieee39': SPLITS['ieee14']}}),
    ('10', 'satir sirasi degisimi (JSON)', c10, {'D3'}, {}),
    ('10b', 'satir sirasi degisimi (JSONL)', c10b, {'D3'}, {}),
    ('11', 'yinelenen satir', c11, {'D3', 'D4'}, {}),
    ('12', 'suzulmus parcada deger degisikligi (points)', c12, {'D3'}, {}),
    ('12b', 'suzulmus parcada deger degisikligi (kalibrasyon labels)', c12b, {'D3'}, {}),
    ('13', 'eksik satir', c13, {'D3', 'D4'}, {}),
    ('14', "K2b'de test grubunda alpha kalmasi", c14, {'D3'}, {}),
    ('15', 'turev adinin kilitli yolla cakismasi', c15, {'D1', 'D6'}, {}),
    ('TR-B', 'arsivler[] bicimli manifest, uye SHA yanlis', cT, {'D6'}, {}),
    ('B2a', 'tam kipte KISITLI_tam_veri yok', cK, {'D6'}, {}),
    ('B2b', 'ajan/sema kopyasi bozuk', cS, {'D2'}, {}),
    ('B2c', 'ajan/sema tanimsiz dosya', cS2, {'D2'}, {}),
    ('R1', 'manifestte arsive atifli hayalet kayit', cR1, {'D6'}, {}),
    ('R2', 'uye arsivden silinmis ama manifestte listeli', cR2, {'D1', 'D6'}, {}),
    ('11b', 'JSON turevinde yinelenen anahtar', c11b, {'D3'}, {}),
    ('ROOT', 'paket kokunda izinsiz dosya', cRoot, {'D6'}, {}),
    ('DOC', 'MD belgede test grubu belirteci', cDoc, {'D5'}, {}),
]


def failing(rep):
    return {k for k, c in rep['kontroller'].items() if c['status'] == 'FAIL' and k != 'D7'}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--workdir', default=None)
    ap.add_argument('--log', default=str(HERE.parent / 'runs' / 'drive_paket_v1' / 'selftest_r2.txt'))
    ap.add_argument('--keep', action='store_true')
    a = ap.parse_args(argv)
    wd = Path(a.workdir) if a.workdir else Path(tempfile.mkdtemp(prefix='drive_selftest_'))
    if wd.exists():
        rm_tree(wd)
    wd.mkdir(parents=True)
    log = []
    def L(s):
        print(s)
        log.append(s)
    L(f"audit_drive_paket oz sinamasi (kart v0.3.1 D7); denetci sha256={AU.sha256_file(HERE / 'audit_drive_paket.py')}")
    L(f"selftest sha256={AU.sha256_file(Path(__file__).resolve())}; python {sys.version.split()[0]}; calisma dizini gecici (sentetik veri)")
    info = build_repo(wd / 'repo')
    ok_all = True
    results = []
    pkg = wd / 'pkg'

    def audit(M=None, partial=None, tag='x', scope=None, sp=None):
        out = wd / f"out_{tag}"
        rp = AU.run_audit(pkg, info['commit'], out, repo=info['root'], partial=partial, profile=info['prof'])
        return rp

    def check(cid, desc, expect_fail, rp, extra=''):
        nonlocal ok_all
        if expect_fail is None:
            good = rp['karar'] in ('PASS',)
            exp = 'PASS'
        elif expect_fail == 'PARTIAL':
            good = rp['karar'] == 'PASS_PARTIAL'
            exp = 'PASS_PARTIAL'
        else:
            fl = failing(rp)
            good = rp['karar'] == 'FAIL' and expect_fail <= fl
            exp = f"FAIL ({'+'.join(sorted(expect_fail))} beklenen)"
        got = f"{rp['karar']} [{'+'.join(sorted(failing(rp))) or '-'}]"
        ok_all &= good
        L(f"{'OK  ' if good else 'HATA'} {cid:>4} {desc}: beklenen {exp}; bulunan {got} {extra}")
        if not good:
            for k, c in rp['kontroller'].items():
                if c['status'] != 'PASS' and k != 'D7':
                    L(f"       {k} {c['status']}: {c['reason'][:300]}")
        results.append((cid, good))

    # temiz durum (tam kip)
    M = build_model(info)
    write_package(info, M, pkg)
    rp = audit(tag='clean')
    check('TEMIZ', 'temiz mini paket (tam kip)', None, rp)
    if rp['karar'] != 'PASS':
        for k, c in rp['kontroller'].items():
            for s in c['subchecks']:
                if s['status'] != 'PASS':
                    L(f"       {k}.{s['id']} {s['status']}: {s['reason'][:300]}")
    # CLI yolu
    cp = subprocess.run([sys.executable, '-B', str(HERE / 'audit_drive_paket.py'), '--pkg', str(pkg), '--commit', info['commit'],
                         '--out', str(wd / 'out_cli'), '--repo', str(info['root']), '--profile', info['prof']], capture_output=True, text=True,
                        env=dict(os.environ, PYTHONUTF8='1'))
    good = cp.returncode == 0 and (wd / 'out_cli' / 'audit.json').is_file() and json.loads((wd / 'out_cli' / 'audit.json').read_text(encoding='utf-8'))['karar'] == 'PASS'
    ok_all &= good
    L(f"{'OK  ' if good else 'HATA'} CLI  komut satiri yolu (cikis kodu {cp.returncode}, audit.json yazildi)")
    # erisim gunlugu
    lg = wd / 'out_cli' / 'audit_access_log.jsonl'
    recs = [json.loads(x) for x in lg.read_text(encoding='utf-8').splitlines()] if lg.is_file() else []
    keys_ok = bool(recs) and all(set(r) >= {'yol', 'rol', 'bolme', 'sha', 'ajan'} and r['ajan'] == 'audit_drive_paket' for r in recs)
    roles = {r['rol'] for r in recs}
    has_test_hash = any(r['rol'] == 'hash' and r['bolme'] == 'test' for r in recs)
    has_x = any(r['rol'] == 'hash' and 'features_primary' in r['yol'] for r in recs)
    has_filter = any(r['rol'] == 'filter-parse' for r in recs)
    good = keys_ok and roles <= {'hash', 'structural-check', 'filter-parse', 'read'} and has_test_hash and has_x and has_filter
    ok_all &= good
    L(f"{'OK  ' if good else 'HATA'} LOG  erisim gunlugu: {len(recs)} kayit, roller {sorted(roles)}; test G hash={has_test_hash}, X hash={has_x}, K2 filter-parse={has_filter}")
    # diagnose birimi: fazla satir varken de sira degisimi
    dg = AU.diagnose([('a', '1'), ('b', '2'), ('c', '3'), ('d', '4')], [('b', '2'), ('a', '1'), ('x', '9'), ('c', '3'), ('d', '4')])
    good = (not dg['esit']) and dg['fazla'] == 1 and dg['sira_degisti'] is True
    ok_all &= good
    L(f"{'OK  ' if good else 'HATA'} UNIT diagnose: fazla satir + kesisimde sira degisimi yakalandi")
    # temiz durum, kok ajanin manifest yapisiyla (arsivler[zip].kok/sha256/girdiler[].arsiv_ici_yol)
    M = build_model(info)
    M.man_style = 'arsivler'
    write_package(info, M, pkg)
    rp = audit(tag='clean_arsivler')
    check('TEMIZ-TR', "temiz mini paket, 'arsivler[]' bicimli manifest", None, rp)
    # temiz kismi kip
    scope = {'ieee14': {0, 2}, 'ieee39': {1, 2}}
    M = build_model(info, scope=scope)
    write_package(info, M, pkg)
    rp = audit(partial='ieee14=0,2;ieee39=1,2', tag='partial_clean')
    check('KISMI', 'temiz kismi paket (--allow-partial-groups)', 'PARTIAL', rp)
    cp2 = subprocess.run([sys.executable, '-B', str(HERE / 'audit_drive_paket.py'), '--pkg', str(pkg), '--commit', info['commit'],
                          '--out', str(wd / 'out_cli2'), '--repo', str(info['root']), '--profile', info['prof'],
                          '--allow-partial-groups', 'ieee14=0,2;ieee39=1,2'], capture_output=True, text=True, env=dict(os.environ, PYTHONUTF8='1'))
    good = cp2.returncode == 2
    ok_all &= good
    L(f"{'OK  ' if good else 'HATA'} CLI2 kismi paket cikis kodu {cp2.returncode} (beklenen 2: PASS_PARTIAL)")
    # kismi kip + test grubu dosyasi
    M = build_model(info, scope=scope)
    rel = 'runs/static_a_0411896d/records_g1.npz'
    M.arch[('ieee14', 'tv')][memb('ieee14', 'tv', rel)] = (Path(info['root']) / rel).read_bytes()
    write_package(info, M, pkg)
    rp = audit(partial='ieee14=0,2;ieee39=1,2', tag='partial_bad')
    check('KISMI-B', 'kismi kip + test grubu dosyasi', {'D1', 'D5'}, rp)
    # 15 bozulma
    for cid, desc, fn, expect, opts in CASES:
        M = build_model(info, split_override=opts.get('split_override'))
        fn(info, M)
        try:
            write_package(info, M, pkg)
            rp = audit(tag=f"c{cid}")
        finally:
            for p, orig in M.repo_restore:
                p.write_bytes(orig)
        check(cid, desc, expect, rp)
    nfail_cases = sum(1 for c, g in results if g)
    L(f"toplam {len(results)} durum (+CLI); basarili {nfail_cases}")
    L('SELFTEST: ' + ('PASS' if ok_all else 'FAIL'))
    lp = Path(a.log)
    lp.parent.mkdir(parents=True, exist_ok=True)
    lp.write_text('\n'.join(log) + '\n', encoding='utf-8')
    if not a.keep:
        rm_tree(wd)
    return 0 if ok_all else 1


if __name__ == '__main__':
    sys.exit(main())
