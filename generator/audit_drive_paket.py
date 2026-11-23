# -*- coding: utf-8 -*-
"""Drive paketi bagimsiz denetcisi (plan_taslak/DRIVE_PAKETI_KARTI.md v0.3.1, par. 4: D0-D6; D7 oz sinamadir).

Kullanim:
  audit_drive_paket.py --pkg <paket dizini> --commit <C> --out <rapor dizini>
                       [--repo <depo>] [--allow-partial-groups <liste>] [--profile <json>]

Bagimsizlik: bu dosya uretici kodunu (generator/drive_paket.py) okumaz/ice aktarmaz; yalniz karti ve kaynak veriyi kullanir.
Hijyen: test satirlari icin yalniz kimlik, konum ve sayim yazilir; hicbir deger basilmaz. features_primary.npz, join_table.npz,
strata_ids.npz ve birlesik attack_log.jsonl ACILMAZ (yalniz SHA-256 icin bayt okunur). K2 ebeveynlerinin test satirlari yalniz
ayristirilip sayilir; esitlik denetimi yalniz test disi satirlarda yapilir. KISITLI_tam_veri zip'leri ACILMAZ (yalniz SHA).

--allow-partial-groups: kod sinamasinda yalniz birkac grubu kopyalanmis paketler icin. Bicim: "0,1,5" (iki sisteme de uygulanir) ya da
"ieee14=2,3;ieee39=0,1". Bu kipte D1, D4 ve D5'in beklenen-grup kapsami listeye daraltilir (rapora acikca yazilir); yasakli grup
(test/kalibrasyon) taramalari yine butun yasakli kumeyi kapsar. K2b turevleri bu kipte de butun gruplari tasir (daraltilmaz).
--profile: YALNIZ oz sinama (mini depo) icin sayi/olcek gecersiz kilma dosyasi; varsayilan degerler karttaki gercek degerlerdir.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
import traceback
import zipfile
from collections import Counter, OrderedDict
from pathlib import Path

TOOL_VERSION = "1.0"
TOK = re.compile(r'(?<![A-Za-z0-9])g(\d{1,4})_')
GIDRE = re.compile(r'"group_id"\s*:\s*(\d+)')
KEYGRP = re.compile(r'^g(\d+)_')
HEX64 = re.compile(r'^[0-9a-fA-F]{64}$')
TV = ('train', 'val')
KIND_NAME = {'tv': 'egitim_dogrulama', 'cal': 'kalibrasyon'}
KIND_ALLOWED = {'tv': ('train', 'val'), 'cal': ('cal',)}
# kimlik taramasi icin yasakli bolmeler: egitim_dogrulama zip'i test+kal, kalibrasyon zip'i yalniz test
KIND_FORBID = {'tv': ('test', 'cal'), 'cal': ('test',)}
SYSTEMS = ('ieee14', 'ieee39')
GRP_DICT_ALLOWED = ('group_splits', 'group_band', 'points_per_group')
FORBID_KEYS_K4 = ('group_id', 'op_id', 'parent_id', 'split') + GRP_DICT_ALLOWED
X_BASENAMES = ('features_primary.npz', 'join_table.npz', 'strata_ids.npz', 'attack_log.jsonl', 'records_index.jsonl',
               't13b_repro_records.npz')

DEFAULT_P = {
    'n_groups': 120,
    'split_counts': {'train': 72, 'val': 18, 'cal': 12, 'test': 18},
    'release_total': {'ieee14': 847, 'ieee39': 1092},
    # sinif sayilari (kart par. 3a)
    'x_ieee14': 7,
    'x_ieee39_stale_other': 11,   # ieee39_static_a_1e2ab319: 120 grup + 11 diger
    'x_ieee39_other': 106,
    'points_per_group': 30,
    'g1_labels_per_group': 25,
    'points_per_run': 1800,
    'labels_per_run': 1550,
    'n1_per_run': 50,
    'sys_points': 3600,
    'sys_labels': 3100,
    's4_rows': {'ieee39': [4641, 4637]},   # ieee14: anahtar kumesi labels ile ayni (sayim labels'tan)
    'constants_keys': {'ieee14': 50, 'ieee39': 56},
    'map_prefixes': {'runs/full_v1/split_assignment.json': 'd7838a87',
                     'on_kayit/split_assignment_ext.json': 'a3b6fd0d',
                     'on_kayit/split_assignment_ieee39.json': '6c414cea',
                     'on_kayit/split_assignment_ieee39_ext.json': '0b7340f8'},
    'graph_static_arrays': ['edge_attr', 'edge_attr_names', 'edge_index', 'gen_bus', 'line_idx', 'node_attr',
                            'node_attr_names', 'ref_bus', 'zi_buses', 'zi_channels'],
}

RELEASE_LIST = {'ieee14': 'release_sha256_ieee14_v2.json', 'ieee39': 'release_sha256_ieee39_v1.json'}
RESTRICTED_ZIPS = {'ieee14': ['ieee14_v2.zip'], 'ieee39': ['ieee39_v1_core.zip', 'ieee39_v1_static_b.zip']}
YEREL_ZIP = 'yerel_ekler.zip'
# kart v0.4.1 par. 8.3 (denetcinin kendi siniflandirmasi). '*' bir yol parcasi icinde kalir, '**' her derinlik.
Y_PATTERNS = ['runs/*.log', 'runs/*_konsol.log', 'runs/labelval39_dry_K*.json', 'runs/ieee14_baseline_v1/oof_t*.npz',
              'runs/ieee39_baseline_v1/**', 'runs/*_smoke_*/**', 'runs/*codetest*/**', 'runs/m1b_dry_*/**', 'runs/m1b_codetest/**',
              'runs/ieee39_graph_v1_88d748d4_g6/**', 'runs/gate_betikleri/**']
XR_PATTERNS = ['data_release/ieee14_v2.zip', 'data_release/ieee39_v1_core.zip', 'data_release/ieee39_v1_static_b.zip']
XS_PATTERNS = ['data_release/ieee14_static_v1.zip', 'data_release/ieee14_static_v1.zip.sha256', 'runs/drive_paket_v1/**']
CARD_FILE = {'ieee14': 'VERI_KARTI_IEEE14.md', 'ieee39': 'VERI_KARTI_IEEE39.md'}

G_PATTERNS = {
    'ieee14': [('runs/static_a_0411896d', 'records', 'npz'), ('runs/static_b_0411896d', 'records', 'npz'),
               ('runs/static_b_0411896d', 'attack_log', 'jsonl'), ('runs/ieee14_graph_v1', 'graph_records_sa', 'npz'),
               ('runs/ieee14_graph_v1', 'graph_records_sb', 'npz'), ('runs/ieee14_localization_v1', 'labels_loc_sa', 'npz'),
               ('runs/ieee14_localization_v1', 'labels_loc_sb', 'npz')],
    'ieee39': [('runs/ieee39_static_a_88d748d4', 'records', 'npz'), ('runs/ieee39_static_b_88d748d4', 'records', 'npz'),
               ('runs/ieee39_static_b_88d748d4', 'attack_log', 'jsonl'), ('runs/ieee39_graph_v1_88d748d4', 'graph_records_sa', 'npz'),
               ('runs/ieee39_graph_v1_88d748d4', 'graph_records_sb', 'npz'), ('runs/ieee39_localization_v1', 'labels_loc_sa', 'npz'),
               ('runs/ieee39_localization_v1', 'labels_loc_sb', 'npz')],
}
RUNS = {  # (kosu dizini, bolme haritasi yolu, kaynak)
    'ieee14': [('runs/full_v1', 'runs/full_v1/split_assignment.json', 'git'),
               ('runs/full_v1_ext_1342feda', 'on_kayit/split_assignment_ext.json', 'git')],
    'ieee39': [('runs/ieee39_full_v1', 'on_kayit/split_assignment_ieee39.json', 'release'),
               ('runs/ieee39_full_v1_ext_297bb456', 'on_kayit/split_assignment_ieee39_ext.json', 'release')],
}
K2_FILES = ('labels.json', 'points.json', 's4_cct.jsonl')
K2B_FILE = 'split_assignment.json'
K4_PATHS = {
    'ieee14': [('runs/ieee14_graph_v1/graph_static.npz', 'git'), ('runs/ieee14_graph_v1/channel_map.json', 'git'),
               ('runs/ieee14_graph_v1/graph_schema_1.0.json', 'git'), ('runs/ieee14_graph_v1/norm_train.json', 'git'),
               ('runs/ieee14_localization_v1/schema.json', 'git'), ('runs/static_a_0411896d/constants.json', 'git'),
               ('runs/static_b_0411896d/constants.json', 'git'), ('feature_schema.json', 'git'),
               ('feature_schema_1.3.0.json', 'git')],
    'ieee39': [('runs/ieee39_graph_v1_88d748d4/graph_static.npz', 'release'),
               ('runs/ieee39_graph_v1_88d748d4/channel_map.json', 'release'),
               ('runs/ieee39_graph_v1_88d748d4/graph_schema_1.0.json', 'release'),
               ('runs/ieee39_graph_v1_88d748d4/norm_train.json', 'release'),
               ('runs/ieee39_localization_v1/schema.json', 'release'),
               ('runs/ieee39_static_a_88d748d4/constants.json', 'release'),
               ('runs/ieee39_static_b_88d748d4/constants.json', 'release'),
               ('feature_schema_ieee39.json', 'git'), ('feature_schema_ieee39_1.3.0.json', 'git')],
}
S4PLAN = 's4_plan.json'
LOCK_FILES = {'ieee14': 'on_kayit/analiz_kumesi_kilidi_ieee14.json', 'ieee39': 'on_kayit/analiz_kumesi_kilidi_ieee39.json'}


# --------------------------------------------------------------------------------------------------------------------
# yardimcilar
def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p) -> str:
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 22), b''):
            h.update(blk)
    return h.hexdigest()


def jload(b):
    """JSON okur; yinelenen anahtar ValueError verir."""
    def hook(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise ValueError('yinelenen anahtar')
            d[k] = v
        return d
    return json.loads(b.decode('utf-8') if isinstance(b, (bytes, bytearray)) else b, object_pairs_hook=hook)


def canon(x) -> str:
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def deriv_rel(path: str, kind: str) -> str:
    base, ext = os.path.splitext(path)
    return f"{base}.{KIND_NAME[kind]}{ext}"


def group_of(ident):
    if not isinstance(ident, str):
        return None
    m = KEYGRP.match(ident)
    return int(m.group(1)) if m else None


def lock_walk_paths(obj, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and ('/' in k or k.endswith(('.json', '.npz', '.jsonl', '.md', '.py', '.txt'))):
                out.add(k)
            lock_walk_paths(v, out)
    elif isinstance(obj, list):
        for v in obj:
            lock_walk_paths(v, out)
    elif isinstance(obj, str) and '/' in obj and len(obj) < 300 and ' ' not in obj:
        out.add(obj)


def lock_find(obj, key):
    """Kilit JSON'unda `key` anahtarinin (yol) tam SHA degerini bulur (ic ice olabilir)."""
    if isinstance(obj, dict):
        if key in obj and isinstance(obj[key], str) and HEX64.match(obj[key]):
            return obj[key].lower()
        for v in obj.values():
            r = lock_find(v, key)
            if r:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = lock_find(v, key)
            if r:
                return r
    return None


class Report:
    def __init__(self):
        self.checks = OrderedDict()
        self.skipped_parts = []

    def check(self, cid, title):
        self.checks[cid] = {'title': title, 'status': None, 'reason': '', 'subchecks': [], 'counts': {}}

    def sub(self, cid, sid, status, reason='', counts=None, examples=None):
        assert status in ('PASS', 'FAIL', 'SKIP')
        s = {'id': sid, 'status': status, 'reason': reason}
        if counts:
            s['counts'] = counts
        if examples:
            s['examples'] = examples[:20]
        self.checks[cid]['subchecks'].append(s)
        if status == 'SKIP':
            self.skipped_parts.append(f"{cid}.{sid}: {reason}")

    def finalize(self):
        for cid, c in self.checks.items():
            st = [s['status'] for s in c['subchecks']]
            if 'FAIL' in st:
                c['status'] = 'FAIL'
                c['reason'] = '; '.join(f"{s['id']}: {s['reason']}" for s in c['subchecks'] if s['status'] == 'FAIL')[:1500]
            elif st and all(x == 'SKIP' for x in st):
                c['status'] = 'SKIP'
                c['reason'] = '; '.join(s['reason'] for s in c['subchecks'])[:800]
            elif not st:
                c['status'] = c['status'] or 'SKIP'
            else:
                c['status'] = 'PASS'
                c['reason'] = f"{sum(1 for x in st if x == 'PASS')}/{len(st)} alt kontrol gecti" + (
                    f" ({sum(1 for x in st if x == 'SKIP')} atlandi)" if 'SKIP' in st else '')


class Ctx:
    def __init__(self, pkg, commit, repo, P, partial):
        self.pkg = Path(pkg)
        self.commit_arg = commit
        self.repo = Path(repo)
        self.P = P
        self.partial = partial          # None ya da {sys: set(group)}
        self.rep = Report()
        self.commit = None
        self.rel = {}                   # sys -> {path: sha}
        self.split = {}                 # sys -> {group: split}
        self.band = {}
        self.map_items = {}             # (sys, run) -> list(items)
        self.map_bytes = {}
        self.table = {s: [] for s in SYSTEMS}
        self.git_sha = {}               # path -> sha (git show C:path)
        self.git_cache = {}
        self.archives = {}              # (sys, kind) -> ArchiveInfo | None
        self.access = Counter()
        self.notes = []
        self.parents = {}
        self.accesslog = []
        self._seen_log = set()
        self.path_split = {}

    # --- kaynaklar
    def log(self, path, role, split=None, sha=None, kaynak=None):
        key = (path, role, kaynak)
        if key in self._seen_log:
            return
        self._seen_log.add(key)
        rec = {'yol': path, 'rol': role, 'bolme': split, 'sha': sha, 'ajan': 'audit_drive_paket'}
        if kaynak:
            rec['kaynak'] = kaynak
        self.accesslog.append(rec)

    def git_show(self, path, role='hash'):
        if path in self.git_cache:
            b = self.git_cache[path]
            if b is not None:
                self.log(path, role, self.path_split.get(path), sha256_bytes(b), 'git:' + str(self.commit)[:12])
            return b
        try:
            r = subprocess.run(['git', '-c', 'safe.directory=*', '-C', str(self.repo), 'show', f'{self.commit}:{path}'],
                               capture_output=True)
            b = r.stdout if r.returncode == 0 else None
        except Exception:
            b = None
        self.git_cache[path] = b
        if b is not None:
            self.git_sha[path] = sha256_bytes(b)
            self.log(path, role, self.path_split.get(path), self.git_sha[path], 'git:' + str(self.commit)[:12])
        return b

    def disk(self, path, role='read', split=None):
        p = self.repo / path
        if not p.is_file():
            return None
        b = p.read_bytes()
        self.log(path, role, split if split is not None else self.path_split.get(path), sha256_bytes(b))
        return b

    def read_pkg(self, rel):
        p = self.pkg / rel
        if not p.is_file():
            return None
        b = p.read_bytes()
        self.log(rel, 'read', None, sha256_bytes(b))
        return b

    def in_scope(self, sysn, g):
        return self.partial is None or g in self.partial.get(sysn, set())

    def splits_of(self, sysn, names):
        return {g for g, s in self.split[sysn].items() if s in names}


# --------------------------------------------------------------------------------------------------------------------
# kaynak tablosu (kart par. 3a'dan bagimsiz kurulum)
def classify(sysn, path):
    """-> (sinif, grup|None, etiket). Tabloda adi/deseni olmayan her kaynak X'tir (fail-closed)."""
    for (d, pre, ext) in G_PATTERNS[sysn]:
        m = re.fullmatch(re.escape(f"{d}/{pre}_g") + r"(\d+)" + re.escape('.' + ext), path)
        if m:
            return 'G', int(m.group(1)), f"{d}/{pre}"
    for (run, mp, org) in RUNS[sysn]:
        for f in K2_FILES:
            if path == f"{run}/{f}":
                return 'K2', None, f"{run}/{f}"
        if path == f"{run}/{K2B_FILE}":
            return 'K2b', None, path
    for (p, org) in K4_PATHS[sysn]:
        if path == p:
            return 'K4', None, p
    if sysn == 'ieee39' and path.startswith('runs/ieee39_static_a_1e2ab319/'):
        return 'X', None, 'stale'
    return 'X', None, 'other'


def build_table(ctx):
    P = ctx.P
    for sysn in SYSTEMS:
        seen = set()
        for path, sha in ctx.rel[sysn].items():
            cls, g, tag = classify(sysn, path)
            ctx.table[sysn].append({'path': path, 'cls': cls, 'group': g, 'tag': tag, 'origin': 'release', 'sha': sha.lower()})
            seen.add(path)
            if cls == 'G':
                ctx.path_split[path] = ctx.split[sysn].get(g)
            elif cls in ('K2', 'K2b'):
                ctx.path_split[path] = 'mixed'
        # git kaynakli adi gecenler (K2/K2b/K4); IEEE39 K4'unun release olanlari zaten listede
        named = []
        for (run, mp, org) in RUNS[sysn]:
            if org == 'git':
                for f in K2_FILES:
                    named.append((f"{run}/{f}", 'K2'))
                named.append((f"{run}/{K2B_FILE}", 'K2b'))
        for (p, org) in K4_PATHS[sysn]:
            if org == 'git':
                named.append((p, 'K4'))
        for p, cls in named:
            if p in seen:
                continue
            ctx.table[sysn].append({'path': p, 'cls': cls, 'group': None, 'tag': p, 'origin': 'git', 'sha': None})
            if cls in ('K2', 'K2b'):
                ctx.path_split[p] = 'mixed'


# --------------------------------------------------------------------------------------------------------------------
# D0
def d0(ctx):
    rep, P = ctx.rep, ctx.P
    rep.check('D0', 'Girdi butunlugu')
    # D0.a bolme dosyalari
    lockjs = {}
    for sysn in SYSTEMS:
        b = ctx.disk(LOCK_FILES[sysn])
        try:
            lockjs[sysn] = json.loads(b.decode('utf-8')) if b is not None else None
        except Exception:
            lockjs[sysn] = None
    frozen_txt = (ctx.disk('verify_locks.py') or b'').decode('utf-8', errors='replace')
    frozen = dict(re.findall(r"'((?:on_kayit|runs)/[^']+split_assignment[^']*\.json)'\s*:\s*'([0-9a-f]{8,64})'", frozen_txt))
    rows, bad = [], []
    maps = [('ieee14', 'runs/full_v1/split_assignment.json'), ('ieee14', 'on_kayit/split_assignment_ext.json'),
            ('ieee39', 'on_kayit/split_assignment_ieee39.json'), ('ieee39', 'on_kayit/split_assignment_ieee39_ext.json')]
    for sysn, p in maps:
        d = ctx.disk(p, 'hash', 'map')
        gb = ctx.git_show(p)
        ds = sha256_bytes(d) if d is not None else None
        gs = sha256_bytes(gb) if gb is not None else None
        lk = lock_find(lockjs[sysn], p) if lockjs.get(sysn) else None
        pref = P['map_prefixes'].get(p)
        fr = frozen.get(p)
        ok = ds is not None and ds == gs == lk and (pref is None or ds.startswith(pref)) and (fr is None or ds.startswith(fr))
        if lk is None:
            ok = False
        rows.append({'path': p, 'system': sysn, 'disk': ds, 'git_C': gs, 'kilit': lk, 'verify_locks_FROZEN': fr, 'karti_oneki': pref, 'ok': ok})
        if not ok:
            bad.append(p)
        ctx.access['hash'] += 1
    # kosu dizinindeki kopyalar bolme haritasina bayt esit mi
    for sysn in SYSTEMS:
        for (run, mp, org) in RUNS[sysn]:
            cp = f"{run}/{K2B_FILE}"
            a = ctx.git_show(cp) if org == 'git' else ctx.disk(cp, 'hash', 'mixed')
            b = ctx.git_show(mp)
            if a is None or b is None or a != b:
                bad.append(cp + ' (bolme haritasiyla esit degil ya da yok)')
    rep.sub('D0', 'bolme_dosyalari_SHA', 'FAIL' if bad else 'PASS',
            f"{len(bad)} sorun" if bad else 'dort bolme dosyasi: disk = git(C) = kilit = FROZEN = kartin onekleri; kosu kopyalari bayt esit',
            {'dosyalar': len(maps)}, rows if bad else rows)
    # D0.b release listelerinin diskte yeniden hesabi
    t0 = time.time()
    tot = {}
    for sysn in SYSTEMS:
        miss, mism, ok = [], [], 0
        for p, sh in ctx.rel[sysn].items():
            fp = ctx.repo / p
            if not fp.is_file():
                miss.append(p)
                continue
            h = sha256_file(fp)
            ctx.access['hash'] += 1
            ctx.log(p, 'hash', ctx.path_split.get(p), h)
            if h != sh.lower():
                mism.append(p)
            else:
                ok += 1
        tot[sysn] = {'liste': len(ctx.rel[sysn]), 'eslesen': ok, 'eksik': len(miss), 'sha_farkli': len(mism)}
        st = 'PASS' if not miss and not mism else 'FAIL'
        rep.sub('D0', f'release_SHA_{sysn}', st,
                f"{ok}/{len(ctx.rel[sysn])} eslesti" + (f"; eksik {len(miss)}, farkli {len(mism)}" if st == 'FAIL' else ''),
                tot[sysn], [{'path': x, 'sorun': 'yok'} for x in miss[:10]] + [{'path': x, 'sorun': 'sha farkli'} for x in mism[:10]])
    ctx.notes.append(f"release yeniden hash suresi {time.time() - t0:.1f} s")
    # D0.c commit ve temiz agac
    try:
        r = subprocess.run(['git', '-c', 'safe.directory=*', '-C', str(ctx.repo), 'rev-parse', '--verify', ctx.commit_arg + '^{commit}'],
                           capture_output=True, text=True)
        full = r.stdout.strip() if r.returncode == 0 else None
        h = subprocess.run(['git', '-c', 'safe.directory=*', '-C', str(ctx.repo), 'rev-parse', 'HEAD'], capture_output=True, text=True)
        head = h.stdout.strip() if h.returncode == 0 else None
    except Exception:
        full, head = None, None
    ctx.commit = full
    if not full:
        rep.sub('D0', 'git_commit', 'FAIL', f"commit {ctx.commit_arg!r} cozulmedi")
        ctx.commit = ctx.commit_arg
    gpaths = sorted({e['path'] for s in SYSTEMS for e in ctx.table[s] if e['origin'] == 'git'} |
                    {p for _, p in maps} | {f"{run}/{S4PLAN}" for (run, mp, org) in RUNS['ieee14']})
    st = subprocess.run(['git', '-c', 'safe.directory=*', '-C', str(ctx.repo), 'status', '--porcelain', '--untracked-files=all', '--'] + gpaths,
                        capture_output=True, text=True)
    dirty = [l[3:] for l in st.stdout.splitlines()] if st.returncode == 0 else ['git status calismadi']
    rep.sub('D0', 'git_temiz_agac', 'FAIL' if dirty else 'PASS',
            (f"{len(dirty)} yol kirli" if dirty else f"paket kapsamindaki {len(gpaths)} yolda agac temiz") +
            f"; C={ctx.commit}; HEAD{'=' if head == ctx.commit else '!='}C",
            {'kapsam_yol': len(gpaths), 'kirli': len(dirty), 'commit': ctx.commit, 'head': head}, [{'path': x} for x in dirty])
    # D0.d git kaynakli dosyalarin SHA'si git show C:yol icerigiyle
    gl, gbad = [], []
    for p in gpaths:
        b = ctx.git_show(p)
        if b is None:
            gbad.append({'path': p, 'sorun': "git show basarisiz"})
            continue
        d = ctx.disk(p, 'hash')
        gl.append({'path': p, 'sha256': sha256_bytes(b)})
        if d is not None and sha256_bytes(d) != sha256_bytes(b):
            gbad.append({'path': p, 'sorun': 'disk != git(C)'})
    rep.sub('D0', 'git_dosya_SHA', 'FAIL' if gbad else 'PASS',
            f"{len(gl)} dosyanin SHA'si git show icerigiyle hesaplandi" + (f"; {len(gbad)} sorun" if gbad else '; disk ile ayni'),
            {'dosya': len(gl)}, gbad)
    ctx.git_file_list = gl
    # kod/denetim kaydi icin K4 git SHA'lari ctx.git_sha'da


def load_release_and_maps(ctx):
    for sysn in SYSTEMS:
        b = ctx.disk(RELEASE_LIST[sysn])
        if b is None:
            raise RuntimeError(f"release listesi yok: {RELEASE_LIST[sysn]}")
        ctx.rel[sysn] = json.loads(b.decode('utf-8'))
    ctx.commit = None


def load_maps(ctx):
    for sysn in SYSTEMS:
        sp, bd = {}, {}
        for (run, mp, org) in RUNS[sysn]:
            b = ctx.git_show(mp) or ctx.disk(mp)
            items = jload(b)
            ctx.map_items[(sysn, run)] = items
            for it in items:
                sp[int(it['group_id'])] = it['split']
                bd[int(it['group_id'])] = it['band']
        ctx.split[sysn] = sp
        ctx.band[sysn] = bd


# --------------------------------------------------------------------------------------------------------------------
# arsiv okuma (tek gecis: sha + belirtec taramasi)
def npy_dtype(zf, member):
    import numpy as np
    with zf.open(member) as f:
        ver = np.lib.format.read_magic(f)
        if ver == (1, 0):
            sh, fo, dt = np.lib.format.read_array_header_1_0(f)
        elif ver == (2, 0):
            sh, fo, dt = np.lib.format.read_array_header_2_0(f)
        else:
            sh, fo, dt = np.lib.format._read_array_header(f, ver)
    return dt


def scan_npz(data):
    """-> (belirtec gruplari, group_id gruplari, hata). Yalniz dizgi dizileri okunur."""
    import numpy as np
    toks, gids, err = set(), set(), None
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
        z = None
        for n in zf.namelist():
            if not n.endswith('.npy'):
                continue
            dt = npy_dtype(zf, n)
            if dt.hasobject:
                err = f"nesne dizisi (allow_pickle=False ile okunamaz): {n}"
                continue
            if dt.kind in 'US':
                if z is None:
                    z = np.load(io.BytesIO(data), allow_pickle=False)
                arr = z[n[:-4]]
                txt = '\n'.join(map(str, arr.astype(str).ravel().tolist()))
                toks |= {int(x) for x in TOK.findall(txt)}
                gids |= {int(x) for x in GIDRE.findall(txt)}
    except Exception as e:  # noqa
        err = f"npz okunamadi: {type(e).__name__}"
    return toks, gids, err


class ArchiveInfo:
    def __init__(self, path, root):
        self.path, self.root = path, root
        self.members = OrderedDict()      # ad -> dict
        self.dirs = []
        self.dupes = []
        self.bad = None


def read_archive(path: Path, root: str):
    ai = ArchiveInfo(path, root)
    try:
        zf = zipfile.ZipFile(path)
    except Exception as e:
        ai.bad = f"zip acilamadi: {type(e).__name__}"
        return ai
    names = [i.filename for i in zf.infolist()]
    cnt = Counter(names)
    ai.dupes = [n for n, c in cnt.items() if c > 1]
    G_NAME = re.compile(r'_g\d+\.(npz|jsonl)$')
    for info in zf.infolist():
        n = info.filename
        if n.endswith('/'):
            ai.dirs.append(n)
            continue
        try:
            with zf.open(info) as f:
                data = f.read()
        except Exception as e:
            ai.members[n] = {'sha': None, 'size': info.file_size, 'error': f"okunamadi: {type(e).__name__}", 'data': None,
                             'toks': set(), 'gids': set()}
            continue
        d = {'sha': sha256_bytes(data), 'size': len(data), 'error': None, 'data': None, 'toks': set(), 'gids': set()}
        if n.lower().endswith('.npz'):
            t, g, err = scan_npz(data)
            d['toks'], d['gids'], d['error'] = t, g, err
        else:
            txt = data.decode('utf-8', errors='replace')
            d['toks'] = {int(x) for x in TOK.findall(txt)}
            d['gids'] = {int(x) for x in GIDRE.findall(txt)}
        if not G_NAME.search(n) and len(data) <= 512 * 1024 * 1024:
            d['data'] = data
        ai.members[n] = d
    return ai


def rel_of(ai: ArchiveInfo, name):
    pre = ai.root + '/'
    return name[len(pre):] if name.startswith(pre) else None


def get_archives(ctx):
    for sysn in SYSTEMS:
        for kind in ('tv', 'cal'):
            root = f"{sysn}_{KIND_NAME[kind]}"
            p = ctx.pkg / 'veri' / f"{root}.zip"
            ai = read_archive(p, root) if p.is_file() else None
            ctx.archives[(sysn, kind)] = ai
            if ai is not None and not ai.bad:
                for name, m in ai.members.items():
                    gm = re.search(r'_g(\d+)\.(npz|jsonl)$', name)
                    sp_ = ctx.split[sysn].get(int(gm.group(1))) if gm else None
                    ctx.log(f"veri/{root}.zip!{name}", 'read', sp_, m['sha'])


def expected_members(ctx, sysn, kind):
    out = {}
    allowed = KIND_ALLOWED[kind]
    for e in ctx.table[sysn]:
        c = e['cls']
        if c == 'G':
            if ctx.split[sysn].get(e['group']) in allowed and ctx.in_scope(sysn, e['group']):
                out[e['path']] = e
        elif c == 'K4':
            out[e['path']] = e
        elif c in ('K2', 'K2b'):
            out[deriv_rel(e['path'], kind)] = e
    return out


# --------------------------------------------------------------------------------------------------------------------
# D1
def d1(ctx):
    rep, P = ctx.rep, ctx.P
    rep.check('D1', 'Kapsam')
    N = P['n_groups']
    # tablo toplamlari ve sinif sayilari
    for sysn in SYSTEMS:
        cls = Counter()
        tags = Counter()
        for e in ctx.table[sysn]:
            if e['origin'] == 'release':
                cls[e['cls']] += 1
                if e['cls'] == 'X':
                    tags[e['tag']] += 1
        tot = len(ctx.rel[sysn])
        exp_total = P['release_total'][sysn]
        if sysn == 'ieee14':
            exp = {'G': 7 * N, 'X': P['x_ieee14']}
        else:
            exp = {'G': 7 * N, 'K2': 6, 'K2b': 2, 'K4': 7, 'X': (N + P['x_ieee39_stale_other']) + P['x_ieee39_other']}
        got = dict(cls)
        bad = []
        if tot != exp_total:
            bad.append(f"toplam {tot} != {exp_total}")
        for k, v in exp.items():
            if got.get(k, 0) != v:
                bad.append(f"{k}: {got.get(k, 0)} != {v}")
        for k in got:
            if k not in exp:
                bad.append(f"beklenmeyen sinif {k}={got[k]}")
        if sysn == 'ieee39':
            if tags.get('stale', 0) != N + P['x_ieee39_stale_other']:
                bad.append(f"X stale {tags.get('stale', 0)} != {N + P['x_ieee39_stale_other']}")
            if tags.get('other', 0) != P['x_ieee39_other']:
                bad.append(f"X diger {tags.get('other', 0)} != {P['x_ieee39_other']}")
        # her G deseni 0..N-1 grubu tam bir kez
        gp = {}
        for e in ctx.table[sysn]:
            if e['cls'] == 'G':
                gp.setdefault(e['tag'], []).append(e['group'])
        for tag, gs in gp.items():
            if sorted(gs) != list(range(N)):
                bad.append(f"{tag}: grup kumesi 0..{N - 1} degil ({len(gs)} dosya)")
        if len(gp) != 7:
            bad.append(f"G desen sayisi {len(gp)} != 7")
        rep.sub('D1', f'tablo_{sysn}', 'FAIL' if bad else 'PASS',
                '; '.join(bad) if bad else f"toplam {tot}; siniflar {got}", {'toplam': tot, 'siniflar': got})
    # git kaynakli adi gecenler sayisi
    # arsivlerin yerinde olmasi
    allx_paths = {e['path'] for s in SYSTEMS for e in ctx.table[s] if e['cls'] == 'X'}
    allx_sha = x_only_shas(ctx)
    missing_arch = [f"{s}_{KIND_NAME[k]}" for (s, k), a in ctx.archives.items() if a is None or a.bad]
    rep.sub('D1', 'arsivler_mevcut', 'FAIL' if missing_arch else 'PASS',
            f"eksik/acilamayan arsiv: {missing_arch}" if missing_arch else 'dort ekip arsivi acildi', {'arsiv': 4 - len(missing_arch)})
    miss_all, extra_all, counts = [], [], {}
    xhits = []
    for (sysn, kind), ai in ctx.archives.items():
        if ai is None or ai.bad:
            continue
        exp = expected_members(ctx, sysn, kind)
        have = {}
        for n in ai.members:
            r = rel_of(ai, n)
            have[r if r is not None else n] = n
        missing = sorted(set(exp) - set(have))
        extra = sorted(set(have) - set(exp))
        counts[f"{sysn}_{KIND_NAME[kind]}"] = {'beklenen': len(exp), 'bulunan': len(have), 'eksik': len(missing), 'fazla': len(extra)}
        for m in missing[:10]:
            miss_all.append({'arsiv': f"{sysn}_{KIND_NAME[kind]}", 'path': m})
        for m in extra[:10]:
            extra_all.append({'arsiv': f"{sysn}_{KIND_NAME[kind]}", 'path': m})
        for r, n in have.items():
            if r in allx_paths or os.path.basename(r) in X_BASENAMES or '1e2ab319' in r or (ai.members[n]['sha'] in allx_sha):
                xhits.append({'arsiv': f"{sysn}_{KIND_NAME[kind]}", 'path': r})
    nmiss = sum(c['eksik'] for c in counts.values())
    nextra = sum(c['fazla'] for c in counts.values())
    rep.sub('D1', 'dosya_yerinde', 'FAIL' if nmiss else ('PASS' if counts else 'SKIP'),
            f"eksik {nmiss}" if nmiss else ('beklenen her dosya arsivinde' if counts else 'acilan arsiv yok'), counts, miss_all)
    rep.sub('D1', 'tablodan_turemeyen_dosya_yok', 'FAIL' if nextra else 'PASS',
            f"tablodan turemeyen {nextra} dosya" if nextra else 'fazla dosya yok', {'fazla': nextra}, extra_all)
    rep.sub('D1', 'X_ekip_arsivinde_yok', 'FAIL' if xhits else 'PASS',
            f"{len(xhits)} X dosyasi ekip arsivinde" if xhits else 'X sinifi (yol, ad ve icerik SHA) hicbir ekip arsivinde yok',
            {'X_dosya': len(allx_paths), 'isabet': len(xhits)}, xhits)


# --------------------------------------------------------------------------------------------------------------------
# D2
def x_only_shas(ctx):
    x = {e['sha'] for s in SYSTEMS for e in ctx.table[s] if e['cls'] == 'X' and e['sha']}
    nonx = {e['sha'] for s in SYSTEMS for e in ctx.table[s] if e['cls'] != 'X' and e['sha']}
    return x - nonx


def expected_sha(ctx, sysn, e):
    if e['origin'] == 'release':
        return e['sha']
    b = ctx.git_show(e['path'])
    return sha256_bytes(b) if b is not None else None


def d2(ctx):
    rep = ctx.rep
    rep.check('D2', 'Bayt esitligi (G ve K4 kopyalari)')
    any_arch = False
    for (sysn, kind), ai in ctx.archives.items():
        if ai is None or ai.bad:
            continue
        any_arch = True
        exp = expected_members(ctx, sysn, kind)
        bad, n = [], 0
        for r, e in exp.items():
            if e['cls'] not in ('G', 'K4'):
                continue
            n += 1
            mem = ai.members.get(f"{ai.root}/{r}")
            if mem is None:
                continue  # D1 raporlar
            es = expected_sha(ctx, sysn, e)
            if mem['sha'] is None or es is None or mem['sha'] != es:
                bad.append({'path': r, 'sorun': 'SHA farkli' if es else 'kaynak SHA yok'})
        rep.sub('D2', f"{sysn}_{KIND_NAME[kind]}", 'FAIL' if bad else 'PASS',
                f"{len(bad)}/{n} kopya kaynakla esit degil" if bad else f"{n} G/K4 kopyasi kaynakla bayt esit (SHA-256)",
                {'kopya': n, 'farkli': len(bad)}, bad)
    if not any_arch:
        rep.sub('D2', 'arsiv_yok', 'SKIP', 'hicbir ekip arsivi acilamadi')
    d2_sema(ctx)


def schema_sources(ctx):
    out = {}
    for sysn in SYSTEMS:
        for e in ctx.table[sysn]:
            if e['cls'] != 'K4':
                continue
            b = os.path.basename(e['path'])
            if b.startswith('feature_schema') or b in ('graph_schema_1.0.json', 'schema.json'):
                out.setdefault(expected_sha(ctx, sysn, e), []).append(e['path'])
    return out


def d2_sema(ctx):
    rep = ctx.rep
    sd = ctx.pkg / 'ajan' / 'sema'
    src = schema_sources(ctx)
    if not sd.is_dir():
        if ctx.partial is None:
            rep.sub('D2', 'ajan_sema', 'FAIL', 'ajan/sema/ yok (kart par. 2)')
        else:
            rep.sub('D2', 'ajan_sema', 'SKIP', 'ajan/sema/ yok (kismi kip)')
        return
    files = [f for f in sorted(sd.rglob('*')) if f.is_file()]
    bad, covered = [], set()
    for f in files:
        data = f.read_bytes()
        h = sha256_bytes(data)
        rel = f.relative_to(ctx.pkg).as_posix()
        ctx.log(rel, 'read', None, h)
        if h in src:
            covered.add(h)
        else:
            bad.append({'path': rel, 'sorun': 'icerik izin listesindeki hicbir K4 sema kaynagiyla bayt esit degil'})
    notcov = sorted(p for h, ps in src.items() if h not in covered for p in ps)
    if ctx.partial is None and not files:
        bad.append({'path': 'ajan/sema/', 'sorun': 'dosya yok'})
    rep.sub('D2', 'ajan_sema', 'FAIL' if bad else 'PASS',
            (f"{len(bad)} sema dosyasi kaynakla bayt esit degil" if bad else
             f"{len(files)} dosyanin hepsi izin listesindeki bir K4 sema kaynagiyla bayt esit (ad degil icerik esas)") +
            f"; kaynak semalardan kapsanmayan {len(notcov)}/{sum(len(v) for v in src.values())}",
            {'dosya': len(files), 'kapsanmayan_kaynak': len(notcov), 'kapsanmayan': notcov}, bad)


# --------------------------------------------------------------------------------------------------------------------
# D3 / D4 / D5(b): K2 ve K2b
def parse_k2(fname, b):
    """-> dict(rows=[(ident, group, unit, obj)], top_ok, err). unit: json icin kanonik dize, jsonl icin ham satir bayti."""
    out = {'rows': [], 'top_ok': True, 'err': None}
    try:
        if fname.endswith('s4_cct.jsonl'):
            lines = b.split(b'\n')
            if lines and lines[-1] == b'':
                lines.pop()
            for i, ln in enumerate(lines):
                try:
                    o = jload(ln)
                    ident = o.get('key') if isinstance(o, dict) else None
                except Exception:
                    o, ident = None, None
                out['rows'].append((ident if ident is not None else f"satir{i}", group_of(ident), ln, o))
        else:
            obj = jload(b)
            if fname.endswith('points.json'):
                if not isinstance(obj, dict) or list(obj.keys()) != ['points']:
                    out['top_ok'] = False
                for r in (obj.get('points', []) if isinstance(obj, dict) else []):
                    ident = r.get('op_id') if isinstance(r, dict) else None
                    out['rows'].append((ident if ident is not None else f"oge{len(out['rows'])}", group_of(ident), canon(r), r))
                out['obj'] = obj
            elif fname.endswith('labels.json'):
                if not isinstance(obj, dict):
                    out['top_ok'] = False
                else:
                    for k, v in obj.items():
                        out['rows'].append((k, group_of(k), canon([k, v]), v))
                out['obj'] = obj
            else:
                out['err'] = 'bilinmeyen K2 dosyasi'
    except Exception as e:  # noqa
        out['err'] = f"ayristirilamadi: {type(e).__name__}"
    return out


def get_source(ctx, sysn, path, origin, role='read', split=None):
    if origin == 'git':
        return ctx.git_show(path, role)
    return ctx.disk(path, role, split)


def is_n1(ident):
    return isinstance(ident, str) and re.search(r'_n\d+$', ident) is not None


def diagnose(exp, act, split_of_ident=None):
    """exp/act: [(ident, unit)] -> ozet (yalniz kimlik/konum/sayim)."""
    res = {'beklenen': len(exp), 'bulunan': len(act)}
    if exp == act:
        res['esit'] = True
        return res
    res['esit'] = False
    ei = Counter(i for i, _ in exp)
    ai = Counter(i for i, _ in act)
    eu = {}
    for i, u in exp:
        eu.setdefault(i, u)
    missing = [i for i in ei if i not in ai]
    extra = [i for i in ai if i not in ei]
    dup = [i for i, c in ai.items() if c > 1]
    changed = [i for i, u in act if i in eu and u != eu[i]]
    common_exp = [i for i in dict.fromkeys(i for i, _ in exp) if i in ai]
    seen_c, common_act = set(), []
    for i, _ in act:
        if i in ei and i not in seen_c:
            seen_c.add(i)
            common_act.append(i)
    order = common_exp != common_act      # fazla/eksik satir varken de kesisim uzerinde sira karsilastirmasi
    res.update({'eksik': len(missing), 'fazla': len(extra), 'yinelenen': len(dup), 'degeri_degisen': len(set(changed)), 'sira_degisti': order})
    ex = []
    pos = {}
    for k, (i, _) in enumerate(act):
        pos.setdefault(i, k)
    for i in missing[:5]:
        ex.append({'kimlik': i, 'sorun': 'eksik'})
    for i in extra[:5]:
        s = split_of_ident(i) if split_of_ident else None
        ex.append({'kimlik': i, 'konum': pos.get(i), 'sorun': 'fazla' + (f" (bolme={s})" if s else '')})
    for i in dup[:3]:
        ex.append({'kimlik': i, 'sorun': 'yinelenen'})
    for i in list(dict.fromkeys(changed))[:3]:
        ex.append({'kimlik': i, 'konum': pos.get(i), 'sorun': 'deger degisti'})
    if order:
        for k, (a, b) in enumerate(zip(common_exp, common_act)):
            if a != b:
                ex.append({'konum': k, 'kimlik': b, 'sorun': 'sira degisti (kesisim uzerinde)'})
                break
    res['ornekler'] = ex
    return res


def dumps_ser(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1)


def walk_ids(x, out):
    """Satirdaki butun kimlik izleri: ('tok', g), ('gid', g), ('split', s) [anahtar ve deger konumlari]."""
    if isinstance(x, dict):
        for k, v in x.items():
            if isinstance(k, str):
                for m in TOK.finditer(k):
                    out.append(('tok', int(m.group(1))))
            if k == 'group_id' and isinstance(v, int) and not isinstance(v, bool):
                out.append(('gid', v))
            if k == 'split' and isinstance(v, str):
                out.append(('split', v))
            walk_ids(v, out)
    elif isinstance(x, list):
        for v in x:
            walk_ids(v, out)
    elif isinstance(x, str):
        for m in TOK.finditer(x):
            out.append(('tok', int(m.group(1))))


def d345_k2(ctx):
    """D3 (suzme dogrulugu), D4 (sayim) ve D5(b) (kimlik alanlari) K2/K2b icin."""
    rep, P = ctx.rep, ctx.P
    rep.check('D3', 'Suzme dogrulugu')
    rep.check('D4', 'Sayim tutarliligi')
    rep.check('D5', 'Sizinti yok')
    ctx.d5b = {'ok_rows': 0, 'viol': []}
    parent_totals = {}
    for sysn in SYSTEMS:
        sp = ctx.split[sysn]
        runs_info = {}
        for (run, mp, org) in RUNS[sysn]:
            run_groups = {int(it['group_id']) for it in ctx.map_items[(sysn, run)]}
            rg_split = Counter(sp[g] for g in run_groups)
            # s4_plan n1_split (yalniz sayim)
            plan_b = get_source(ctx, sysn, f"{run}/{S4PLAN}", org, 'structural-check', 'counts')
            n1 = None
            if plan_b is not None:
                try:
                    n1 = json.loads(plan_b.decode('utf-8')).get('n1_split')
                    ctx.access['structural-check'] += 1
                except Exception:
                    n1 = None
            parsed = {}
            for f in K2_FILES:
                path = f"{run}/{f}"
                b = get_source(ctx, sysn, path, org, 'filter-parse', 'mixed')
                if b is None:
                    rep.sub('D3', f"ebeveyn_{path}", 'FAIL', 'ebeveyn okunamadi')
                    continue
                ctx.access['structural-check'] += 1
                # SHA: release ise liste, git ise disk
                ent = next((e for e in ctx.table[sysn] if e['path'] == path), None)
                if ent and ent['origin'] == 'release' and sha256_bytes(b) != ent['sha']:
                    rep.sub('D3', f"ebeveyn_sha_{path}", 'FAIL', 'ebeveyn SHA release listesiyle esit degil (D0)')
                p = parse_k2(f, b)
                parsed[f] = p
                bad = []
                if p['err']:
                    bad.append(p['err'])
                if not p['top_ok']:
                    bad.append('beklenmeyen ust duzey alan (fail-closed: dosya X olmali, kart yeniden gate)')
                foreign = [(i, g) for (i, g, u, o) in p['rows'] if g is None or g not in run_groups]
                if foreign:
                    bad.append(f"{len(foreign)} satir kosu gruplari disinda ya da kimliksiz")
                rep.sub('D3', f"ebeveyn_yapi_{path}", 'FAIL' if bad else 'PASS',
                        '; '.join(bad) if bad else f"{len(p['rows'])} satir ayristirildi", {'satir': len(p['rows'])},
                        [{'kimlik': i} for i, g in foreign[:10]])
            runs_info[run] = {'groups': run_groups, 'rg_split': rg_split, 'n1': n1, 'parsed': parsed, 'org': org}
            # D4 ebeveyn sayimlari (kartin bagimsiz beklenen sayilari)
            pp = parsed.get('points.json')
            lb = parsed.get('labels.json')
            s4 = parsed.get('s4_cct.jsonl')
            bad = []
            cnts = {}
            if pp:
                cnts['points'] = len(pp['rows'])
                if len(pp['rows']) != P['points_per_run']:
                    bad.append(f"points {len(pp['rows'])} != {P['points_per_run']}")
                if len(pp['rows']) != P['points_per_group'] * len(run_groups):
                    bad.append("points != ppg x grup")
            if lb:
                cnts['labels'] = len(lb['rows'])
                g1 = sum(1 for r in lb['rows'] if not is_n1(r[0]))
                n1c = sum(1 for r in lb['rows'] if is_n1(r[0]))
                cnts['labels_G1'] = g1
                cnts['labels_N1'] = n1c
                if len(lb['rows']) != P['labels_per_run']:
                    bad.append(f"labels {len(lb['rows'])} != {P['labels_per_run']}")
                if g1 != P['g1_labels_per_group'] * len(run_groups):
                    bad.append(f"labels G=1 {g1} != {P['g1_labels_per_group']} x {len(run_groups)}")
                if n1c != P['n1_per_run']:
                    bad.append(f"labels N-1 {n1c} != {P['n1_per_run']}")
                if n1 is not None:
                    for s in ('train', 'val', 'cal', 'test'):
                        c = sum(1 for r in lb['rows'] if is_n1(r[0]) and sp.get(r[1]) == s)
                        if c != n1.get(s):
                            bad.append(f"N-1 {s}: {c} != s4_plan.n1_split {n1.get(s)}")
                else:
                    bad.append('s4_plan.n1_split okunamadi')
            if s4:
                cnts['s4_cct'] = len(s4['rows'])
                idx = 0 if org == 'git' or run.endswith(('full_v1', 'ieee39_full_v1')) else 1
                if sysn == 'ieee39':
                    exp_s4 = P['s4_rows']['ieee39'][0 if run == RUNS['ieee39'][0][0] else 1]
                    if len(s4['rows']) != exp_s4:
                        bad.append(f"s4_cct {len(s4['rows'])} != {exp_s4}")
                elif lb and len(s4['rows']) != len(lb['rows']):
                    bad.append(f"s4_cct {len(s4['rows'])} != labels {len(lb['rows'])}")
                if lb:
                    ks = {i.split('|')[0] for i, g, u, o in s4['rows']}
                    if sysn == 'ieee14':
                        ks = {i for i, g, u, o in s4['rows']}
                    if ks != {r[0] for r in lb['rows']}:
                        bad.append('s4_cct anahtar (op_id) kumesi labels anahtar kumesine esit degil')
            rep.sub('D4', f"ebeveyn_sayim_{run}", 'FAIL' if bad else 'PASS',
                    '; '.join(bad) if bad else 'points/labels/s4_cct sayilari kartla tutuyor', cnts)
            parent_totals.setdefault(sysn, Counter())
            if pp:
                parent_totals[sysn]['points'] += len(pp['rows'])
            if lb:
                parent_totals[sysn]['labels'] += len(lb['rows'])
            ctx.parents[(sysn, run)] = runs_info[run]
        pt = parent_totals.get(sysn, Counter())
        ok = pt['points'] == P['sys_points'] and pt['labels'] == P['sys_labels']
        rep.sub('D4', f"sistem_toplam_{sysn}", 'PASS' if ok else 'FAIL',
                f"nokta {pt['points']}, DSA anahtari {pt['labels']}" + ('' if ok else f" (beklenen {P['sys_points']}/{P['sys_labels']})"),
                dict(pt))
        # grup sayilari (72/18/12/18)
        sc = Counter(ctx.split[sysn].values())
        exp = P['split_counts']
        okc = all(sc.get(k, 0) == v for k, v in exp.items()) and len(ctx.split[sysn]) == P['n_groups']
        rep.sub('D4', f"bolme_sayilari_{sysn}", 'PASS' if okc else 'FAIL', f"{dict(sc)}" + ('' if okc else f" beklenen {exp}"), dict(sc))
    # ----- turevler
    for sysn in SYSTEMS:
        sp = ctx.split[sysn]
        for kind in ('tv', 'cal'):
            ai = ctx.archives.get((sysn, kind))
            tag = f"{sysn}_{KIND_NAME[kind]}"
            if ai is None or ai.bad:
                rep.sub('D3', f"turev_{tag}", 'FAIL', 'arsiv yok/acilamadi')
                continue
            allowed = KIND_ALLOWED[kind]
            forbid_sp = KIND_FORBID[kind]
            for (run, mp, org) in RUNS[sysn]:
                info = ctx.parents.get((sysn, run))
                if not info:
                    continue
                run_groups = info['groups']
                # ---- K2
                for f in K2_FILES:
                    path = f"{run}/{f}"
                    par = info['parsed'].get(f)
                    if par is None or par['err']:
                        continue
                    mname = f"{ai.root}/{deriv_rel(path, kind)}"
                    mem = ai.members.get(mname)
                    if mem is None or mem['data'] is None:
                        rep.sub('D3', f"turev_{tag}_{path}", 'FAIL', 'turev arsivde yok')
                        rep.sub('D4', f"turev_{tag}_{path}", 'FAIL', 'turev arsivde yok')
                        continue
                    act = parse_k2(f, mem['data'])
                    scope_rows = [r for r in par['rows'] if r[1] is not None and ctx.in_scope(sysn, r[1])]
                    exp_rows = [r for r in scope_rows if sp.get(r[1]) in allowed]
                    test_n = sum(1 for r in scope_rows if sp.get(r[1]) == 'test')
                    other_n = sum(1 for r in scope_rows if sp.get(r[1]) not in allowed and sp.get(r[1]) != 'test')
                    bad = []
                    if act['err']:
                        bad.append(act['err'])
                    if not act['top_ok']:
                        bad.append('turev ust duzey alani beklenenden farkli')
                    d = diagnose([(r[0], r[2]) for r in exp_rows], [(r[0], r[2]) for r in act['rows']],
                                 lambda i: sp.get(group_of(i)))
                    if not d['esit']:
                        bad.append(f"satir kumesi/sirasi/degeri farkli: {({k: v for k, v in d.items() if k != 'ornekler'})}")
                    # test satir sayisi = |ebeveyn| - |iki turev| (yalniz tam kipte iki turev birlikte tutarli)
                    # serilestirme (JSON turevleri)
                    ser_ok = True
                    if f.endswith('.json') and not act['err']:
                        try:
                            txt = mem['data'].decode('utf-8')
                            ser = dumps_ser(jload(txt))
                            ser_ok = txt == ser or txt == ser + '\n'
                        except Exception:
                            ser_ok = False
                        if not ser_ok:
                            bad.append('serilestirme json.dumps(ensure_ascii=False, indent=1) ile ayni degil')
                    if f.endswith('.jsonl') and mem['data'] and not mem['data'].endswith(b'\n') and act['rows']:
                        bad.append('JSONL son satir sonu yok')
                    rep.sub('D3', f"turev_{tag}_{path}", 'FAIL' if bad else 'PASS',
                            '; '.join(bad) if bad else f"{len(exp_rows)} satir esit (sira dahil); test satiri {test_n} atlandi (yalniz sayim)",
                            {'beklenen_satir': len(exp_rows), 'turev_satir': len(act['rows']), 'ebeveyn_kapsam_satir': len(scope_rows),
                             'test_satiri': test_n, 'diger_bolme_satiri': other_n}, d.get('ornekler'))
                    info.setdefault('deriv_counts', {})[(kind, f)] = (len(act['rows']), len(exp_rows), test_n, other_n, len(scope_rows))
                    # ---- D4 sayim (karttan bagimsiz formul)
                    G = sorted(g for g in run_groups if sp[g] in allowed and ctx.in_scope(sysn, g))
                    ppg, g1pg = P['points_per_group'], P['g1_labels_per_group']
                    if f == 'points.json':
                        want = ppg * len(G)
                        what = f"{ppg} x {len(G)}"
                    elif f == 'labels.json':
                        n1c = sum(info['n1'].get(s, 0) for s in allowed) if (info['n1'] and ctx.partial is None) else \
                            sum(1 for r in scope_rows if is_n1(r[0]) and sp.get(r[1]) in allowed)
                        want = g1pg * len(G) + n1c
                        what = f"{g1pg} x {len(G)} + N-1 {n1c}"
                    else:
                        if sysn == 'ieee14':
                            want = None
                            what = 'IEEE14 s4_cct = labels anahtar kumesi (asagida)'
                        else:
                            want = sum(1 for r in scope_rows if sp.get(r[1]) in allowed)
                            what = 'ebeveyn bolme sayimi'
                    if want is not None:
                        ok = len(act['rows']) == want
                        rep.sub('D4', f"turev_sayim_{tag}_{path}", 'PASS' if ok else 'FAIL',
                                f"{len(act['rows'])} {'==' if ok else '!='} {want} ({what})", {'bulunan': len(act['rows']), 'beklenen': want})
                    # ---- D5(b) kimlik alanlari
                    viol = Counter()
                    vex = []
                    allowed_groups = {g for g in run_groups if sp[g] in allowed and ctx.in_scope(sysn, g)}
                    for pos, (ident, g, unit, obj) in enumerate(act['rows']):
                        ids = []
                        if obj is not None:
                            walk_ids(obj, ids)
                        ids_all = ids + ([('tok', g)] if g is not None else [])
                        if g is None:
                            viol['kimliksiz'] += 1
                            if len(vex) < 10:
                                vex.append({'dosya': path, 'konum': pos, 'sorun': 'kimlik cozulemedi'})
                            continue
                        if g not in allowed_groups:
                            viol[f"beklenmeyen_grup_{sp.get(g, '?')}"] += 1
                            if len(vex) < 10:
                                vex.append({'dosya': path, 'konum': pos, 'kimlik': ident, 'grup': g, 'bolme': sp.get(g), 'sorun': 'yasakli/beklenmeyen grup'})
                        for t, v in ids:
                            if t in ('tok', 'gid') and v != g:
                                viol['ic_ice_baska_grup'] += 1
                                if len(vex) < 10:
                                    vex.append({'dosya': path, 'konum': pos, 'kimlik': ident, 'bulunan_grup': v, 'bolme': sp.get(v), 'sorun': 'ic ice alanda baska grup kimligi'})
                            if t == 'split' and v != sp.get(g):
                                viol['split_uyumsuz'] += 1
                                if len(vex) < 10:
                                    vex.append({'dosya': path, 'konum': pos, 'kimlik': ident, 'sorun': 'split alani haritayla uyumsuz'})
                    if f == 'points.json':
                        # group_id = op_id'den cikan grup; parent_id ayni grupta (walk_ids zaten tarar); band alani
                        pass
                    ctx.d5b['ok_rows'] += len(act['rows']) - sum(viol.values())
                    st = 'FAIL' if viol else 'PASS'
                    rep.sub('D5', f"b_kimlik_{tag}_{path}", st,
                            (f"ihlal: {dict(viol)}" if viol else f"{len(act['rows'])} satirin butun kimlik alanlari beklenen bolmelerde"),
                            {'satir': len(act['rows'])}, vex)
                # ---- K2b
                path = f"{run}/{K2B_FILE}"
                mname = f"{ai.root}/{deriv_rel(path, kind)}"
                mem = ai.members.get(mname)
                if mem is None or mem['data'] is None:
                    rep.sub('D3', f"turev_{tag}_{path}", 'FAIL', 'K2b turevi arsivde yok')
                    continue
                items = ctx.map_items[(sysn, run)]
                keep_sp = ('train', 'val') if kind == 'tv' else ('train', 'val', 'cal')
                exp_items = []
                for it in items:
                    if it['split'] in keep_sp:
                        exp_items.append(it)
                    else:
                        exp_items.append({'group_id': it['group_id'], 'band': it['band'], 'split': it['split']})
                try:
                    act_items = jload(mem['data'])
                    perr = None
                except Exception as e:  # noqa
                    act_items, perr = [], f"ayristirilamadi: {type(e).__name__}"
                bad = [perr] if perr else []
                d = diagnose([(it['group_id'], canon(it)) for it in exp_items],
                             [((it.get('group_id') if isinstance(it, dict) else None), canon(it)) for it in act_items],
                             lambda i: sp.get(i))
                if not d['esit']:
                    bad.append(f"K2b ogeleri tasarimla ayni degil: {({k: v for k, v in d.items() if k != 'ornekler'})}")
                left = [it.get('group_id') for it in act_items
                        if isinstance(it, dict) and sp.get(it.get('group_id')) not in keep_sp and set(it.keys()) - {'group_id', 'band', 'split'}]
                if left:
                    bad.append(f"karartilmasi gereken {len(left)} grupta ek alan kaldi (alpha/lj vb.)")
                try:
                    txt = mem['data'].decode('utf-8')
                    ser = dumps_ser(act_items)
                    if not (txt == ser or txt == ser + '\n'):
                        bad.append('K2b serilestirme indent=1 ile ayni degil')
                except Exception:
                    pass
                rep.sub('D3', f"turev_{tag}_{path}", 'FAIL' if bad else 'PASS',
                        '; '.join(bad) if bad else f"{len(items)} oge: {'/'.join(keep_sp)} aynen, digerleri yalniz group_id/band/split",
                        {'oge': len(act_items), 'beklenen': len(items), 'karartma_ihlali_grup': len(left)},
                        d.get('ornekler') or [{'grup': x, 'sorun': 'ek alan'} for x in left[:10]])
                ok = len(act_items) == len(items)
                rep.sub('D4', f"turev_sayim_{tag}_{path}", 'PASS' if ok else 'FAIL', f"{len(act_items)} {'==' if ok else '!='} {len(items)}",
                        {'bulunan': len(act_items), 'beklenen': len(items)})
    # test sayisi = |ebeveyn| - |iki turev| ve IEEE14 s4 = labels (turev duzeyi)
    for sysn in SYSTEMS:
        for (run, mp, org) in RUNS[sysn]:
            info = ctx.parents.get((sysn, run))
            if not info or 'deriv_counts' not in info:
                continue
            for f in K2_FILES:
                par = info['parsed'].get(f)
                if not par or (('tv', f) not in info['deriv_counts']) or (('cal', f) not in info['deriv_counts']):
                    continue
                a = info['deriv_counts'][('tv', f)]
                b = info['deriv_counts'][('cal', f)]
                scope_n, test_n = a[4], a[2]
                ok = (scope_n - a[0] - b[0]) == test_n and (len(par['rows']) >= scope_n)
                rep.sub('D3', f"test_sayisi_{run}/{f}", 'PASS' if ok else 'FAIL',
                        f"ebeveyn(kapsam) {scope_n} - turevler {a[0]} - {b[0]} = {scope_n - a[0] - b[0]} {'==' if ok else '!='} test {test_n}",
                        {'ebeveyn_kapsam': scope_n, 'tv_turev': a[0], 'cal_turev': b[0], 'test_satiri': test_n})
        if sysn == 'ieee14':
            for (run, mp, org) in RUNS[sysn]:
                for kind in ('tv', 'cal'):
                    ai = ctx.archives.get((sysn, kind))
                    if ai is None or ai.bad:
                        continue
                    ms = ai.members.get(f"{ai.root}/{deriv_rel(run + '/s4_cct.jsonl', kind)}")
                    ml = ai.members.get(f"{ai.root}/{deriv_rel(run + '/labels.json', kind)}")
                    if not ms or not ml or ms['data'] is None or ml['data'] is None:
                        continue
                    s4k = [i for i, g, u, o in parse_k2('s4_cct.jsonl', ms['data'])['rows']]
                    lbk = [i for i, g, u, o in parse_k2('labels.json', ml['data'])['rows']]
                    ok = s4k == lbk
                    rep.sub('D4', f"s4_labels_anahtar_{sysn}_{KIND_NAME[kind]}_{run}", 'PASS' if ok else 'FAIL',
                            f"IEEE14 s4_cct anahtar kumesi labels ile {'ayni' if ok else 'farkli'} ({len(s4k)}/{len(lbk)})",
                            {'s4': len(s4k), 'labels': len(lbk)})
        else:
            for (run, mp, org) in RUNS[sysn]:
                for kind in ('tv', 'cal'):
                    ai = ctx.archives.get((sysn, kind))
                    if ai is None or ai.bad:
                        continue
                    ms = ai.members.get(f"{ai.root}/{deriv_rel(run + '/s4_cct.jsonl', kind)}")
                    ml = ai.members.get(f"{ai.root}/{deriv_rel(run + '/labels.json', kind)}")
                    if not ms or not ml or ms['data'] is None or ml['data'] is None:
                        continue
                    s4k = {i.split('|')[0] for i, g, u, o in parse_k2('s4_cct.jsonl', ms['data'])['rows']}
                    lbk = {i for i, g, u, o in parse_k2('labels.json', ml['data'])['rows']}
                    ok = s4k == lbk
                    rep.sub('D4', f"s4_labels_op_id_{sysn}_{KIND_NAME[kind]}_{run}", 'PASS' if ok else 'FAIL',
                            f"IEEE39 s4_cct op_id kumesi labels anahtar kumesine {'esit' if ok else 'esit degil'} ({len(s4k)}/{len(lbk)})",
                            {'s4_op_id': len(s4k), 'labels': len(lbk)})


# --------------------------------------------------------------------------------------------------------------------
# D4 (G ve arsiv sayilari), D5 (a, c, d, e)
def d4_g(ctx):
    rep, P = ctx.rep, ctx.P
    for sysn in SYSTEMS:
        for kind in ('tv', 'cal'):
            ai = ctx.archives.get((sysn, kind))
            tag = f"{sysn}_{KIND_NAME[kind]}"
            if ai is None or ai.bad:
                rep.sub('D4', f"G_{tag}", 'FAIL', 'arsiv yok/acilamadi')
                continue
            allowed = KIND_ALLOWED[kind]
            groups = [g for g, s in ctx.split[sysn].items() if s in allowed and ctx.in_scope(sysn, g)]
            want = len(groups) * 7
            have = sum(1 for n in ai.members if re.search(r'_g\d+\.(npz|jsonl)$', n))
            full = ctx.partial is None
            note = ''
            if full:
                ref = (P['split_counts']['train'] + P['split_counts']['val']) * 7 if kind == 'tv' else P['split_counts']['cal'] * 7
                if want != ref:
                    note = f" [harita {want} != kart {ref}]"
                    want_ok = False
                else:
                    want_ok = True
            else:
                want_ok = True
            ok = have == want and want_ok
            rep.sub('D4', f"G_{tag}", 'PASS' if ok else 'FAIL',
                    f"G dosyasi {have} {'==' if have == want else '!='} {len(groups)} grup x 7 desen = {want}{note}",
                    {'bulunan': have, 'beklenen': want, 'grup': len(groups)})
            # toplam dosya sayisi
            exp_total = len(expected_members(ctx, sysn, kind))
            tot = len(ai.members)
            rep.sub('D4', f"toplam_{tag}", 'PASS' if tot == exp_total else 'FAIL', f"arsiv dosya sayisi {tot} {'==' if tot == exp_total else '!='} {exp_total}",
                    {'bulunan': tot, 'beklenen': exp_total})


def d5_rest(ctx):
    rep, P = ctx.rep, ctx.P
    # (a) dosya adlari
    for (sysn, kind), ai in ctx.archives.items():
        tag = f"{sysn}_{KIND_NAME[kind]}"
        if ai is None or ai.bad:
            rep.sub('D5', f"a_adlar_{tag}", 'FAIL', 'arsiv yok/acilamadi')
            continue
        allowed = KIND_ALLOWED[kind]
        bad = []
        n = 0
        for name in ai.members:
            m = re.search(r'_g(\d+)\.(npz|jsonl)$', name)
            if not m:
                continue
            n += 1
            g = int(m.group(1))
            s = ctx.split[sysn].get(g)
            if s not in allowed or (ctx.partial is not None and not ctx.in_scope(sysn, g)):
                bad.append({'path': name, 'grup': g, 'bolme': s})
        rep.sub('D5', f"a_adlar_{tag}", 'FAIL' if bad else 'PASS',
                f"{len(bad)} dosya adi yasakli/beklenmeyen gruba ait" if bad else f"{n} grup dosyasi adinin hepsi {'/'.join(allowed)} grubunda",
                {'grup_dosyasi': n, 'ihlal': len(bad)}, bad)
    # (c) belirtec taramasi
    for (sysn, kind), ai in ctx.archives.items():
        tag = f"{sysn}_{KIND_NAME[kind]}"
        if ai is None or ai.bad:
            rep.sub('D5', f"c_belirtec_{tag}", 'FAIL', 'arsiv yok/acilamadi')
            continue
        forb = ctx.splits_of(sysn, KIND_FORBID[kind])
        hits, errs = [], []
        for name, m in ai.members.items():
            r = rel_of(ai, name) or name
            if m['error'] and r.endswith('.npz'):
                errs.append({'path': r, 'sorun': m['error']})
            k2b = f".{KIND_NAME[kind]}." in os.path.basename(r) and os.path.basename(r).startswith('split_assignment')
            t = m['toks'] & forb
            g = (m['gids'] & forb) if not k2b else set()
            if t or g:
                hits.append({'path': r, 'g_N_belirteci': sorted(t), 'group_id_belirteci': sorted(g), 'bolmeler': sorted({ctx.split[sysn][x] for x in (t | g)})})
        bad = hits or errs
        rep.sub('D5', f"c_belirtec_{tag}", 'FAIL' if bad else 'PASS',
                (f"{len(hits)} dosyada yasakli belirtec, {len(errs)} taranamayan npz" if bad else
                 f"{len(ai.members)} dosyada (metin + npz dizgi dizileri) {'+'.join(KIND_FORBID[kind])} belirteci yok"),
                {'dosya': len(ai.members), 'isabet': len(hits), 'taranamayan': len(errs)}, bad)
    # (d) X ve features_primary
    xs = {e['path'] for s in SYSTEMS for e in ctx.table[s] if e['cls'] == 'X'}
    xsha = x_only_shas(ctx)
    bad = []
    for (sysn, kind), ai in ctx.archives.items():
        if ai is None or ai.bad:
            continue
        for name, m in ai.members.items():
            r = rel_of(ai, name) or name
            if r in xs or os.path.basename(r) in X_BASENAMES or '1e2ab319' in r or m['sha'] in xsha:
                bad.append({'arsiv': f"{sysn}_{KIND_NAME[kind]}", 'path': r})
    rep.sub('D5', 'd_X_ve_features_primary', 'FAIL' if bad else 'PASS',
            f"{len(bad)} X dosyasi ekip arsivinde" if bad else 'X dosyalari ve features_primary ekip arsivlerinde yok', {'isabet': len(bad)}, bad)
    # (e) K4 yapisal denetim
    d5e(ctx)


def walk_group_keyed(obj, path, out):
    if isinstance(obj, dict):
        ks = list(obj.keys())
        if ks and all(isinstance(k, str) and re.fullmatch(r'\d+', k) for k in ks):
            out.append(path)
        for k, v in obj.items():
            walk_group_keyed(v, path + [k], out)
    elif isinstance(obj, list):
        for v in obj:
            walk_group_keyed(v, path + ['[]'], out)


def walk_keys(obj, acc):
    if isinstance(obj, dict):
        for k, v in obj.items():
            acc.add(k)
            walk_keys(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            walk_keys(v, acc)


def d5e(ctx):
    rep, P = ctx.rep, ctx.P
    ctx.constants_keys = {}
    # kaynaktan (IEEE14: commit C, IEEE39: release) constants.json anahtar listesi: bir kez rapora yazilir, sayi dogrulanir
    for sysn in SYSTEMS:
        for (p, org) in K4_PATHS[sysn]:
            if os.path.basename(p) != 'constants.json':
                continue
            src = get_source(ctx, sysn, p, org, 'structural-check', 'k4')
            try:
                ks = sorted(json.loads(src.decode('utf-8')).keys()) if src is not None else None
            except Exception:
                ks = None
            if ks is not None:
                ctx.constants_keys[p] = ks
            okc = ks is not None and len(ks) == P['constants_keys'][sysn]
            rep.sub('D5', f"e_constants_kaynak_{p}", 'PASS' if okc else 'FAIL',
                    f"kaynakta ust duzey anahtar sayisi {len(ks) if ks is not None else '?'} (beklenen {P['constants_keys'][sysn]}); liste rapora yazildi",
                    {'anahtar': len(ks) if ks is not None else None})
    for (sysn, kind), ai in ctx.archives.items():
        tag = f"{sysn}_{KIND_NAME[kind]}"
        if ai is None or ai.bad:
            rep.sub('D5', f"e_K4_{tag}", 'FAIL', 'arsiv yok/acilamadi')
            continue
        sp = ctx.split[sysn]
        train = {g for g, s in sp.items() if s == 'train'}
        bad, nfile = [], 0
        for (p, org) in K4_PATHS[sysn]:
            nfile += 1
            mem = ai.members.get(f"{ai.root}/{p}")
            if mem is None or mem['data'] is None:
                bad.append({'path': p, 'sorun': 'K4 dosyasi yok'})
                continue
            data = mem['data']
            base = os.path.basename(p)
            if base == 'graph_static.npz':
                try:
                    import numpy as np
                    z = np.load(io.BytesIO(data), allow_pickle=False)
                    arrs = sorted(z.files)
                    if arrs != sorted(P['graph_static_arrays']):
                        bad.append({'path': p, 'sorun': f"diziler {arrs} beklenen 10 diziden farkli"})
                    for k in z.files:
                        if z[k].dtype.kind == 'O':
                            bad.append({'path': p, 'sorun': f"nesne dizisi {k}"})
                except Exception as e:  # noqa
                    bad.append({'path': p, 'sorun': f"npz okunamadi: {type(e).__name__}"})
                if mem['toks'] or mem['gids']:
                    bad.append({'path': p, 'sorun': 'grup belirteci var'})
                continue
            try:
                obj = jload(data)
            except Exception:
                bad.append({'path': p, 'sorun': 'JSON ayristirilamadi (ya da yinelenen anahtar)'})
                continue
            gk = []
            walk_group_keyed(obj, [], gk)
            keys = set()
            walk_keys(obj, keys)
            if base == 'constants.json':
                if not isinstance(obj, dict):
                    bad.append({'path': p, 'sorun': 'ust duzey sozluk degil'})
                    continue
                if len(obj) != P['constants_keys'][sysn]:
                    bad.append({'path': p, 'sorun': f"ust duzey anahtar sayisi {len(obj)} != {P['constants_keys'][sysn]}"})
                src = get_source(ctx, sysn, p, org)
                if src is not None:
                    try:
                        sk = set(json.loads(src.decode('utf-8')).keys())
                        if sk != set(obj.keys()):
                            bad.append({'path': p, 'sorun': f"anahtar kumesi kaynaktan farkli (+{len(set(obj) - sk)}/-{len(sk - set(obj))})"})
                    except Exception:
                        pass
                for pa in gk:
                    if not (len(pa) == 1 and pa[0] in GRP_DICT_ALLOWED):
                        bad.append({'path': p, 'sorun': f"grup kimlikli sozluk izinsiz konumda: {'/'.join(pa) or '(kok)'}"})
                for nm in GRP_DICT_ALLOWED:
                    d = obj.get(nm)
                    if d is None:
                        continue
                    if not isinstance(d, dict):
                        bad.append({'path': p, 'sorun': f"{nm} sozluk degil"})
                        continue
                    if nm == 'group_splits' and not all(v in ('train', 'val', 'cal', 'test') for v in d.values()):
                        bad.append({'path': p, 'sorun': 'group_splits degeri bolme etiketi degil'})
                    if nm == 'group_band' and not all(isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 2 for v in d.values()):
                        bad.append({'path': p, 'sorun': 'group_band degeri bant degil'})
                    if nm == 'points_per_group' and not all(isinstance(v, int) and not isinstance(v, bool) for v in d.values()):
                        bad.append({'path': p, 'sorun': 'points_per_group degeri sayim degil'})
                    if any(not re.fullmatch(r'\d+', k) or int(k) not in sp for k in d):
                        bad.append({'path': p, 'sorun': f"{nm} anahtarlari grup kimligi (harita) disinda"})
            elif base == 'norm_train.json':
                gr = obj.get('groups') if isinstance(obj, dict) else None
                if not isinstance(gr, list) or not all(isinstance(x, int) for x in gr):
                    bad.append({'path': p, 'sorun': 'groups tam sayi listesi degil'})
                else:
                    out = sorted(set(gr) - train)
                    if out:
                        bad.append({'path': p, 'sorun': f"groups egitim disinda grup iceriyor (sayim {len(out)}, kimlik {out[:10]})"})
                sc = obj.get('scope') if isinstance(obj, dict) else None
                if not (isinstance(sc, str) and sc.startswith('S-a train only')):
                    bad.append({'path': p, 'sorun': "scope 'S-a train only' ile baslamiyor"})
                if gk:
                    bad.append({'path': p, 'sorun': 'grup kimlikli sozluk var'})
                fk = sorted(k for k in keys if k in FORBID_KEYS_K4)
                if fk:
                    bad.append({'path': p, 'sorun': f"yasakli alan adi: {fk}"})
            else:
                # channel_map, semalar ve feature_schema: grup alani ya da belirteci yok
                fk = sorted(k for k in keys if k in FORBID_KEYS_K4)
                if fk or gk:
                    bad.append({'path': p, 'sorun': f"grup alani/sozluk var: {fk} {len(gk)}"})
            if mem['toks'] or mem['gids']:
                bad.append({'path': p, 'sorun': f"grup belirteci (g<N>_ ya da group_id): {sorted(mem['toks'] | mem['gids'])[:10]}"})
        rep.sub('D5', f"e_K4_{tag}", 'FAIL' if bad else 'PASS',
                f"{len(bad)} K4 sorunu" if bad else f"{nfile} K4 dosyasi izin listesine uyuyor", {'k4_dosya': nfile, 'sorun': len(bad)}, bad)


# --------------------------------------------------------------------------------------------------------------------
# D6
def parse_sums(text):
    ent, dup = {}, []
    for ln in text.splitlines():
        m = re.match(r'^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$', ln)
        if not m:
            continue
        nm = os.path.basename(m.group(2).replace('\\', '/'))
        if nm in ent:
            dup.append(nm)
        ent[nm] = m.group(1).lower()
    return ent, dup


def manifest_nodes(obj, ctxkeys, out, strings):
    """Manifestte (aday dizgiler, sha kumesi) ciftleri toplar (sema bilinmedigi icin toleransli)."""
    if isinstance(obj, dict):
        shas, cands = set(), set()
        for k, v in obj.items():
            if isinstance(v, str):
                strings.append(v)
                if HEX64.match(v):
                    shas.add(v.lower())
                    if isinstance(k, str) and ('/' in k or '.' in k):
                        cands.add(k)
                else:
                    cands.add(v)
            elif isinstance(v, (dict, list)):
                pass
        for k in ctxkeys[-2:]:
            if isinstance(k, str):
                cands.add(k)
        if isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(v, str) and HEX64.match(v) and isinstance(k, str) and ('/' in k or k.endswith(('.npz', '.json', '.jsonl', '.zip'))):
                    out.append(({k} | {c for c in ctxkeys[-2:] if isinstance(c, str)}, {v.lower()}))
        if shas:
            out.append((cands, shas))
        for k, v in obj.items():
            manifest_nodes(v, ctxkeys + [k], out, strings)
    elif isinstance(obj, list):
        for v in obj:
            if isinstance(v, str):
                out.append(({v} | {c for c in ctxkeys[-2:] if isinstance(c, str)}, set()))
            manifest_nodes(v, ctxkeys, out, strings)
    elif isinstance(obj, str):
        strings.append(obj)


def cand_match(c, name, rel):
    c = c.replace('\\', '/')
    for t in (name, rel):
        if c == t or c.endswith('/' + t) or c.endswith(':' + t) or c.endswith('|' + t):
            return True
    return False


def d6(ctx):
    rep, P = ctx.rep, ctx.P
    rep.check('D6', 'Arsiv bicimi')
    # zip ic yollari
    locked = set()
    for sysn in SYSTEMS:
        lk = ctx.disk(LOCK_FILES[sysn])
        if lk:
            try:
                lock_walk_paths(json.loads(lk.decode('utf-8')), locked)
            except Exception:
                pass
        for p in ctx.rel[sysn]:
            locked.add(p)
    vl = (ctx.disk('verify_locks.py') or b'').decode('utf-8', errors='replace')
    locked |= set(re.findall(r"'((?:on_kayit|runs|generator|kaynaklar)/[^']+)'\s*:", vl))
    try:
        r = subprocess.run(['git', '-c', 'safe.directory=*', '-C', str(ctx.repo), 'ls-tree', '-r', '--name-only', ctx.commit],
                           capture_output=True, text=True)
        if r.returncode == 0:
            locked |= set(r.stdout.splitlines())
    except Exception:
        pass
    ctx.locked = locked
    for (sysn, kind), ai in ctx.archives.items():
        tag = f"{sysn}_{KIND_NAME[kind]}"
        if ai is None or ai.bad:
            rep.sub('D6', f"zip_{tag}", 'FAIL', 'arsiv yok/acilamadi: ' + (ai.bad if ai else 'dosya yok'))
            continue
        bad = []
        names = list(ai.members) + ai.dirs
        for n in names:
            if n.startswith('/') or '\\' in n or re.match(r'^[A-Za-z]:', n) or any(seg in ('..', '.', '') for seg in n.rstrip('/').split('/')):
                bad.append({'path': n, 'sorun': 'goreli/guvenli yol degil'})
            elif not n.startswith(ai.root + '/'):
                bad.append({'path': n, 'sorun': f"kok oneki {ai.root}/ degil"})
        for n in ai.dupes:
            bad.append({'path': n, 'sorun': 'yinelenen yol'})
        low = Counter(n.lower() for n in ai.members)
        for n, c in low.items():
            if c > 1:
                bad.append({'path': n, 'sorun': 'buyuk/kucuk harf farkiyla yinelenen yol'})
        errs = [n for n, m in ai.members.items() if m.get('error') and not n.lower().endswith('.npz')]
        for n in errs:
            bad.append({'path': n, 'sorun': ai.members[n]['error']})
        rep.sub('D6', f"zip_yollar_{tag}", 'FAIL' if bad else 'PASS',
                f"{len(bad)} yol sorunu" if bad else f"{len(ai.members)} yol goreli, benzersiz, {ai.root}/ onekli", {'dosya': len(ai.members)}, bad)
        # turev adlari kilitli yolla cakismaz
        col = []
        for n in ai.members:
            r = rel_of(ai, n)
            if r is None:
                continue
            is_der = (f".{KIND_NAME[kind]}." in os.path.basename(r)) or (f".{KIND_NAME['cal' if kind == 'tv' else 'tv']}." in os.path.basename(r))
            if is_der and r in locked:
                col.append({'path': r, 'sorun': 'turev adi kilitli yolla ayni'})
        # K2/K2b icin beklenen turev yollarinin kilitli olmamasi
        for e in ctx.table[sysn]:
            if e['cls'] in ('K2', 'K2b'):
                dn = deriv_rel(e['path'], kind)
                if dn in locked:
                    col.append({'path': dn, 'sorun': 'beklenen turev adi kilitli bir yol'})
        # kilitli yolla ayni adli ama K2/K2b kaynagi olan dosyanin arsivde bulunmasi (turev adi degil)
        for e in ctx.table[sysn]:
            if e['cls'] in ('K2', 'K2b') and f"{ai.root}/{e['path']}" in ai.members:
                col.append({'path': e['path'], 'sorun': 'K2/K2b ebeveyni (kilitli yol) arsivde ham halde'})
        rep.sub('D6', f"turev_adi_{tag}", 'FAIL' if col else 'PASS',
                f"{len(col)} cakisma" if col else 'turev adlarinin hicbiri kilitli bir yolla ayni degil', {'cakisma': len(col)}, col)
    # SHA256SUMS: veri/
    arch_files = {f"{s}_{KIND_NAME[k]}.zip": ctx.pkg / 'veri' / f"{s}_{KIND_NAME[k]}.zip" for s in SYSTEMS for k in ('tv', 'cal')}
    zsha = {}
    for n, p in arch_files.items():
        if p.is_file():
            zsha[n] = sha256_file(p)
            ctx.access['hash'] += 1
            ctx.log(f"veri/{n}", 'hash', None, zsha[n])
    sp_ = ctx.pkg / 'veri' / 'SHA256SUMS.txt'
    if not sp_.is_file():
        rep.sub('D6', 'SHA256SUMS_veri', 'FAIL', 'veri/SHA256SUMS.txt yok')
    else:
        ent, dup = parse_sums(ctx.read_pkg('veri/SHA256SUMS.txt').decode('utf-8', errors='replace'))
        bad = []
        if set(ent) != set(arch_files):
            bad.append(f"liste kumesi {sorted(ent)} != {sorted(arch_files)}")
        for n, h in ent.items():
            if n in zsha and zsha[n] != h:
                bad.append(f"{n}: SHA farkli")
        if dup:
            bad.append(f"yinelenen satir {dup}")
        rep.sub('D6', 'SHA256SUMS_veri', 'FAIL' if bad else 'PASS', '; '.join(bad) if bad else 'dort ekip zip SHA-256 degeri diskle esit', {'zip': len(ent)})
    # KISITLI
    rd = ctx.pkg / 'KISITLI_tam_veri'
    rel_rz = [z for s in SYSTEMS for z in RESTRICTED_ZIPS[s]]
    expected_rz = rel_rz + [f"depo_tam_{ctx.commit[:8]}.zip", YEREL_ZIP]
    if not rd.is_dir():
        if ctx.partial is None:
            rep.sub('D6', 'KISITLI_SHA', 'FAIL', 'KISITLI_tam_veri/ yok (tam kipte zorunlu; kart par. 2)')
        else:
            rep.sub('D6', 'KISITLI_SHA', 'SKIP', 'KISITLI_tam_veri/ yok (kismi kip)')
    else:
        card = {}
        for sysn in SYSTEMS:
            t = (ctx.disk(CARD_FILE[sysn]) or b'').decode('utf-8', errors='replace')
            for z in RESTRICTED_ZIPS[sysn]:
                vals = set()
                for m in re.finditer(re.escape(z), t):
                    seg = t[m.end():m.end() + 400]
                    m2 = re.search(r'SHA-256\s*`([0-9a-f]{64})`|`([0-9a-f]{64})`', seg)
                    if m2:
                        vals.add(m2.group(1) or m2.group(2))
                card[z] = vals
        ent, dup = ({}, [])
        sp2 = rd / 'SHA256SUMS.txt'
        bad = []
        if not sp2.is_file():
            bad.append('KISITLI_tam_veri/SHA256SUMS.txt yok')
        else:
            ent, dup = parse_sums(ctx.read_pkg('KISITLI_tam_veri/SHA256SUMS.txt').decode('utf-8', errors='replace'))
            if set(ent) != set(expected_rz):
                bad.append(f"liste kumesi {sorted(ent)} != {sorted(expected_rz)}")
            if dup:
                bad.append(f"yinelenen satir {dup}")
        for z in expected_rz:
            fp = rd / z
            if not fp.is_file():
                bad.append(f"{z} yok")
                continue
            h = sha256_file(fp)
            ctx.access['hash'] += 1
            ctx.log(f"KISITLI_tam_veri/{z}", 'hash', None, h, 'KISITLI (acilmadi)')
            if z in ent and ent[z] != h:
                bad.append(f"{z}: SHA256SUMS ile diskteki SHA farkli")
            if z not in rel_rz:
                continue
            cv = card.get(z, set())
            if len(cv) != 1:
                bad.append(f"{z}: veri kartinda tek bir SHA bulunamadi ({len(cv)})")
            elif h not in cv:
                bad.append(f"{z}: diskteki SHA veri karti ile esit degil")
        rep.sub('D6', 'KISITLI_SHA', 'FAIL' if bad else 'PASS',
                '; '.join(bad) if bad else f"{len(expected_rz)} kisitli zip SHA-256 degeri SHA256SUMS ile esit; {len(rel_rz)} release zip veri karti par. 7 ile de esit (zip'ler acilmadi)",
                {'zip': len(expected_rz)})
    # manifest
    mp = ctx.pkg / 'ajan' / 'manifest.json'
    if not mp.is_file():
        rep.sub('D6', 'manifest', 'FAIL', 'ajan/manifest.json yok')
        return
    try:
        man = jload(ctx.read_pkg('ajan/manifest.json'))
    except Exception as e:  # noqa
        rep.sub('D6', 'manifest', 'FAIL', f"manifest ayristirilamadi: {type(e).__name__}")
        return
    nodes, strings = [], []
    # kisitli.* alt agaci (yerel XS/XR/Y yollari kisitli klasor kayitlaridir; dosya adlarinda ekip zip adlari gecebilir) arsiv atfi sayilmaz; D8 siki denetler
    man_tol = {k: v for k, v in man.items() if k != 'kisitli'} if isinstance(man, dict) else man
    manifest_nodes(man_tol, [], nodes, strings)
    if isinstance(man, dict) and isinstance(man.get('kisitli'), dict):
        strings.extend(x for x in [man['kisitli'].get('commit')] if isinstance(x, str))
    bad = []
    if not any(ctx.commit and ctx.commit in s for s in strings):
        bad.append(f"manifestte commit {ctx.commit} yok")
    # zip SHA'lari
    for n, h in zsha.items():
        okz = any(any(cand_match(c, n, n) for c in cs) and h in shas for cs, shas in nodes)
        conflict = any(any(cand_match(c, n, n) for c in cs) and h not in shas for cs, shas in nodes) and not okz
        if not okz:
            bad.append(f"{n}: manifestte eslesen (yol, SHA) kaydi yok" + (" (yol var, SHA farkli)" if conflict else ''))
    # uyelerin kapsanmasi
    idx = {}
    for cs, shas in nodes:
        for h in shas:
            idx.setdefault(h, []).append(cs)
    uncovered, conflicts, nmem = [], [], 0
    allcand = [(cs, shas) for cs, shas in nodes]
    cand_to_shas = {}
    for cs, shas in nodes:
        for c in cs:
            cand_to_shas.setdefault(c.replace('\\', '/'), set()).update(shas)
    for (sysn, kind), ai in ctx.archives.items():
        if ai is None or ai.bad:
            continue
        for n, m in ai.members.items():
            nmem += 1
            r = rel_of(ai, n) or n
            ok = any(any(cand_match(c, n, r) for c in cs) for cs in idx.get(m['sha'], []))
            if not ok:
                uncovered.append({'arsiv': f"{sysn}_{KIND_NAME[kind]}", 'path': r})
                # ayni yolla farkli SHA
                if r in cand_to_shas or n in cand_to_shas:
                    conflicts.append({'arsiv': f"{sysn}_{KIND_NAME[kind]}", 'path': r, 'sorun': 'manifestte ayni yol, farkli SHA'})
    if uncovered:
        bad.append(f"{len(uncovered)}/{nmem} arsiv uyesi manifestte (yol, SHA) ile bulunamadi, {len(conflicts)} yol-ayni/SHA-farkli")
    rep.sub('D6', 'manifest', 'FAIL' if bad else 'PASS',
            '; '.join(bad) if bad else f"manifest: commit var; 4 zip ve {nmem} arsiv uyesi (yol, SHA) ile birebir kapsandi",
            {'uye': nmem, 'kapsanmayan': len(uncovered), 'yol_ayni_sha_farkli': len(conflicts), 'manifest_dugum': len(nodes)},
            (conflicts or uncovered))
    # ters yon: manifestin arsive atifta bulunan kayitlari arsivde olmali; bilinmeyen yol olmamali
    zipnames = {f"{s}_{KIND_NAME[k]}.zip": (s, k) for s in SYSTEMS for k in ('tv', 'cal')}
    allzip = set(zipnames) | {z for s in SYSTEMS for z in RESTRICTED_ZIPS[s]} | {YEREL_ZIP, f"depo_tam_{ctx.commit[:8]}.zip"}
    known_src = {e['path'] for s in SYSTEMS for e in ctx.table[s]}

    def looks_path(c):
        return (len(c) < 300 and ' ' not in c and not HEX64.match(c) and c not in allzip and
                ('/' in c or re.search(r'\.[A-Za-z0-9]{2,5}$', c) is not None))
    orphans = []
    for cs, shas in nodes:
        refs = set()
        for c in cs:
            cc = c.replace('\\', '/')
            for zn, sk in zipnames.items():
                rt = zn[:-4]
                if cc == zn or cc == rt or cc.startswith(rt + '/') or cc.endswith('/' + zn):
                    refs.add(sk)
        if len(refs) != 1:
            continue
        sk = next(iter(refs))
        ai = ctx.archives.get(sk)
        if ai is None or ai.bad:
            continue
        rt = f"{sk[0]}_{KIND_NAME[sk[1]]}"
        mrel = {rel_of(ai, nm) or nm for nm in ai.members}
        expm = set(expected_members(ctx, sk[0], sk[1]))
        for c in cs:
            cc = c.replace('\\', '/')
            if not looks_path(cc) or cc.rstrip('/') == rt:
                continue          # arsiv duzeyi alanlar (kok vb.) uye kaydi degildir
            rel = cc[len(rt) + 1:] if cc.startswith(rt + '/') else cc
            if not rel:
                continue
            if rel in mrel:
                continue
            if rel in expm:
                orphans.append({'arsiv': rt, 'path': rel, 'sorun': 'manifestte listeli, arsivde yok'})
            elif rel not in known_src:
                orphans.append({'arsiv': rt, 'path': rel, 'sorun': 'manifestte bilinmeyen yol'})
    rep.sub('D6', 'manifest_ters_yon', 'FAIL' if orphans else 'PASS',
            f"manifestte arsive atifli {len(orphans)} kayit arsivde/tabloda yok" if orphans else 'manifestin arsive atifli butun yol kayitlari arsivde ya da kaynak tablosunda var',
            {'yetim': len(orphans)}, orphans)
    ctx.manifest_nodes = len(nodes)


# --------------------------------------------------------------------------------------------------------------------
def d6_root(ctx):
    rep = ctx.rep
    full = ctx.partial is None
    docs = [f"{n}.{e}" for n in ('00_OKU_BENI', '01_ALAN_BAGLAMI', '02_IEEE14_VERI_KUMESI', '03_IEEE39_VERI_KUMESI', '04_KULLANIM_VE_HIJYEN')
            for e in ('pdf', 'md')]
    zips = {f"{s}_{KIND_NAME[k]}.zip" for s in SYSTEMS for k in ('tv', 'cal')}
    top = set(docs) | {'ajan', 'veri', 'KISITLI_tam_veri'}
    aj = {'AJAN_REHBERI.md', 'manifest.json', 'ornek_yukleme.py', 'sema'}
    ve = zips | {'SHA256SUMS.txt'}
    ki = {'KISITLI_OKU_BENI.md', 'SHA256SUMS.txt', YEREL_ZIP, f"depo_tam_{ctx.commit[:8]}.zip"} | {z for s in SYSTEMS for z in RESTRICTED_ZIPS[s]}
    layout = {'': (top, top), 'ajan': (aj, aj), 'veri': (ve, ve), 'KISITLI_tam_veri': (ki, ki)}
    extra, missing = [], []
    for sub, (allowed, required) in layout.items():
        d = ctx.pkg / sub if sub else ctx.pkg
        if not d.is_dir():
            if full and sub:
                missing.append(sub + '/')
            continue
        have = {x.name for x in d.iterdir()}
        pre = (sub + '/') if sub else ''
        for x in sorted(have - allowed):
            extra.append(pre + x)
        if full:
            for x in sorted(required - have):
                missing.append(pre + x)
    bad = [{'path': x, 'sorun': 'paket duzeni izin listesinde yok'} for x in extra] + [{'path': x, 'sorun': 'zorunlu dosya yok'} for x in missing]
    rep.sub('D6', 'paket_koku_izin_listesi', 'FAIL' if bad else 'PASS',
            f"{len(extra)} fazla, {len(missing)} eksik oge" if bad else 'paket koku ve alt dizinler kart par. 2 izin listesine uyuyor' + ('' if full else ' (kismi kip: eksik denetlenmedi)'),
            {'fazla': len(extra), 'eksik': len(missing)}, bad)


def manifest_scan_text(raw):
    """Kart v0.4.2 D5c istisnasi: kisitli.yerel.{y,xr,xs}[] ogelerinin 'yol' ve 'desen' alanlari taranmaz; kalan her sey taranir.
    -> (metin, atlanan alan sayisi)"""
    try:
        man = jload(raw)
    except Exception:
        return raw.decode('utf-8', errors='replace'), 0
    skipped = 0
    try:
        yer = man['kisitli']['yerel']
        for k in ('y', 'xr', 'xs'):
            for it in yer.get(k, []) if isinstance(yer.get(k, []), list) else []:
                if isinstance(it, dict):
                    for f in ('yol', 'desen'):
                        if f in it:
                            del it[f]
                            skipped += 1
    except Exception:
        pass
    return json.dumps(man, ensure_ascii=False), skipped


def d5_pkg_texts(ctx):
    rep = ctx.rep
    forb = set()
    for s in SYSTEMS:
        forb |= ctx.splits_of(s, ('test',))
    targets = []
    pk = ctx.pkg
    for pat in ('*.md', 'ajan/*.md', 'ajan/*.py', 'ajan/manifest.json', 'ajan/sema/**/*', 'KISITLI_tam_veri/*.md',
                'veri/SHA256SUMS.txt', 'KISITLI_tam_veri/SHA256SUMS.txt'):
        for f in sorted(pk.glob(pat)):
            if f.is_file() and f not in targets:
                targets.append(f)
    hits = []
    skipped_fields = 0
    for f in targets:
        rel = f.relative_to(pk).as_posix()
        b = ctx.read_pkg(rel)
        if rel == 'ajan/manifest.json':
            txt, skipped_fields = manifest_scan_text(b)
        else:
            txt = b.decode('utf-8', errors='replace')
        t = {int(x) for x in TOK.findall(txt)} & forb
        g = {int(x) for x in GIDRE.findall(txt)} & forb
        if t or g:
            hits.append({'path': rel, 'g_N_belirteci': sorted(t), 'group_id_belirteci': sorted(g)})
    npdf = len(list(pk.glob('*.pdf')))
    rep.sub('D5', 'c_belirtec_paket_metinleri', 'FAIL' if hits else 'PASS',
            f"{len(hits)} paket metninde test grubu belirteci (iki sistemin test kumelerinin birlesimi)" if hits else
            f"{len(targets)} paket metni (manifest, MD belgeler, ajan dosyalari, sema) test belirteci icermiyor; {npdf} PDF taranmadi (ikili)",
            {'taranan': len(targets), 'isabet': len(hits), 'pdf_taranmayan': npdf, 'manifest_atlanan_alan': skipped_fields}, hits)



# --------------------------------------------------------------------------------------------------------------------
# D8 (kart v0.4.1 par. 8.5): kisitli klasorun tamamlanmasi
def pat_to_re(pat):
    parts = pat.split('/')
    out = []
    for seg in parts:
        if seg == '**':
            out.append('.+')
        else:
            out.append(''.join('[^/]*' if ch == '*' else re.escape(ch) for ch in seg))
    return re.compile('^' + '/'.join(out) + '$')


_Y_RE = [pat_to_re(x) for x in Y_PATTERNS]
_XR_RE = [pat_to_re(x) for x in XR_PATTERNS]
_XS_RE = [pat_to_re(x) for x in XS_PATTERNS]


def classify_local(path):
    """-> ('Y'|'XR'|'XS'|None|'COK', siniflar). Siniflar ayrik olmali; ayni sinif icindeki desen ornusmesi serbest."""
    cl = []
    if any(r.match(path) for r in _Y_RE):
        cl.append('Y')
    if any(r.match(path) for r in _XR_RE):
        cl.append('XR')
    if any(r.match(path) for r in _XS_RE):
        cl.append('XS')
    if len(cl) == 1:
        return cl[0], cl
    return (None if not cl else 'COK'), cl


def local_files(ctx):
    """git status --ignored --porcelain -z -uall; yalniz !! ve ??, dizinler ve release listesi yollari haric."""
    r = subprocess.run(['git', '-c', 'safe.directory=*', '-C', str(ctx.repo), 'status', '--ignored', '--porcelain', '-z', '-uall'], capture_output=True)
    if r.returncode != 0:
        return None
    toks = r.stdout.split(b'\0')
    out, dirs, i = [], [], 0
    relpaths = set(ctx.rel['ieee14']) | set(ctx.rel['ieee39'])
    while i < len(toks):
        t = toks[i]
        i += 1
        if len(t) < 4:
            continue
        st, path = t[:2].decode('ascii', 'replace'), t[3:].decode('utf-8', 'surrogateescape')
        if st[0] in 'RC':
            i += 1
        if st not in ('!!', '??') or path.startswith('.git/'):
            continue
        if path.endswith('/'):
            dirs.append(path)       # dizin girdisi (ic ice depo/bos dizin): sessizce atlanmaz, D8b FAIL verir
            continue
        if path in relpaths:
            continue
        out.append(path)
    return sorted(set(out)), sorted(set(dirs))


class BlobReader:
    def __init__(self, repo, commit):
        self.commit = commit
        self.p = subprocess.Popen(['git', '-c', 'safe.directory=*', '-C', str(repo), 'cat-file', '--batch'],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def get(self, path):
        if '\n' in path:
            return None
        self.p.stdin.write(f"{self.commit}:{path}\n".encode('utf-8', 'surrogateescape'))
        self.p.stdin.flush()
        hdr = self.p.stdout.readline().decode('utf-8', 'replace').split()
        if len(hdr) < 3 or hdr[-1] == 'missing':
            return None
        size = int(hdr[2])
        data = self.p.stdout.read(size)
        self.p.stdout.read(1)
        return data

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=10)
        except Exception:
            pass


def card_shas(ctx):
    card = {}
    for sysn in SYSTEMS:
        t = (ctx.disk(CARD_FILE[sysn]) or b'').decode('utf-8', errors='replace')
        for z in RESTRICTED_ZIPS[sysn]:
            vals = set()
            for m in re.finditer(re.escape(z), t):
                seg = t[m.end():m.end() + 400]
                m2 = re.search(r'SHA-256\s*`([0-9a-f]{64})`|`([0-9a-f]{64})`', seg)
                if m2:
                    vals.add(m2.group(1) or m2.group(2))
            card[z] = vals
    return card


def zip_sha_stream(zf, info):
    h = hashlib.sha256()
    with zf.open(info) as f:
        for blk in iter(lambda: f.read(1 << 22), b''):
            h.update(blk)
    return h.hexdigest()


def d8(ctx):
    rep = ctx.rep
    rep.check('D8', 'Kisitli klasorun tamamlanmasi (D8a-D8e)')
    kdir = ctx.pkg / 'KISITLI_tam_veri'
    depo = f"depo_tam_{ctx.commit[:8]}.zip"
    ctx.kzip_sha = {}
    if kdir.is_dir():
        for f in sorted(kdir.glob('*.zip')):
            ctx.kzip_sha[f.name] = sha256_file(f)
            ctx.access['hash'] += 1
            ctx.log(f"KISITLI_tam_veri/{f.name}", 'hash', None, ctx.kzip_sha[f.name], 'KISITLI (acilmadi: yalniz hash; depo/yerel zip girdi baytlari D8a/D8b icin okunur)')
    nodir = None
    if not kdir.is_dir():
        nodir = ('FAIL', 'KISITLI_tam_veri/ yok (tam kipte zorunlu)') if ctx.partial is None else ('SKIP', 'KISITLI_tam_veri/ yok (kismi kip)')
    sid = {'d8a': 'a_depo_tam', 'd8b': 'b_yerel_ekler', 'd8d': 'd_kisitli_izin_listesi', 'd8e': 'e_manifest_zip_SHA'}
    for fn in (d8a, d8b):
        if nodir:
            rep.sub('D8', sid[fn.__name__], nodir[0], nodir[1])
        else:
            fn(ctx, kdir, depo)
    d8c(ctx)
    for fn in (d8d, d8e):
        if nodir:
            rep.sub('D8', sid[fn.__name__], nodir[0], nodir[1])
        else:
            fn(ctx, kdir, depo)


def d8a(ctx, kdir, depo):
    rep = ctx.rep
    zp = kdir / depo
    if not zp.is_file():
        rep.sub('D8', 'a_depo_tam', 'FAIL', f"{depo} yok")
        return
    r = subprocess.run(['git', '-c', 'safe.directory=*', '-C', str(ctx.repo), 'ls-tree', '-r', '-z', '--name-only', ctx.commit], capture_output=True)
    if r.returncode != 0:
        rep.sub('D8', 'a_depo_tam', 'FAIL', 'git ls-tree calismadi')
        return
    tree = [x.decode('utf-8', 'surrogateescape') for x in r.stdout.split(b'\0') if x]
    try:
        zf = zipfile.ZipFile(zp)
    except Exception as e:  # noqa
        rep.sub('D8', 'a_depo_tam', 'FAIL', f"zip acilamadi: {type(e).__name__}")
        return
    pre = 'depo_tam/'
    names, bad_names, dirs = [], [], 0
    for info in zf.infolist():
        nm = info.filename
        if nm.endswith('/'):
            dirs += 1
            continue
        if not nm.startswith(pre) or '\\' in nm or '..' in nm.split('/'):
            bad_names.append(nm)
            continue
        names.append(nm[len(pre):])
    cnt = Counter(names)
    dup = [k for k, c in cnt.items() if c > 1]
    miss = sorted(set(tree) - set(cnt))
    extra = sorted(set(cnt) - set(tree))
    comment = zf.comment.decode('ascii', 'replace').strip()
    bad = []
    if miss:
        bad.append(f"{len(miss)} girdi eksik")
    if extra:
        bad.append(f"{len(extra)} fazla girdi")
    if dup:
        bad.append(f"{len(dup)} yinelenen girdi")
    if bad_names:
        bad.append(f"{len(bad_names)} girdi depo_tam/ onekli degil ya da guvensiz")
    if re.fullmatch(r'[0-9a-f]{40}', comment) and comment != ctx.commit:
        bad.append('zip yorumundaki commit C degil')
    rep.sub('D8', 'a_girdi_kumesi', 'FAIL' if bad else 'PASS',
            '; '.join(bad) if bad else f"{len(tree)} girdi (dizinler haric, depo_tam/ onekisiz) git ls-tree -r ile esit",
            {'ls_tree': len(tree), 'zip_dosya_girdisi': len(names), 'dizin_girdisi': dirs, 'eksik': len(miss), 'fazla': len(extra)},
            [{'path': x, 'sorun': 'eksik'} for x in miss[:10]] + [{'path': x, 'sorun': 'fazla'} for x in extra[:10]] +
            [{'path': x, 'sorun': 'yinelenen'} for x in dup[:5]])
    # bayt esitligi
    br = BlobReader(ctx.repo, ctx.commit)
    diff, nchk = [], 0
    tree_set = set(tree)
    try:
        for info in zf.infolist():
            nm = info.filename
            if nm.endswith('/') or not nm.startswith(pre):
                continue
            rel = nm[len(pre):]
            if rel not in tree_set:
                continue
            blob = br.get(rel)
            try:
                data = zf.read(info)
            except Exception:
                diff.append({'path': rel, 'sorun': 'zip girdisi okunamadi (CRC?)'})
                continue
            ctx.log(f"KISITLI_tam_veri/{depo}!{nm}", 'read', None, sha256_bytes(data))
            if blob is None:
                blob = ctx.git_show(rel)
                if blob is None:
                    diff.append({'path': rel, 'sorun': 'git show icerigi alinamadi'})
                    continue
            nchk += 1
            if blob != data:
                diff.append({'path': rel, 'sorun': 'git show icerigiyle bayt esit degil'})
    finally:
        br.close()
    rep.sub('D8', 'a_bayt_esitligi', 'FAIL' if diff else 'PASS',
            f"{len(diff)}/{nchk} girdi git show icerigiyle bayt esit degil" if diff else f"{nchk} girdi git show <C>:yol icerigiyle bayt esit",
            {'karsilastirilan': nchk, 'farkli': len(diff)}, diff)
    ga = ctx.git_show('.gitattributes')
    ok = ga is not None and ga.decode('utf-8', 'replace').strip() == '* -text'
    rep.sub('D8', 'a_gitattributes', 'PASS' if ok else 'FAIL',
            "<C>'deki .gitattributes icerigi '* -text'" if ok else "<C>'de .gitattributes yok ya da icerigi '* -text' degil",
            {'bulundu': ga is not None})


def d8_manifest(ctx):
    if getattr(ctx, '_d8man', None) is not None:
        return ctx._d8man
    b = ctx.read_pkg('ajan/manifest.json')
    try:
        man = jload(b) if b is not None else None
    except Exception:
        man = None
    nodes, strings = [], []
    if man is not None:
        manifest_nodes(man, [], nodes, strings)
    ctx._d8man = (man, nodes, strings)
    return ctx._d8man


def d8b(ctx, kdir, depo):
    rep = ctx.rep
    lf = local_files(ctx)
    if lf is None:
        rep.sub('D8', 'b_yerel_siniflandirma', 'FAIL', 'git status calismadi')
        return
    files, ldirs = lf
    rep.sub('D8', 'b_dizin_girdisi_yok', 'FAIL' if ldirs else 'PASS',
            f"git status {len(ldirs)} dizin girdisi verdi (ic ice depo?): {ldirs[:5]}" if ldirs else "git status ciktisinda dizin girdisi yok",
            {'dizin_girdisi': len(ldirs)}, [{'path': x, 'sorun': 'dizin girdisi'} for x in ldirs[:10]])
    cls = {'Y': [], 'XR': [], 'XS': [], 'yok': [], 'cok': []}
    for f in files:
        c, cl = classify_local(f)
        if c in ('Y', 'XR', 'XS'):
            cls[c].append(f)
        elif c is None:
            cls['yok'].append(f)
        else:
            cls['cok'].append((f, cl))
    Y = set(cls['Y'])
    bad = []
    if cls['yok']:
        bad.append(f"{len(cls['yok'])} dosya hicbir sinifa uymuyor (fail-closed)")
    if cls['cok']:
        bad.append(f"{len(cls['cok'])} dosya birden cok sinifa uyuyor")
    nxs_dp = sum(1 for f in cls['XS'] if f.startswith('runs/drive_paket_v1/'))
    rep.sub('D8', 'b_yerel_siniflandirma', 'FAIL' if bad else 'PASS',
            '; '.join(bad) if bad else f"{len(files)} yerel dosya: Y {len(cls['Y'])}, XR {len(cls['XR'])}, XS {len(cls['XS'])} (XS'in {nxs_dp}'i runs/drive_paket_v1/**; uretim sirasinda artar)",
            {'yerel_toplam': len(files), 'Y': len(cls['Y']), 'XR': len(cls['XR']), 'XS': len(cls['XS']), 'XS_drive_paket': nxs_dp,
             'sinifsiz': len(cls['yok']), 'cok_sinifli': len(cls['cok'])},
            [{'path': x, 'sorun': 'sinifsiz'} for x in cls['yok'][:10]] + [{'path': x, 'sorun': f'birden cok sinif {cl}'} for x, cl in cls['cok'][:10]])
    # zip
    zp = kdir / YEREL_ZIP
    if not zp.is_file():
        rep.sub('D8', 'b_yerel_ekler_zip', 'FAIL', f"{YEREL_ZIP} yok")
        return
    try:
        zf = zipfile.ZipFile(zp)
    except Exception as e:  # noqa
        rep.sub('D8', 'b_yerel_ekler_zip', 'FAIL', f"zip acilamadi: {type(e).__name__}")
        return
    pre = 'yerel_ekler/'
    names, shas, badn = [], {}, []
    for info in zf.infolist():
        nm = info.filename
        if nm.endswith('/'):
            continue
        if not nm.startswith(pre) or '\\' in nm or '..' in nm.split('/'):
            badn.append(nm)
            continue
        names.append(nm[len(pre):])
        try:
            shas[nm[len(pre):]] = zip_sha_stream(zf, info)
        except Exception:
            shas[nm[len(pre):]] = None
            badn.append(nm + ' (okunamadi)')
    cnt = Counter(names)
    dup = [k for k, c in cnt.items() if c > 1]
    miss = sorted(Y - set(cnt))
    extra = sorted(set(cnt) - Y)
    bad = []
    if miss:
        bad.append(f"{len(miss)} Y dosyasi zipte eksik")
    if extra:
        bad.append(f"{len(extra)} fazla girdi (Y kumesinde degil)")
    if dup:
        bad.append(f"{len(dup)} yinelenen girdi")
    if badn:
        bad.append(f"{len(badn)} girdi yerel_ekler/ onekli degil/guvensiz/okunamadi")
    rep.sub('D8', 'b_girdi_kumesi', 'FAIL' if bad else 'PASS',
            '; '.join(bad) if bad else f"zip girdi kumesi ({len(cnt)}) Y kumesine esit",
            {'Y': len(Y), 'zip_girdisi': len(names), 'eksik': len(miss), 'fazla': len(extra)},
            [{'path': x, 'sorun': 'Y dosyasi zipte yok'} for x in miss[:10]] + [{'path': x, 'sorun': 'fazla girdi'} for x in extra[:10]] +
            [{'path': x, 'sorun': 'yinelenen/guvensiz'} for x in (dup + badn)[:5]])
    # bayt esitligi (yalniz bayt duzeyi; ayristirma yok)
    diff, nchk = [], 0
    for rel in sorted(Y & set(cnt)):
        fp = ctx.repo / rel
        try:
            h = sha256_file(fp)
        except Exception:
            diff.append({'path': rel, 'sorun': 'disk dosyasi okunamadi'})
            continue
        ctx.access['hash'] += 1
        ctx.log(rel, 'hash', 'yerel-Y', h)
        ctx.log(f"KISITLI_tam_veri/{YEREL_ZIP}!{pre}{rel}", 'read', 'yerel-Y', shas.get(rel))
        nchk += 1
        if shas.get(rel) != h:
            diff.append({'path': rel, 'sorun': 'zip girdisi diskteki dosyayla bayt esit degil'})
    rep.sub('D8', 'b_bayt_esitligi', 'FAIL' if diff else 'PASS',
            f"{len(diff)}/{nchk} girdi diskle bayt esit degil" if diff else f"{nchk} girdi diskteki dosyayla bayt esit (SHA-256)",
            {'karsilastirilan': nchk, 'farkli': len(diff)}, diff)
    # manifestteki Y listesi: yalniz kisitli.yerel.y[] (kart v0.4.2 manifest semasi); alan yoksa FAIL
    man, nodes, strings = d8_manifest(ctx)
    if man is None:
        rep.sub('D8', 'b_manifest_Y', 'FAIL', 'manifest okunamadi')
        return
    r = check_manifest_y(man, Y, {rel: shas.get(rel) for rel in Y}, ctx.repo)
    rep.sub('D8', 'b_manifest_Y', 'FAIL' if r['bad'] else 'PASS',
            '; '.join(r['bad']) if r['bad'] else f"manifest kisitli.yerel.y[] ({r['n']} oge) denetcinin kurdugu Y kumesine, zip SHA'larina, boyutlara ve desenlere esit",
            r['counts'], r['examples'])
    # XR / XS (kisitli.yerel.xr[], xs[])
    bad2, cnt2 = [], {}
    yer = man.get('kisitli', {}).get('yerel', {}) if isinstance(man.get('kisitli'), dict) else {}
    xr_m = yer.get('xr') if isinstance(yer, dict) else None
    xs_m = yer.get('xs') if isinstance(yer, dict) else None
    if not isinstance(xr_m, list) or not isinstance(xs_m, list):
        bad2.append('kisitli.yerel.xr[] / xs[] alani yok')
    else:
        xrp = {it.get('yol') for it in xr_m if isinstance(it, dict)}
        xsp = {it.get('yol') for it in xs_m if isinstance(it, dict)}
        if xrp != set(cls['XR']):
            bad2.append(f"xr[] yol kumesi yerel XR kumesine esit degil ({len(xrp)}/{len(cls['XR'])})")
        fixed_xs = {x for x in cls['XS'] if not x.startswith('runs/drive_paket_v1/')}
        if not fixed_xs <= xsp:
            bad2.append(f"xs[]'te degismeyen XS yollarindan {len(fixed_xs - xsp)} eksik")
        extra_xs = sorted(x for x in xsp if x not in set(cls['XS']))
        if extra_xs:
            bad2.append(f"xs[]'te yerelde olmayan {len(extra_xs)} yol")
        for it in xr_m:
            if isinstance(it, dict) and it.get('yol') in set(cls['XR']):
                try:
                    hh = sha256_file(ctx.repo / it['yol'])
                except Exception:
                    hh = None
                if it.get('sha256') != hh:
                    bad2.append(f"xr {it.get('yol')}: sha256 diskle esit degil")
        for it in xs_m:
            if isinstance(it, dict) and it.get('yol') in fixed_xs and it.get('sha256') is not None:
                try:
                    hh = sha256_file(ctx.repo / it['yol'])
                except Exception:
                    hh = None
                if it.get('sha256') != hh:
                    bad2.append(f"xs {it.get('yol')}: sha256 diskle esit degil")
        cnt2 = {'xr_manifest': len(xrp), 'xs_manifest': len(xsp), 'xs_yerel': len(cls['XS'])}
    rep.sub('D8', 'b_manifest_XR_XS', 'FAIL' if bad2 else 'PASS',
            '; '.join(bad2) if bad2 else "kisitli.yerel.xr[]/xs[] yerel XR/XS kumeleriyle uyumlu (runs/drive_paket_v1/** artabilir)", cnt2)


def check_manifest_y(man, Y, zip_shas, repo=None):
    """kisitli.yerel.y[] siki okuma. Y: beklenen yol kumesi; zip_shas: yol->zip girdisi SHA'si (None olabilir)."""
    bad, ex, cnt = [], [], {}
    try:
        items = man['kisitli']['yerel']['y']
    except Exception:
        items = None
    if not isinstance(items, list):
        return {'bad': ['manifestte kisitli.yerel.y[] alani yok'], 'n': 0, 'examples': [], 'counts': {}}
    paths, shabad, malformed, pbad, sizebad = [], [], [], [], []
    for k, it in enumerate(items):
        if (not isinstance(it, dict) or not isinstance(it.get('yol'), str) or not isinstance(it.get('sha256'), str) or not HEX64.match(it['sha256'])
                or not isinstance(it.get('boyut'), int) or isinstance(it.get('boyut'), bool) or not isinstance(it.get('desen'), str) or not it.get('desen')):
            malformed.append(k)
            continue
        y = it['yol']
        paths.append(y)
        if zip_shas.get(y) is not None and zip_shas[y] != it['sha256'].lower():
            shabad.append(y)
        if it['desen'] not in Y_PATTERNS or not pat_to_re(it['desen']).match(y):
            pbad.append(y)
        if repo is not None and y in Y:
            try:
                if (repo / y).stat().st_size != it['boyut']:
                    sizebad.append(y)
            except Exception:
                sizebad.append(y)
    cnt_p = Counter(paths)
    dup = [x for x, c in cnt_p.items() if c > 1]
    miss = sorted(Y - set(paths))
    extra = sorted(set(paths) - Y)
    if malformed:
        bad.append(f"{len(malformed)} oge {{yol, sha256, boyut, desen}} bicimine uymuyor")
    if miss:
        bad.append(f"{len(miss)} Y dosyasi manifestte yok")
    if extra:
        bad.append(f"manifestte Y kumesi disinda {len(extra)} yol")
    if dup:
        bad.append(f"{len(dup)} yinelenen yol")
    if shabad:
        bad.append(f"{len(shabad)} SHA uyusmazligi")
    if pbad:
        bad.append(f"{len(pbad)} ogede desen karttaki Y desenlerinden degil ya da yola uymuyor")
    if sizebad:
        bad.append(f"{len(sizebad)} ogede boyut diskle esit degil")
    for lab, lst in (('manifestte yok', miss), ('manifestte fazla', extra), ('sha farkli', shabad), ('desen', pbad), ('boyut', sizebad)):
        ex += [{'path': x, 'sorun': lab} for x in lst[:5]]
    cnt = {'Y': len(Y), 'manifest_oge': len(items), 'bulunan': len(set(paths) & Y), 'eksik': len(miss), 'fazla': len(extra),
           'sha_uyusmazligi': len(shabad), 'desen_hatasi': len(pbad), 'boyut_hatasi': len(sizebad), 'bicim_hatasi': len(malformed)}
    return {'bad': bad, 'n': len(items), 'examples': ex, 'counts': cnt}


def d8c(ctx):
    rep = ctx.rep
    card = card_shas(ctx)
    bad, rows = [], []
    for sysn in SYSTEMS:
        for z in RESTRICTED_ZIPS[sysn]:
            fp = ctx.repo / 'data_release' / z
            if not fp.is_file():
                bad.append(f"data_release/{z} yok")
                continue
            h = sha256_file(fp)
            ctx.access['hash'] += 1
            ctx.log(f"data_release/{z}", 'hash', 'XR', h)
            cv = card.get(z, set())
            if len(cv) != 1:
                bad.append(f"{z}: veri kartinda tek SHA yok ({len(cv)})")
            elif h not in cv:
                bad.append(f"{z}: SHA veri karti par. 7 ile esit degil")
            rows.append({'path': f"data_release/{z}", 'sha256': h, 'karti_ile_esit': h in cv})
    rep.sub('D8', 'c_XR_SHA', 'FAIL' if bad else 'PASS', '; '.join(bad) if bad else f"{len(rows)} XR kopyasinin SHA'si veri karti par. 7 ile esit",
            {'xr': len(rows)}, rows if not bad else [{'sorun': b} for b in bad])


def d8d(ctx, kdir, depo):
    rep = ctx.rep
    expected = {'KISITLI_OKU_BENI.md', 'SHA256SUMS.txt', depo, YEREL_ZIP} | {z for s in SYSTEMS for z in RESTRICTED_ZIPS[s]}
    have = {x.name for x in kdir.iterdir()}
    extra, missing = sorted(have - expected), sorted(expected - have)
    bad = []
    if extra:
        bad.append(f"izin listesinde olmayan {len(extra)} oge: {extra[:6]}")
    if missing:
        bad.append(f"eksik {len(missing)} oge: {missing[:6]}")
    zips = sorted(x for x in expected if x.endswith('.zip'))
    sb = ctx.read_pkg('KISITLI_tam_veri/SHA256SUMS.txt')
    if sb is None:
        bad.append('SHA256SUMS.txt yok')
    else:
        ent, dup = parse_sums(sb.decode('utf-8', errors='replace'))
        if set(ent) != set(zips):
            bad.append(f"SHA256SUMS {len(ent)} zip listeliyor, beklenen bes: {sorted(set(zips) ^ set(ent))[:6]}")
        for z, h in ent.items():
            if z in ctx.kzip_sha and ctx.kzip_sha[z] != h:
                bad.append(f"{z}: SHA256SUMS SHA'si diskle farkli")
        if dup:
            bad.append('SHA256SUMS yinelenen satir')
    rep.sub('D8', 'd_kisitli_izin_listesi', 'FAIL' if bad else 'PASS',
            '; '.join(bad) if bad else 'kisitli klasor izin listesine uyuyor; SHA256SUMS bes zip listeliyor ve diskle esit',
            {'oge': len(have), 'fazla': len(extra), 'eksik': len(missing)})


def d8e(ctx, kdir, depo):
    rep = ctx.rep
    man, nodes, strings = d8_manifest(ctx)
    if man is None:
        rep.sub('D8', 'e_manifest_zip_SHA', 'FAIL', 'manifest okunamadi')
        return
    zips = sorted([depo, YEREL_ZIP] + [z for s in SYSTEMS for z in RESTRICTED_ZIPS[s]])
    top = man.get('kisitli_zip_sha256')
    sub = man.get('kisitli', {}).get('zip_sha256') if isinstance(man.get('kisitli'), dict) else None
    bad = []
    if not isinstance(top, dict):
        bad.append('manifestte ust duzey kisitli_zip_sha256 alani yok')
        top = {}
    for z in zips:
        h = ctx.kzip_sha.get(z)
        if h is None:
            bad.append(f"{z}: diskte yok")
            continue
        if top.get(z) is None:
            bad.append(f"{z}: kisitli_zip_sha256'da yok")
        elif str(top[z]).lower() != h:
            bad.append(f"{z}: kisitli_zip_sha256 SHA'si diskle farkli")
        if isinstance(sub, dict) and sub.get(z) is not None and str(sub[z]).lower() != h:
            bad.append(f"{z}: kisitli.zip_sha256 SHA'si diskle farkli")
    extra = sorted(set(top) - set(zips))
    if extra:
        bad.append(f"kisitli_zip_sha256'da beklenmeyen ad: {extra[:4]}")
    rep.sub('D8', 'e_manifest_zip_SHA', 'FAIL' if bad else 'PASS',
            '; '.join(bad) if bad else 'manifest kisitli_zip_sha256 bes kisitli zipin SHA-256 degerini tasiyor ve diskle esit', {'zip': len(zips)})


def parse_partial(s):
    if not s:
        return None
    out = {}
    s = s.strip()
    if '=' in s or ':' in s:
        for part in re.split(r'[;|]', s):
            part = part.strip()
            if not part:
                continue
            k, v = re.split(r'[=:]', part, 1)
            out[k.strip().lower()] = {int(x) for x in re.split(r'[,\s]+', v.strip()) if x}
        for sy in SYSTEMS:
            out.setdefault(sy, set())
        return out
    g = {int(x) for x in re.split(r'[,\s]+', s) if x}
    return {sy: set(g) for sy in SYSTEMS}


def run_audit(pkg, commit, out, repo=None, partial=None, profile=None):
    P = copy.deepcopy(DEFAULT_P)
    prof_sha = None
    if profile:
        pb = Path(profile).read_bytes()
        prof_sha = sha256_bytes(pb)
        P.update(json.loads(pb.decode('utf-8')))
    repo = Path(repo) if repo else Path(__file__).resolve().parents[1]
    od = os.path.normcase(str(Path(out).resolve()))
    ad = os.path.normcase(str((repo / 'runs' / 'drive_paket_v1').resolve()))
    if not (od == ad or od.startswith(ad + os.sep)):
        raise ValueError(f"--out yalniz {repo / 'runs' / 'drive_paket_v1'} altinda olabilir (denetci gunlukleri XS alanina yazilir)")
    ctx = Ctx(pkg, commit, repo, P, parse_partial(partial) if isinstance(partial, str) else partial)
    t0 = time.time()
    load_release_and_maps(ctx)
    # commit once cozulmeli (git show icin); D0 icinde dogrulanir
    r = subprocess.run(['git', '-c', 'safe.directory=*', '-C', str(ctx.repo), 'rev-parse', '--verify', commit + '^{commit}'], capture_output=True, text=True)
    ctx.commit = r.stdout.strip() if r.returncode == 0 else commit
    load_maps(ctx)
    build_table(ctx)
    get_archives(ctx)
    steps = [('D0', d0), ('D1', d1), ('D2', d2), ('D345', d345_k2), ('D4g', d4_g), ('D5rest', d5_rest), ('D6', d6),
             ('D6root', d6_root), ('D5pkg', d5_pkg_texts), ('D8', d8)]
    for nm, fn in steps:
        try:
            fn(ctx)
        except Exception as e:  # noqa
            tb = traceback.extract_tb(e.__traceback__)[-1]
            cid = {'D345': 'D3', 'D4g': 'D4', 'D5rest': 'D5', 'D6root': 'D6', 'D5pkg': 'D5'}.get(nm, nm)
            if cid not in ctx.rep.checks:
                ctx.rep.check(cid, nm)
            ctx.rep.sub(cid, f"istisna_{nm}", 'FAIL', f"denetci istisnasi {type(e).__name__} (satir {tb.lineno})")
    rep = ctx.rep
    rep.check('D7', 'Oz sinama')
    rep.sub('D7', 'ayri_dosya', 'SKIP', 'oz sinama selftest_audit_drive_paket.py ile kosulur; cikti runs/drive_paket_v1/selftest_r<N>.txt')
    rep.skipped_parts = [s for s in rep.skipped_parts if not s.startswith('D7.')]
    rep.finalize()
    order = ['D0', 'D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D8', 'D7']
    checks = OrderedDict((k, rep.checks[k]) for k in order if k in rep.checks)
    fails = [k for k, c in checks.items() if c['status'] == 'FAIL' and k != 'D7']
    if fails:
        verdict = 'FAIL'
    elif ctx.partial is not None or rep.skipped_parts:
        verdict = 'PASS_PARTIAL'
    else:
        verdict = 'PASS'
    me = Path(__file__).resolve()
    st = me.parent / 'selftest_audit_drive_paket.py'
    report = {
        'denetci': {'ad': 'audit_drive_paket.py', 'surum': TOOL_VERSION, 'sha256': sha256_file(me),
                    'selftest_sha256': sha256_file(st) if st.is_file() else None,
                    'python': sys.version.split()[0]},
        'girdi': {'pkg': str(ctx.pkg), 'commit_arg': commit, 'commit': ctx.commit, 'repo': str(ctx.repo),
                  'kip': 'KISMI' if ctx.partial is not None else 'TAM',
                  'kismi_grup_kapsami': ({k: sorted(v) for k, v in ctx.partial.items()} if ctx.partial is not None else None),
                  'kismi_kip_notu': ("D1, D4 ve D5(b) beklenen-grup kapsami listeye daraltildi; K2 turevleri listedeki gruplarin satirlariyla, "
                                     "K2b turevleri butun gruplarla beklenir; D5(a)/(c) yasakli (test/kal) kumeleri daraltilmaz.") if ctx.partial is not None else None,
                  'profil': ('varsayilan (kart degerleri)' if not prof_sha else f"ozel profil sha256={prof_sha} (yalniz oz sinama)")},
        'karar': verdict,
        'kontroller': checks,
        'atlanan_kisimlar': rep.skipped_parts,
        'sistem_bolme_ozeti': {s: dict(Counter(ctx.split[s].values())) for s in SYSTEMS},
        'constants_anahtar_listeleri': getattr(ctx, 'constants_keys', {}),
        'git_dosya_sha': getattr(ctx, 'git_file_list', []),
        'erisim_ozeti': dict(ctx.access),
        'hijyen': "Test satirlari icin yalniz kimlik/konum/sayim yazildi; deger basilmadi. features_primary/join_table/strata_ids/birlesik attack_log acilmadi (yalniz SHA). "
                  "KISITLI zip'ler acilmadi (yalniz SHA). K2 ebeveyn test satirlari yalniz ayristirildi ve sayildi.",
        'notlar': ctx.notes,
        'sure_s': round(time.time() - t0, 1),
    }
    outd = Path(out)
    outd.mkdir(parents=True, exist_ok=True)
    logp = outd / 'audit_access_log.jsonl'
    logp.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in ctx.accesslog), encoding='utf-8')
    report['erisim_gunlugu'] = {'dosya': 'audit_access_log.jsonl', 'kayit': len(ctx.accesslog), 'sha256': sha256_file(logp),
                                'roller': dict(Counter(r['rol'] for r in ctx.accesslog))}
    (outd / 'audit.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--pkg', required=True)
    ap.add_argument('--commit', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--repo', default=None)
    ap.add_argument('--allow-partial-groups', default=None, dest='partial')
    ap.add_argument('--profile', default=None)
    a = ap.parse_args(argv)
    try:
        rp = run_audit(a.pkg, a.commit, a.out, a.repo, a.partial, a.profile)
    except ValueError as e:
        print(f"DURDU: {e}")
        return 3
    print(f"karar: {rp['karar']} (kip {rp['girdi']['kip']})")
    for k, c in rp['kontroller'].items():
        print(f"  {k} {c['status']}: {c['title']} - {c['reason'][:160]}")
    return {'PASS': 0, 'FAIL': 1, 'PASS_PARTIAL': 2}.get(rp['karar'], 1)


if __name__ == '__main__':
    sys.exit(main())
