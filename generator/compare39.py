# IEEE39 makine kabulü (plan §6.2, F0): iki KOD SINAMASI klasörünü karşılaştırır (TDS koşmaz; gen_core39 içe aktarılmaz) ve pip freeze farkını raporlar.
#   python compare39.py <yeni klasör (ör. runs/ieee39_codetest_mk<k>)> <referans klasör (runs/ieee39_codetest_v2)> [--out DOSYA]
#   → <yeni>/compare_v2.json (anahtar `pass`; talimat §1 bu dosyadaki `pass`'e bakar). Çıkış 0 = geçti, 1 = kaldı.
# Karşılaştırma kuralı (plan §6.2, D-3):
#   1) AYRIK alanlar BİREBİR: dizgeler, tam sayılar, mantıksal değerler, None; ayrıca kayan olsa da `tc`, `cct_lo`, `cct_hi`, `h`, `trip_delay_ms` (CCT sınırları ve deneme
#      süreleri ayrık sonucun parçasıdır). Test bayrakları (`pass_` vb.), etiketler, res/exit/crit_gen/cct_status birebir; anahtar kümeleri ve satır sayıları birebir.
#   2) `r_N` (özellik dosyaları): göreli fark ≤ 1e-8 (S5a emsali; S5a yalnız r_N'yi muaf tuttu).
#   3) DİĞER kayan alanlar (maxdev, v_fault, w_end, z, x_hat, J … ): *** S6 GATE'İNDE AÇIKÇA SINIFLANDIRILACAK YENİ KURAL (plan §6.2: "yeni bir kuraldır") ***
#      öneri uygulanır: bit düzeyinde aynı; değilse göreli fark ≤ 1e-8 (ve 1) maddesi gereği ayrık sonuç değişmemiş olmalı). Bit düzeyinde aynı olanlar ve
#      yalnız tolerans içinde kalanlar ayrı sayılır; tolerans aşımı kalır. Göreli fark = |a − b| / max(|a|, |b|) (ikisi de 0 ise 0; NaN = NaN eşit).
# Ortam: referansla birebir olması gerekenler manifestte python, andes, numpy ve çekirdek/vaka/bölme/şema SHA'ları; pip freeze'de andes, numpy, scipy, kvxopt sürümleri.
#   Öteki manifest farkları (platform, cpu, nproc, generator_version = code_test39.py sürümü …) ve öteki paket farkları BİLGİDİR (D-4: işletim sistemi ailesi yalnız öneri).
import os, sys, json, math, re
import numpy as np

REL_RN, REL_OTHER = 1e-8, 1e-8
EXACT_FLOAT_NAMES = {'tc', 'cct_lo', 'cct_hi', 'h', 'trip_delay_ms'}
JSONL = ['s1_cct.jsonl', 's1_flat.jsonl', 's1_refine_forced.jsonl', 's6_settle.jsonl', 't13_runs.jsonl', 't13_repro.jsonl', 't15_probes.jsonl', 't15_runs.jsonl', 'ba1_feas.jsonl', 'ba7_acec.jsonl']
NPZ = ['features_codetest_primary.npz', 'features_codetest_secondary.npz']
MANIFEST_REQUIRED = ['gen_core39_sha', 'source_core_sha', 'case_sha', 'split_sha', 'split_seed', 'feature_schema_sha', 'seed', 'kappa', 'theta', 'theta_s', 'xf', 'python', 'andes', 'numpy']
PIP_CRITICAL = ['andes', 'numpy', 'scipy', 'kvxopt']
REPORT_SKIP = {'manifest', 'wall_s_this_session', 'proc_plan', 'max_worker_rss_gb', 'max_worker_private_gb', 'worker_blas'}

class Acc:
    """Bir dosya için karşılaştırma sayaçları."""
    def __init__(self): self.n = 0; self.nd = 0; self.discrete = []; self.rn = dict(n=0, bit=0, within=0, over=0, max_rel=0.0); self.oth = dict(n=0, bit=0, within=0, over=0, max_rel=0.0); self.over_examples = []
    def disc(self, path, a, b):
        self.n += 1; self.nd += 1
        if len(self.discrete) < 20: self.discrete.append(dict(path=path, new=repr(a)[:80], ref=repr(b)[:80]))
    def flt(self, path, a, b, kind):
        self.n += 1; d = self.rn if kind == 'r_N' else self.oth; d['n'] += 1; tol = REL_RN if kind == 'r_N' else REL_OTHER
        if (isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b)) or a == b: d['bit'] += 1; return
        rel = abs(a - b) / max(abs(a), abs(b)) if not (math.isnan(a) or math.isnan(b)) else float('inf'); d['max_rel'] = max(d['max_rel'], rel)
        if rel <= tol: d['within'] += 1
        else:
            d['over'] += 1
            if len(self.over_examples) < 10: self.over_examples.append(dict(path=path, kind=kind, new=a, ref=b, rel=rel))
    def ok(self): return self.nd == 0 and self.rn['over'] == 0 and self.oth['over'] == 0
    def out(self):
        return dict(n_compared=self.n, discrete_mismatches=self.nd, discrete_examples=self.discrete, r_N=self.rn, other_float=self.oth, float_over_tol_examples=self.over_examples, ok=self.ok())

def is_num(x): return isinstance(x, (int, float)) and not isinstance(x, bool)
def cmp(a, b, path, acc, name=''):
    """Özyinelemeli karşılaştırma; `name` kayan değerin alan adıdır (liste elemanlarında üst alan adı)."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b: acc.disc(f'{path}/{k}', a.get(k, '<yok>'), b.get(k, '<yok>')); continue
            cmp(a[k], b[k], f'{path}/{k}', acc, k)
    elif isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b): acc.disc(f'{path}[len]', len(a), len(b)); return
        for i, (x, y) in enumerate(zip(a, b)): cmp(x, y, f'{path}[{i}]', acc, name)
    elif is_num(a) and is_num(b) and (isinstance(a, float) or isinstance(b, float)):
        if name in EXACT_FLOAT_NAMES:
            if a == b or (math.isnan(a) and math.isnan(b)): acc.n += 1
            else: acc.disc(path, a, b)
        else: acc.flt(path, float(a), float(b), 'r_N' if name == 'r_N' else 'other')
    elif type(a) == type(b) and a == b: acc.n += 1
    else: acc.disc(path, a, b)

def jl(d, n):
    p = os.path.join(d, n)
    return [json.loads(l) for l in open(p, encoding='utf-8')] if os.path.exists(p) else None
def rowkey(r): return f"{r.get('part', '')}|{r.get('key', '')}"
def group(rows):
    out = {}
    for r in rows: out.setdefault(rowkey(r), []).append(r)
    return out

def compare_jsonl(new, ref, name):
    a, b = jl(new, name), jl(ref, name); acc = Acc()
    if a is None and b is None: return None
    if a is None or b is None: acc.disc(name, 'var' if a is not None else 'yok', 'var' if b is not None else 'yok'); return acc.out()
    ga, gb = group(a), group(b)
    for k in sorted(set(ga) | set(gb)):
        if k not in ga or k not in gb: acc.disc(f'{name}:{k}', 'var' if k in ga else 'yok', 'var' if k in gb else 'yok'); continue
        cmp(ga[k], gb[k], k, acc)
    return acc.out()

def compare_npz(new, ref, name):
    pa, pb = os.path.join(new, name), os.path.join(ref, name); acc = Acc()
    if not os.path.exists(pa) and not os.path.exists(pb): return None
    if not (os.path.exists(pa) and os.path.exists(pb)): acc.disc(name, 'var' if os.path.exists(pa) else 'yok', 'var' if os.path.exists(pb) else 'yok'); return acc.out()
    with np.load(pa, allow_pickle=True) as fa, np.load(pb, allow_pickle=True) as fb:
        if sorted(fa.files) != sorted(fb.files): acc.disc('sütunlar', sorted(fa.files), sorted(fb.files)); return acc.out()
        for col in fa.files:
            x, y = fa[col], fb[col]
            if x.shape != y.shape: acc.disc(f'{col}[shape]', x.shape, y.shape); continue
            if x.dtype == object or y.dtype == object:
                for i, (u, v) in enumerate(zip(x.ravel(), y.ravel())): cmp_arr(np.asarray(u), np.asarray(v), f'{col}[{i}]', acc, col)
            else: cmp_arr(x, y, col, acc, col)
    return acc.out()

def cmp_arr(x, y, path, acc, name):
    if x.shape != y.shape: acc.disc(f'{path}[shape]', x.shape, y.shape); return
    if x.dtype.kind == 'f' or y.dtype.kind == 'f':
        x, y = x.astype(float).ravel(), y.astype(float).ravel(); same = (x == y) | (np.isnan(x) & np.isnan(y)); kind = 'r_N' if name == 'r_N' else 'other'; d = acc.rn if kind == 'r_N' else acc.oth
        d['n'] += len(x); d['bit'] += int(same.sum()); acc.n += len(x); idx = np.flatnonzero(~same)
        if len(idx):
            xa, ya = x[idx], y[idx]; nanmix = np.isnan(xa) | np.isnan(ya); rel = np.where(nanmix, np.inf, np.abs(xa - ya) / np.maximum(np.abs(xa), np.abs(ya))); tol = REL_RN if kind == 'r_N' else REL_OTHER
            fin = rel[np.isfinite(rel)]; d['max_rel'] = max(d['max_rel'], float(fin.max()) if len(fin) else 0.0, float('inf') if (~np.isfinite(rel)).any() else 0.0)
            d['within'] += int((rel <= tol).sum()); d['over'] += int((rel > tol).sum())
            for j in np.flatnonzero(rel > tol)[:3]:
                if len(acc.over_examples) < 10: acc.over_examples.append(dict(path=f'{path}[{idx[j]}]', kind=kind, new=float(xa[j]), ref=float(ya[j]), rel=float(rel[j])))
    else:
        acc.n += int(x.size)
        if not np.array_equal(x, y): acc.disc(path, f'dtype {x.dtype}', f'dtype {y.dtype}')

def pip_pkgs(d):
    p = os.path.join(d, 'env_pip_freeze.txt')
    if not os.path.exists(p): return None
    pk = {}
    for l in open(p, encoding='utf-8', errors='replace'):
        l = l.strip()
        if not l or l.startswith(('#', '-e', '-')) or ' @ ' in l: continue                 # yerel/düzenlenebilir kurulumlar makineye özgüdür
        m = re.match(r'([A-Za-z0-9_.\-]+)==(.+)', l)
        if m: pk[m.group(1).lower().replace('_', '-')] = m.group(2)
    return pk

def main():
    pos = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(pos) < 2: sys.exit(__doc__ if __doc__ else 'kullanım: compare39.py <yeni> <referans> [--out DOSYA]')
    new, ref = os.path.normcase(os.path.realpath(pos[0])), os.path.normcase(os.path.realpath(pos[1]))
    if new == ref: sys.exit('yeni ve referans klasör aynı olamaz')
    out_path = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.join(pos[0], 'compare_v2.json')
    out = dict(new=new, ref=ref, rules=dict(discrete='birebir (dizge/tam sayı/mantıksal/None; ayrıca tc, cct_lo, cct_hi, h, trip_delay_ms)', r_N_rel=REL_RN,
                                              other_float=f'S6 GATE\'İNDE SINIFLANDIRILACAK YENİ KURAL (öneri): bit düzeyinde aynı, değilse göreli ≤ {REL_OTHER}', rel_definition='|a−b| / max(|a|,|b|)'))
    files = {}
    for n in JSONL: files[n] = compare_jsonl(new, ref, n)
    for n in NPZ: files[n] = compare_npz(new, ref, n)
    sa = os.path.join(new, 'split_assignment.json'); sb = os.path.join(ref, 'split_assignment.json')
    files['split_assignment.json'] = dict(ok=os.path.exists(sa) and os.path.exists(sb) and open(sa, 'rb').read() == open(sb, 'rb').read(), note='bayt bayt')
    ra, rb = (json.load(open(os.path.join(d, 'report.json'), encoding='utf-8')) if os.path.exists(os.path.join(d, 'report.json')) else None for d in (new, ref)); acc = Acc()
    if ra is None or rb is None: acc.disc('report.json', 'var' if ra else 'yok', 'var' if rb else 'yok')
    else:
        for k in sorted((set(ra) | set(rb)) - REPORT_SKIP): cmp(ra.get(k, '<yok>'), rb.get(k, '<yok>'), k, acc, k)
    files['report.json'] = acc.out(); files['report.json']['note'] = 'manifest, wall_s_this_session, proc_plan, max_worker_*, worker_blas hariç'
    out['files'] = {k: v for k, v in files.items() if v is not None}
    out['files_not_in_either'] = [k for k, v in files.items() if v is None]
    ma, mb = (json.load(open(os.path.join(d, 'manifest.json'), encoding='utf-8')) if os.path.exists(os.path.join(d, 'manifest.json')) else {} for d in (new, ref))
    req = {k: dict(new=ma.get(k), ref=mb.get(k), equal=(ma.get(k) == mb.get(k) and k in ma)) for k in MANIFEST_REQUIRED}
    out['manifest'] = dict(required=req, required_ok=all(v['equal'] for v in req.values()), informational_diff={k: [ma.get(k), mb.get(k)] for k in sorted(set(ma) | set(mb)) if k not in MANIFEST_REQUIRED and ma.get(k) != mb.get(k)})
    pa, pb = pip_pkgs(new), pip_pkgs(ref)
    if pa is None or pb is None: out['pip_freeze'] = dict(ok=False, note='env_pip_freeze.txt yok')
    else:
        crit = {k: dict(new=pa.get(k), ref=pb.get(k), equal=pa.get(k) == pb.get(k) and k in pa) for k in PIP_CRITICAL}
        diff = {k: [pa.get(k), pb.get(k)] for k in sorted(set(pa) | set(pb)) if pa.get(k) != pb.get(k)}
        out['pip_freeze'] = dict(critical=crit, critical_ok=all(v['equal'] for v in crit.values()), ok=all(v['equal'] for v in crit.values()), n_new=len(pa), n_ref=len(pb),
                                 diff_informational=diff, note='yerel/düzenlenebilir kurulumlar (-e, @) sayılmaz; kritik olmayan farklar bilgidir')
    out['all_pass_new'] = None if ra is None else ra.get('all_pass')
    ok_files = all(v['ok'] for v in out['files'].values()) and len(out['files']) > 0
    present_both = [n for n in JSONL + NPZ if (jl(new, n) is not None if n.endswith('.jsonl') else os.path.exists(os.path.join(new, n))) != (jl(ref, n) is not None if n.endswith('.jsonl') else os.path.exists(os.path.join(ref, n)))]
    out['pass'] = bool(ok_files and out['manifest']['required_ok'] and out['pip_freeze']['ok'] and ra is not None and ra.get('all_pass') is True and not present_both)
    out['pass_components'] = dict(files_ok=ok_files, manifest_required_ok=out['manifest']['required_ok'], pip_critical_ok=out['pip_freeze']['ok'], new_all_pass=ra.get('all_pass') if ra else None, file_presence_mismatch=present_both)
    tot = dict(discrete=sum(v.get('discrete_mismatches', 0) for v in out['files'].values()), r_N_max_rel=max([v['r_N']['max_rel'] for v in out['files'].values() if 'r_N' in v] + [0.0]),
               other_float_max_rel=max([v['other_float']['max_rel'] for v in out['files'].values() if 'other_float' in v] + [0.0]),
               other_float_not_bitwise=sum(v['other_float']['within'] + v['other_float']['over'] for v in out['files'].values() if 'other_float' in v))
    out['summary'] = tot; out['verdict'] = ('PASS' if out['pass'] else 'FAIL') + f" (ayrık fark {tot['discrete']}, r_N en büyük göreli {tot['r_N_max_rel']:.3g}, öteki kayan en büyük göreli {tot['other_float_max_rel']:.3g})"
    json.dump(out, open(out_path, 'w', encoding='utf-8'), indent=1, default=str)
    print(json.dumps(dict(verdict=out['verdict'], pass_components=out['pass_components'], summary=tot, out=out_path), indent=1, default=str)); sys.exit(0 if out['pass'] else 1)

if __name__ == '__main__': main()
