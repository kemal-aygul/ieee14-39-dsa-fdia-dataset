# M1-a Adım 0 (koşu kartı §5.2, §4.2 madde 4): train/val DSA kayıtları için h(x̂)'in 26 enjeksiyonu ve P̂_1.
# ANDES ortamında çalışır (gen_core ANDES'i içe aktarır); scikit-learn gerekmez.
#   python m1a_derive_h.py --splits train,val --approved [--out DIR]   → <out>/derived_h_trainval.npz (gerçek koşu; --approved zorunlu)
#   python m1a_derive_h.py --splits train --out runs/m1_dsa_v1_dry_X   → kuru koşu / kod sınaması (yalnız eğitim grupları)
# Test ve cal gruplarının kayıt dosyaları hiçbir yolda açılmaz. points.json OKUNMAZ: DSA kayıtları (pidx ≤ 4) topology_id == 'base' olmalıdır ve
# taban topolojide u = 1'dir (gate N6). Gerçek koşuda (val bölmesi dahilse) val kaydı açılmadan ÖNCE koşu onay eki denetlenir.
#
# KOŞU ONAY EKİ ŞEMASI (on_kayit/EK_M1a_KOSU_ONAYI.json; m1a_derive_h.py ve m1a_dsa.py aynı şemayı okur):
#   {"kod_sha256": {"m1a_derive_h.py": sha, "m1a_dsa.py": sha, "audit_m1a.py": sha, "code_test_m1a.py": sha, "gen_core.py": sha},   # beşi de zorunlu
#    "kart_sha256": sha,                                  # dondurulmuş EK_M1a_KOSU_KARTI.md
#    "pip_freeze_sha256": {"m1": sha, "andes": sha},      # sha = SHA-256(`python -m pip freeze` çıktısı, UTF-8); her ortam kendi yorumlayıcısıyla
#    "kodtest_rapor_sha256": sha,                         # runs/m1a_codetest/report.json
#    "sorumlu": str, "donanim": str, "kullanici_onay_tarihi": str}
import os, sys, json, time, hashlib, glob, numpy as np
import gen_core as g

ROOT = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(ROOT, '..'))
RUNS = os.path.join(PROJ, 'runs')
LOCK_PATH = os.path.join(PROJ, 'on_kayit', 'analiz_kumesi_kilidi_ieee14.json')
SA_LOCK_PATH = os.path.join(PROJ, 'on_kayit', 'analiz_kumesi_kilidi_ieee14_ek_Sa.json')
SA_DIR = os.path.join(RUNS, 'static_a_0411896d')
MAIN_SPLIT = os.path.join(RUNS, 'full_v1', 'split_assignment.json')
EXT_SPLIT = os.path.join(PROJ, 'on_kayit', 'split_assignment_ext.json')
ANNEX_PATH = os.path.join(PROJ, 'on_kayit', 'EK_M1a_KOSU_ONAYI.json')
CARD_PATH = os.path.join(PROJ, 'on_kayit', 'EK_M1a_KOSU_KARTI.md')
CARD_SHA = '52d96aac7e674ce3c1c4365a7cea9b870f858043af09aed5a3a71bd35b56b3a7'
CODE_FILES = ('m1a_derive_h.py', 'm1a_dsa.py', 'audit_m1a.py', 'code_test_m1a.py', 'gen_core.py')
GEN_CORE_SHA = '2dae164122cc640cf3e27962eae704a1818cbe0f555df1c3c29ac5d7de808829'
LOCK_SHA = 'e9f2826625a7233d9403f0666a7ec654088cc34947628d66b7227e2f57fc6cf7'
SA_LOCK_SHA = '487ddb24149c45c00d0469e18ddeea821714486126407d58601f216143eb38fd'
MAIN_SPLIT_SHA = 'd7838a87589fd137fbaa03b21bb8256cc6b9410949343ffd7432d154f474399f'
EXT_SPLIT_SHA = 'a3b6fd0d8ef3be812b24acef1f52929bdc61119159332073042572d763976dd5'
NB, REF, B7 = g.NB, g.REF, g.B7
# 26 enjeksiyon sırası: önce 13 P (bara 7 hariç, bara sırasıyla), sonra 13 Q. P̂_1 = h dizini NB + REF (bara 1 P).
INJ_BUSES = [b for b in range(NB) if b != B7]

class StopRun(Exception): pass

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jload(p):
    with open(p, encoding='utf-8') as f: return json.load(f)
def argval(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)

def build_parser_free_args():
    splits = tuple(sorted(argval('--splits', 'train,val').split(',')))
    out = os.path.abspath(argval('--out', os.path.join(RUNS, 'm1_dsa_v1')))
    return splits, out

class Ctx:
    """Çıktı klasörü ve izinli bölmeler; her dosya erişimi access_log.jsonl'a yazılır (kart §4.2 madde 5)."""
    def __init__(self, out, allowed):
        self.out = out; self.allowed = set(allowed); os.makedirs(out, exist_ok=True)
    def P(self, n): return os.path.join(self.out, n)
    def alog(self, **kw):
        g.jsonl_append(self.P('access_log.jsonl'), dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), step='derive_h', **kw))
    def runlog(self, event, **kw):
        g.jsonl_append(self.P('run_log.jsonl'), dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), pid=os.getpid(), step='derive_h', event=event, **kw))
    def stop(self, reason, **kw):
        self.runlog('stop', reason=reason, **kw); raise StopRun(f'DURDU: {reason} {kw}')

def logfile(ctx, p, kind):
    """Açılan her dosya path + SHA-256 + tür ile access_log.jsonl'a yazılır (kart §4.2 madde 5)."""
    h = sha(p); ctx.alog(path=os.path.relpath(p, PROJ).replace(os.sep, '/'), sha256=h, kind=kind); return h

def pip_freeze():
    import subprocess
    try: return subprocess.run([sys.executable, '-m', 'pip', 'freeze'], capture_output=True, text=True, timeout=120).stdout
    except Exception as e: return f'pip freeze alınamadı: {e}'

def check_annex(ctx):
    """Gerçek koşu (val dahil): val kaydı açılmadan ÖNCE onay eki; eksik ya da uyuşmayan her şey durdurur (fail-closed)."""
    if not os.path.exists(ANNEX_PATH): ctx.stop('onay eki yok: on_kayit/EK_M1a_KOSU_ONAYI.json')
    ah = logfile(ctx, ANNEX_PATH, 'onay eki'); A = jload(ANNEX_PATH); bad = []
    for k in ('kod_sha256', 'kart_sha256', 'pip_freeze_sha256', 'kodtest_rapor_sha256', 'sorumlu', 'donanim', 'kullanici_onay_tarihi'):
        if k not in A: bad.append('eksik alan: ' + k)
    code = A.get('kod_sha256') or {}
    for f in CODE_FILES:
        if f not in code: bad.append('kod_sha256 eksik: ' + f)
    for f in CODE_FILES:                                      # beş kod dosyası da yeniden hesaplanır (kod gate N10)
        if code.get(f) != logfile(ctx, os.path.join(ROOT, f), 'kod (onay eki SHA denetimi)'): bad.append('kod_sha256: ' + f)
    if code.get('gen_core.py') != GEN_CORE_SHA: bad.append('kod_sha256: gen_core.py (dondurulmuş değer)')
    rep = os.path.join(RUNS, 'm1a_codetest', 'report.json')
    if not os.path.exists(rep) or A.get('kodtest_rapor_sha256') != logfile(ctx, rep, 'kod sınaması raporu'): bad.append('kodtest_rapor_sha256')
    fr = pip_freeze()
    if 'andes==' not in fr: bad.append('pip freeze boş ya da alınamadı (kod gate N11)')
    if A.get('kart_sha256') != CARD_SHA or logfile(ctx, CARD_PATH, 'dondurulmuş koşu kartı') != CARD_SHA: bad.append('kart_sha256')
    if (A.get('pip_freeze_sha256') or {}).get('andes') != hashlib.sha256(fr.encode()).hexdigest(): bad.append('pip_freeze_sha256.andes')
    if bad: ctx.stop('SHA: onay eki uyuşmuyor', alanlar=bad)
    ctx.runlog('annex_ok', annex_sha256=ah); return ah

def check_inputs(ctx):
    """SHA denetimleri: gen_core, kilitler, bölme otorite dosyaları; durdurur. Okunan her dosya günlüğe yazılır."""
    if logfile(ctx, os.path.join(ROOT, 'gen_core.py'), 'kod (SHA denetimi)') != GEN_CORE_SHA: ctx.stop('SHA: gen_core.py değişmiş')
    if logfile(ctx, LOCK_PATH, 'ana kilit') != LOCK_SHA: ctx.stop('SHA: ana kilit değişmiş')
    if logfile(ctx, SA_LOCK_PATH, 'kilit eki Sa (static_a_files okundu)') != SA_LOCK_SHA: ctx.stop('SHA: kilit eki Sa değişmiş')
    if logfile(ctx, MAIN_SPLIT, 'bölme otoritesi: yalnız group_id/split okundu') != MAIN_SPLIT_SHA or        logfile(ctx, EXT_SPLIT, 'bölme otoritesi: yalnız group_id/split okundu') != EXT_SPLIT_SHA: ctx.stop('SHA: bölme otorite dosyası değişmiş')
    return jload(SA_LOCK_PATH)['static_a_files']

def group_splits(ctx):
    """constants.json group_splits; otorite dosyalarından yalnız group_id ve split okunur (N16); çapraz kontrol."""
    logfile(ctx, os.path.join(SA_DIR, 'constants.json'), 'meta (SHA kilitte yok)')
    C = jload(os.path.join(SA_DIR, 'constants.json'))
    gs = {int(k): v for k, v in C['group_splits'].items()}
    auth = {}
    for p in (MAIN_SPLIT, EXT_SPLIT):
        for e in jload(p): auth[int(e['group_id'])] = e['split']        # kâhin alanları (alpha, lj) alınmaz
    if auth != gs: ctx.stop('bölme uyuşmazlığı: constants.json ≠ otorite dosyaları')
    logfile(ctx, os.path.join(SA_DIR, 'records_index.jsonl'), 'meta (kilit eki Sa)')
    idx = {}
    for line in open(os.path.join(SA_DIR, 'records_index.jsonl'), encoding='utf-8'):
        e = json.loads(line); idx[int(e['group_id'])] = e
    if len(idx) != 120 or any(idx[k]['split'] != gs[k] for k in gs): ctx.stop('bölme uyuşmazlığı: records_index.jsonl')
    return gs, idx

def open_records(ctx, gid, gs, idx, locked):
    """Bölme kilidi: yalnız izinli bölmenin kayıt dosyası açılır; aksi hâlde dosya AÇILMADAN durur."""
    sp = gs[gid]
    if sp not in ctx.allowed: ctx.stop('test/cal ya da izinsiz bölme kayıt dosyası açma girişimi', group_id=gid, split=sp)
    fn = f'records_g{gid}.npz'; p = os.path.join(SA_DIR, fn)
    s = sha(p)
    if s != locked[fn] or s != idx[gid]['sha256']: ctx.stop('SHA: kayıt dosyası kilit eki Sa ile uyuşmuyor', file=fn)
    ctx.alog(path=os.path.relpath(p, PROJ).replace(os.sep, '/'), sha256=s, kind=f'records:{sp}')
    d = np.load(p, allow_pickle=False)
    # yalnız gereken alanlar okunur (npz tembel); kâhin alanlarına (z_clean, h_true, x_true, a, mask_true ...) dokunulmaz
    rec = {k: d[k] for k in ('record_id', 'op_id', 'group_id', 'split', 'pidx', 'c_A', 'dos', 'se_code', 'topology_id', 'x_hat')}
    if set(rec['split'].tolist()) != {sp} or set(rec['group_id'].tolist()) != {gid}: ctx.stop('bölme uyuşmazlığı: kayıt içi split/group_id', file=fn)
    return rec

def main():
    splits, out = build_parser_free_args()
    if not set(splits) <= {'train', 'val'}: sys.exit('--splits yalnız train ve/veya val olabilir')
    if 'val' in splits and '--approved' not in sys.argv:
        sys.exit("val kayıtları için --approved gerekir (gerçek koşu; kuru koşuda --splits train)")
    ctx = Ctx(out, splits)
    dst = ctx.P('derived_h_trainval.npz')
    if os.path.exists(dst): sys.exit(f'çıktı zaten var (silinmez): {dst}')
    ctx.runlog('start', splits=list(splits), gen_core_sha=GEN_CORE_SHA)
    if 'val' in splits or '--approved' in sys.argv: check_annex(ctx)      # val kaydı açılmadan ÖNCE
    locked = check_inputs(ctx)
    gs, idx = group_splits(ctx)
    rec_all = []; t0 = time.time()
    for gid in sorted(k for k in gs if gs[k] in ctx.allowed):
        rec = open_records(ctx, gid, gs, idx, locked)
        keep = (rec['c_A'] == 0) & (rec['dos'] == 0) & (rec['se_code'] == 'ok') & (rec['pidx'] <= 4)
        if np.any(keep & (rec['topology_id'] != 'base')): ctx.stop('DSA kaydı taban topolojide değil', group_id=gid)
        rec_all.append({k: v[keep] for k, v in rec.items()})
    cat = {k: np.concatenate([r[k] for r in rec_all]) for k in rec_all[0]}
    n = len(cat['record_id'])
    # DSA kayıtları (pidx ≤ 4) taban topolojidedir (yukarıda topology_id == 'base' denetlendi) ⇒ u = 1; points.json okunmaz (N6)
    u1 = np.ones(g.NL)
    inj = np.empty((n, 2 * len(INJ_BUSES))); p1 = np.empty(n)
    for i in range(n):
        hv = g.hx(cat['x_hat'][i].astype(float), u1)
        inj[i] = np.r_[hv[NB + np.array(INJ_BUSES)], hv[2 * NB + np.array(INJ_BUSES)]]
        p1[i] = hv[NB + REF]
    if not (np.all(np.isfinite(inj)) and np.all(np.isfinite(p1))): ctx.stop('h çıktısında NaN/sonsuz')
    np.savez(dst, record_id=cat['record_id'], inj26=inj, p1_hat=p1, inj_buses=np.array(INJ_BUSES),
             splits=np.array(sorted(splits)), gen_core_sha=np.array(GEN_CORE_SHA))
    s = sha(dst)
    ctx.alog(path=os.path.relpath(dst, PROJ).replace(os.sep, '/'), sha256=s, kind='yazıldı: derived_h')
    ctx.runlog('done', n=int(n), sha256=s, seconds=round(time.time() - t0, 1))
    log('derived_h yazıldı', n, 'kayıt', round(time.time() - t0, 1), 's', s[:12])

if __name__ == '__main__':
    try: main()
    except StopRun as e: sys.exit(str(e))
