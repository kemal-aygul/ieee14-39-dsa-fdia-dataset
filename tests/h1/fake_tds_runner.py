# H1 TEST İSKELESİ (üretim kodu değildir; TDS koşmaz): full39.py'yi GERÇEK kaynak metniyle, ama
#   - TDS işlevleri (g.flat_run, g.probe, g.settle_run, a1_job) deterministik SAHTE işlevlerle,
#   - süreç havuzu aynı süreçte seri bir yürütücüyle,
#   - çıktı kökü verilen geçici klasör (<scratch>/runs/…; üretim runs/ klasörüne dokunmaz),
#   - grup kümesi küçük bir alt kümeyle
# çalıştırır. Amaç: tek koşu akışı ile parça + eşitleme + birleştirme akışının AYNI dosyaları ürettiğini sınamak.
#   python fake_tds_runner.py <scratch> --make-plan <plan.json> <n_makine>
#   python fake_tds_runner.py <scratch> <full39.py bayrakları …>
# Ortam: H1_FAKE_CRASH_AT="3,9" (bu süreçte n'inci sahte TDS çağrısında BrokenProcessPool), H1_CRASH_T (dondurma çökme eşiği, varsayılan 6),
#        H1_NGROUPS (alt küme boyutu: 6 | 3).
import os, sys, json, hashlib, shutil
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
os.environ['PYTHONIOENCODING'] = 'utf-8'
HERE = os.path.dirname(os.path.abspath(__file__)); REAL = os.path.normpath(os.path.join(HERE, '..', '..')); GEN = os.path.join(REAL, 'generator')
sys.path.insert(0, GEN)
import numpy as np
from concurrent.futures import Future
from concurrent.futures.process import BrokenProcessPool
import gen_core39 as g

scratch = os.path.abspath(sys.argv[1]); args = sys.argv[2:]
H = lambda *a: int(hashlib.md5('|'.join(map(str, a)).encode()).hexdigest()[:8], 16)
NG = int(os.environ.get('H1_NGROUPS', '6'))

# ---- grup alt kümesi: (bant, bölme) çeşitliliği; test bölmesi dahil
_real_split = g.split_assignment
def fake_split(seed=g.SPLIT_SEED):
    allg = _real_split(seed); out = []
    for (b, s, i) in [(0, 'train', 0), (0, 'test', 0), (1, 'train', 0), (1, 'val', 0), (2, 'train', 0), (2, 'cal', 0), (0, 'train', 1), (0, 'train', 2), (0, 'train', 3)][:NG]:   # NG=9: band 0'da 4 eğitim grubu (ilk 2'si pilot, 2'si pilot dışı)
        out.append([G for G in allg if G['band'] == b and G['split'] == s][i])
    return sorted(out, key=lambda G: G['group_id'])
g.split_assignment = fake_split

# ---- sahte TDS
_calls = [0]; _crash_at = {int(x) for x in os.environ.get('H1_FAKE_CRASH_AT', '').split(',') if x}; _kill_at = int(os.environ.get('H1_FAKE_KILL_AT', '0'))
def _tick():
    _calls[0] += 1
    if _calls[0] == _kill_at: os._exit(137)                       # süreç öldürülmesi (kill -9 benzeri): hiçbir temizlik/olay yazılmaz
    if _calls[0] in _crash_at: raise BrokenProcessPool('sahte işçi çökmesi')
def fake_flat_run(pt):
    _tick(); ok = H('flat', pt['op_id']) % 30 != 0
    return dict(limiter_changes={}, flat_exit=0, flat_dev_delta=0.0, flat_dev_omega=0.0, flat_ok=bool(ok), flat_reason='ok' if ok else 'flat_drift')
def fake_probe(pt, kappa, tcl, hstep=g.H0, delay=0.0):
    _tick(); kid = f'{kappa[0]}@{kappa[1]}'; thr = 0.10 + 0.40 * (H('thr', pt['op_id'], kid) % 1000) / 1000
    rec = dict(tc=round(tcl, 6), h=hstep, trip_delay_ms=delay * 1000)
    if hstep == g.H0 and delay == 0.0 and H('fail', pt['op_id'], kid, round(tcl, 6)) % 17 == 0:
        rec.update(res='fail', exit=-1, maxdev=float('nan'), unstable_then_fail=False, crit_gen=None, v_fault=None); return rec
    res = 'stable' if tcl < thr else 'unstable'
    rec.update(res=res, exit=0, maxdev=round(100.0 + 900.0 * (tcl > thr), 3), unstable_then_fail=False, crit_gen=[30, 31, 32, 37][H('cg', pt['op_id'], kid) % 4], v_fault=0.05)
    return rec
def fake_settle_run(key, parent, ev):
    _tick(); out = dict(key=key, event=ev, settled=True, finished=True, effect_deg=1.0, effect_w=1e-3, exit=0, win_ddeg=0.01, win_dw=1e-6, w_end=1.0, max_rel_deg=10.0, n_tds=1)
    if ev['type'] == 'loadstep': out['event_check'] = dict(event_on_grid=True, req_changed=True)
    return out
g.flat_run, g.probe, g.settle_run = fake_flat_run, fake_probe, fake_settle_run
def fake_a1(args):
    key, a = args
    return dict(key=key, op_id=a['op_id'], group_id=a['group_id'], band=a['band'], loadstep=[dict(k=0, mw=10, rule=True, valid=True, reason=None)],
                n1=[dict(line='Line_1', valid=True, reason=None, kappa_incompatible=[])])

class LazyFuture:
    """İş, sonuç istenince (as_completed sırasında) çalışır: gerçek havuza benzer şekilde sonuçlar tek tek yazılır; bir iş çökerse kalanlar hiç çalışmaz."""
    def __init__(self, fn, a): self.fn, self.a, self.done_ = fn, a, False
    def result(self):
        if not self.done_:
            try: self.val = self.fn(*self.a); self.exc = None
            except BaseException as e: self.val = None; self.exc = e
            self.done_ = True
        if self.exc is not None: raise self.exc
        return self.val
def lazy_as_completed(fs):
    for f in list(fs): yield f

class SerialExecutor:
    def __init__(self, *a, **k): pass
    def submit(self, fn, *a): return LazyFuture(fn, a)
    def map(self, fn, it): return [fn(x) for x in it]
    def shutdown(self, *a, **k): pass
    def __enter__(self): return self
    def __exit__(self, *a): return False

def prepare():
    os.makedirs(os.path.join(scratch, 'generator'), exist_ok=True); os.makedirs(os.path.join(scratch, 'on_kayit'), exist_ok=True)
    fz = os.path.join(scratch, 'on_kayit', 'ieee39_freeze.json')
    if not os.path.exists(fz):
        json.dump(dict(status='frozen', kappa_set=list(g.KAPPA_IDS), S_star=['Line_11@6', 'Line_30@25'], crash_threshold=int(os.environ.get('H1_CRASH_T', '6')), crit_gen_by_kappa={}, crit_gen_count_unit='x',
                       p_crit_frozen={}, dominance_share={}, fallback_variable_by_kappa={}), open(fz, 'w', encoding='utf-8'))
    ct = os.path.join(scratch, 'runs', 'ieee39_codetest_v2'); os.makedirs(ct, exist_ok=True)
    if not os.path.exists(os.path.join(ct, 'report.json')):
        json.dump(dict(all_pass=True, manifest=dict(gen_core39_sha=g.file_sha(os.path.join(GEN, 'gen_core39.py')))), open(os.path.join(ct, 'report.json'), 'w', encoding='utf-8'))
    shutil.copy(os.path.join(GEN, 'full39.py'), os.path.join(scratch, 'generator', 'full39.py')); shutil.copy(os.path.join(GEN, 'gen_core39.py'), os.path.join(scratch, 'generator', 'gen_core39.py'))
    v8 = g.code_version(['gen_core39.py', 'full39.py'])[:8]; arch = os.path.join(scratch, 'generator', 'v39_ext', v8); os.makedirs(arch, exist_ok=True)
    shutil.copy(os.path.join(GEN, 'full39.py'), os.path.join(arch, 'full39.py'))
    for rel in ('IEEE39_VERI_SOZLESMESI.md', 'VERI_URETIMI_TANIMLARI_IEEE39_v0.2.md', 'IEEE39_SOZLESME_DEGISIKLIK_S5.md', 'IEEE39_SOZLESME_DEGISIKLIK_S5a.md'):
        shutil.copy(os.path.join(REAL, 'on_kayit', rel), os.path.join(scratch, 'on_kayit', rel))

if args and args[0] == '--make-plan':
    out, n = args[1], int(args[2]); main_g = [G['group_id'] for G in fake_split()]
    if '--groups' in args: main_g = [int(x) for x in args[args.index('--groups') + 1].split(',')]
    ext_g = [G['group_id'] + 60 for G in fake_split(20261107)]
    mk = lambda ids: {str(k): [x for i, x in enumerate(ids) if i % n == k - 1] for k in range(1, n + 1)}
    json.dump(dict(schema='ieee39_shard_plan/1', n_machines=n, github={str(k): f'test-user-{k}' for k in range(1, n + 1)}, runs=dict(main=mk(main_g), ext=mk(ext_g))), open(out, 'w', encoding='utf-8'), indent=1)
    print('plan yazıldı', out); sys.exit(0)
if args and args[0] == '--f1b-groups':                                # band 0'ın pilot dışı iki eğitim grubu (F1b sınaması)
    print(','.join(str(x) for x in [G['group_id'] for G in fake_split() if G['band'] == 0 and G['split'] == 'train'][2:4])); sys.exit(0)

prepare()
SRC = os.environ.get('H1_SOURCE', os.path.join(GEN, 'full39.py'))      # varsayılan: şimdiki kod; H1_SOURCE=generator/v39_main/full39.py → H0 arşivi (H1 öncesi) ile karşılaştırma
MARK = "\nif __name__ == '__main__':\n    if '--finalize-freeze'"
src = open(SRC, encoding='utf-8').read(); i = src.index(MARK) + 1
head, tail = src[:i], src[i:]; fake_file = os.path.join(scratch, 'generator', 'full39.py')
sys.argv = [fake_file] + args
ns = {'__name__': '__main__', '__file__': fake_file}
spl0 = os.path.join(scratch, 'split_test_main.json'); json.dump(g.split_assignment(), open(spl0, 'w', encoding='utf-8'), indent=1); g.SPLIT_FILE, g.SPLIT_SHA = spl0, g.file_sha(spl0)   # ana kip alt kümesi (H1 öncesi ve sonrası kod g.SPLIT_* okur)
exec(compile(head, SRC, 'exec'), ns)
mem = dict(source='fake', free_commit_gb=64.0, commit_limit_gb=128.0, phys_gb=64.0, avail_phys_gb=48.0)
ns.update(ProcessPoolExecutor=SerialExecutor, as_completed=lazy_as_completed, mem_state=lambda: dict(mem), MEM_LIMIT_GB=60.0, a1_job=fake_a1,
          plan_nproc=lambda *a, **k: dict(nproc=2, n_by_commit=2, n_by_ram=2, nproc_cli_cap=2, rss_gb=1.0, **{k_: v for k_, v in mem.items()}))
if args and args[0] == '--caps-test':                                  # B2: compute_caps rastgele özellik sınaması (TDS yok)
    import random
    rnd = random.Random(7); n_bad = 0; trials = 0; n_final = 0
    for t in range(600):
        B = rnd.randint(200, 80000); n = rnd.randint(2, 4); T_ = rnd.randint(1, 12); cnt = [rnd.randint(1, 20) for _ in range(n)]; tot = sum(cnt)
        sh = {k: cnt[k - 1] / tot for k in range(1, n + 1)}
        pb = {k: int(B * sh[k]) for k in sh}; pc = {k: max(1, int(T_ * sh[k])) for k in sh}
        used = {k: 0 for k in sh}; cr = {k: 0 for k in sh}
        for rd in range(14):
            for k in sh:                                              # koşan makineler tavanlarına doğru ilerler (arada küçük aşma: tek iş ≤ 30 TDS)
                room = pb[k] - used[k]; used[k] += rnd.randint(0, max(0, room)) + (rnd.randint(1, 30) if rnd.random() < 0.15 else 0)
                if rnd.random() < 0.2 and cr[k] < pc[k]: cr[k] += 1
            waiting = {k: (used[k] >= pb[k] or rnd.random() < 0.3) for k in sh}
            recip = {k for k in sh if waiting[k] and rnd.random() < 0.6}
            usage = {k: dict(n_tds=used[k], crashes=cr[k]) for k in sh}
            bc, cc, dec, res, U, T = ns['compute_caps'](usage, waiting, recip, pb, pc, B, T_, sh)
            over = sum(max(0, used[k] - pb[k]) for k in sh); trials += 1
            free = max(0, B - sum(res.values())); allw = all(waiting.values()); final = (not dec) and recip and free == 0 and allw
            n_final += bool(final)
            ok = True
            ok &= all(bc[k] == pb[k] and cc[k] == pc[k] for k in sh if not waiting[k])                                  # (1) koşanın tavanı değişmez
            ok &= all(bc[k] >= used[k] for k in sh if waiting[k])                                                       # (2) bekleyenin tavanı ≥ kullanım
            ok &= sum(bc.values()) <= max(B, sum(res.values())) + (1 if final else 0)                                   # (3) toplam tavan ≤ max(bütçe, rezervasyonlar) (+ tek son iş)
            if over == 0 and sum(pb.values()) <= B and not final and sum(bc.values()) > B: ok = False                  # (4) aşma yoksa toplam ≤ bütçe
            ok &= all(bc[k] == used[k] for k in sh if waiting[k] and k not in recip)                                    # (5) alıcı olmayan bekleyen/boşta yeni pay ALMAZ: tavan = kullanım → çözülmez
            if recip and not dec and free > 0: ok &= sum(bc[k] - used[k] for k in recip if waiting[k]) == free         # (6) serbest bütçenin TAMAMI alıcılara (yuvarlama kaybı yok)
            if final: ok &= sum(bc[k] - used[k] for k in sh) == 1                                                       # (7) son iş: tam bir iş payı
            if dec == 'budget': ok &= U > B
            for k in sh:                                              # (8) full39.bekliyor_cozulur: tavan = kullanım ise çözülmez; alıcı olmayan bekleyen asla; pay dışı tür (wait_timeout) hiçbir tavanda çözülmez
                if waiting[k] and bc[k] <= used[k]: ok &= not ns['bekliyor_cozulur']('budget', used[k], bc[k], 0, 10 ** 9)
                if k in recip and bc[k] > used[k]: ok &= ns['bekliyor_cozulur']('budget', used[k], bc[k], 0, 10 ** 9)
                ok &= not ns['bekliyor_cozulur']('wait_timeout', 0, 10 ** 9, 0, 10 ** 9)
            if not ok: n_bad += 1; print('İHLAL', B, used, pb, waiting, recip, bc, over)
            if dec: break
            pb, pc = bc, cc
    print(f'CAPS: {trials} tur, {n_final} son-iş turu, ihlal {n_bad}'); sys.exit(1 if n_bad else 0)
if args and args[0] == '--optional-test':                               # (nb3) manifestte olmayan ve diskte olmayan isteğe bağlı girdi (örn. dalga 1 işi olmayan makinede s4_cct.jsonl) verify_part'ı durdurmaz
    import tempfile
    d = tempfile.mkdtemp(dir=scratch); open(os.path.join(d, 'manifest.json'), 'w').write('{}')
    json.dump(dict(files={'manifest.json': g.file_sha(os.path.join(d, 'manifest.json'))}, sizes={'manifest.json': 2}), open(os.path.join(d, 'phase_done_P2.json'), 'w'))
    pd = ns['verify_part'](d, 'P2', ['manifest.json', 's4_cct.jsonl']); ok1 = pd is not None
    open(os.path.join(d, 's4_cct.jsonl'), 'w').write('x')                        # dosya var ama manifestte yok → reddedilmeli
    try: ns['verify_part'](d, 'P2', ['manifest.json', 's4_cct.jsonl']); ok2 = False
    except SystemExit: ok2 = True
    print('OPTIONAL:', ok1, ok2); sys.exit(0 if ok1 and ok2 else 1)
if ns.get('EXT'):                                                      # --ext: ek alt küme bölme dosyası (T8 SHA denetimi bu dosyaya göre)
    spl = os.path.join(scratch, 'split_test_ext.json'); ns['SPLIT_FILE_RUN'] = spl
    json.dump(ns['run_groups'](), open(spl, 'w', encoding='utf-8'), indent=1); ns['SPLIT_SHA_RUN'] = g.file_sha(spl)
exec(compile('\n' * head.count('\n') + tail, SRC, 'exec'), ns)
