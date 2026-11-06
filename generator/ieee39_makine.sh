#!/usr/bin/env bash
# =====================================================================================================================================================
# IEEE39 dağıtık üretim sürücüsü (plan IEEE39_DAGITIK_URETIM_PLANI.md §7; talimat IEEE39_MAKINE_TALIMATI.md §1–§4). Her ekip makinesinde, makine numarasıyla:
#     bash generator/ieee39_makine.sh <k> [--repin] [--reapproved]
#     bash generator/ieee39_makine.sh <k> --lock-run -- <komut …>   Mk1 koordinatör TDS işleri (pilot, F1b, duman) için: cpu.lock'u (role=koordinator) alır, komutu çalıştırır, kilidi bırakır;
#                                                                  kilit başka süreçteyse komut çalışmaz (çıkış 78). Sürücü de aynı kilidi kullandığından iki büyük koşu aynı anda olmaz.
#   Windows: Start-Process -WindowStyle Hidden bash -ArgumentList "generator/ieee39_makine.sh <k>"   Linux: setsid nohup bash generator/ieee39_makine.sh <k> >/dev/null 2>&1 &
#   --repin       (yalnız YENİ kullanıcı onayından sonra) sabit commit'i ana ağacın şimdiki HEAD'ine taşır
#   --reapproved  (yalnız HALT sonrası yeni onaydan sonra) HALT.json'u kaldırır ve sürer
# Başlamadan: kullanıcı onayı talimat §0.5'te alınır; onaysız çağrılmaz. TDS komutları --approved ile çağrılır (onay ilk başlatmayla birlikte verilmiştir).
#
# KONUMLAR (belgelenmiş; AJAN_PROMPTU 2c bunları kullanır)
#   Makine klasörü MDIR   Windows: %LOCALAPPDATA%\ieee39\   Linux/macOS: ~/.cache/ieee39/
#       makine_no               makine numarası (talimat §0.2)
#       cpu.lock                CPU kilidi: yalnız TDS adımı (F0, P1–P4) süresince sürücüde; Mk1'in koordinatör TDS işleri (pilot, F1b, duman) aynı kilidi alır
#       surucu.lock             sürücü örneği kilidi: sürücünün tüm ömrü boyunca (bekleme araları dahil). Canlı sürücüyü gösteren budur. (cpu.lock bekleme aralarında SERBEST bırakılır;
#                               yoksa Mk1 koordinatörü, kendi sürücüsünün beklediği duman koşusunu çalıştıramaz.) Kilit dosyaları JSON: pid (Windows pid), start (süreç başlangıç zamanı), host, mk, role, cmd;
#                               canlılık = psutil ile pid var ve başlangıç zamanı eşleşiyor. AJAN_PROMPTU 2c "cpu.lock canlı sürücüye ait" yerine "surucu.lock (ya da TDS sürerken cpu.lock)" demelidir.
#       mk<k>/PINNED_COMMIT     sabit commit kaydı (JSON: commit, zaman, makine, ana ağaç yolu)
#       mk<k>/surucu.log        sürücü günlüğü
#       mk<k>/snap/, mk<k>/pay_current.json, mk<k>/state/   diğer makinelerin parça anlık görüntüleri (yalnız phase_done manifestindeki dosyalar), Mk1'in son pay dosyası, adım işaretleri
#   Çalışma ağacı  <ana çalışma ağacının yanında>/ieee39-uretim-mk<k>/  (git worktree; dal uretim/ieee39-mk<k>); ana çalışma ağacına yalnız `git fetch` ve `git worktree add` dokunur
#   Dal kökü işaretleri (makine dalında): HALT.json, BEKLIYOR.json (YALNIZ pay işareti, kind budget|crash: parçadaki BEKLIYOR.json'un kopyası; adım bitince kaldırılır), BEKLEME_ASIMI.json (pay dışı: 48 sa bekleme/kilit zaman aşımı; pay mantığını etkilemez; sürücü yeniden başlayınca kaldırılır), HEARTBEAT (6 saatte bir), MAKINE_TAMAM,
#       runs/ieee39_makine_mk<k>_ozet.json. Parça çıktıları: runs/<koşu>_parca<k>/ (adım sonunda phase_done_<adım>.json); F0: runs/ieee39_codetest_mk<k>/.
# ÇIKIŞ KODLARI  0 MAKINE_TAMAM (dinamik) | 2 HALT (HALT.json yazıldı) | 64 kullanım | 75 BEKLIYOR (temiz çıkış; talimat §2) | 78 başlamadı (ön koşul/kilit; TDS yok, HALT.json yok)
#
# SABİTLENMİŞ SÜRÜM ve ESKİ DALI DEVRALMA (plan §7: sürücü kodu ve tanımları yalnız sabitlenmiş ağaçtan kullanır; origin/main'i birleştirmez)
#   1) İlk başlatmada ana çalışma ağacının HEAD'i sabit commit P olur (MDIR/mk<k>/PINNED_COMMIT). P'de S6, ieee39_shard_plan.json, ieee39_freeze.json ve bu betik bulunmalıdır; yoksa başlamaz.
#      Sonraki başlatmalar kayıtlı P'yi kullanır (ana ağaç ilerlese de); P ancak --repin ile (yeni onay) değişir.
#   2) Dal uretim/ieee39-mk<k> TDS'siz makine bilgisi adımı (§0a) tarafından ESKİ bir origin/main'den oluşturulmuş olabilir. Sürücü o dalı olduğu gibi devralır (yerel dal ya da origin dalı;
#      yoksa P'den oluşturur). Dal ucu P'yi içermiyorsa YALNIZ P'nin kendisi (bir SHA; `origin/main` referansı değil) dala "git merge --no-ff P" ile alınır: dalın eklediği dosyalar
#      (makine_bilgisi/…) korunur, P'nin ağacı birebir elde edilir. origin/main sonradan ilerlese de hiçbir zaman birleştirilmez; yalnız §7'deki "yalnız varlığı denetlenen" yollar okunur.
#   3) Değişmezlik denetimi (her adım öncesi): `git diff --name-status P` çalışma ağacına karşı; P'de var olan bir dosyanın değişmesi/silinmesi ya da izinli çıktı yolları dışında yeni izlenen dosya → HALT.
#   4) S6 doğrulaması (TDS'den önce): on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S6.md içinde, kod dosyalarının (full39.py, gen_core39.py, code_test39.py, compare39.py, ieee39_makine.sh, audit_raw39.py,
#      verify_locks.py, requirements-andes.txt) ve on_kayit/ieee39_shard_plan.json, on_kayit/ieee39_freeze.json'un SHA-256'ları aranır. VARSAYIM (S6 henüz yok; H2'de yazılacak): her dosya için aynı satırda
#      dosya yolu ve ardından 64 onaltılık karakter. Bir dosya için satır bulunmazsa ya da SHA uyuşmazsa HALT (doğrulanamayan sürümle TDS koşulmaz).
#   5) Satır sonu: sürücünün bütün git komutları `-c core.autocrlf=false` ile çalışır ve çalışma ağacı `--no-checkout` + `reset --hard` ile bu ayarla doldurulur; böylece diskteki baytlar blob baytlarıdır
#      (Git for Windows'un varsayılan autocrlf=true'su kod/parça dosyalarını CRLF yapar ve S6, kilit ve phase_done SHA'larını bozar). Ana çalışma ağacının ve global ayarların yapılandırması DEĞİŞMEZ.
#
# DURUM TABLOSU (talimat §1; ilk sağlanan satır): F0 (runs/ieee39_codetest_mk<k>/compare_v2.json pass ≠ true) → ana koşu (origin/main'de phase_done_main.json yok; kendi parçan bittiyse bekle) →
#   bekle (duman işareti) → ek koşu (phase_done_ext.json yok) → bekle (ana kilit) → MAKINE_TAMAM (dinamik). Statik iş (S7) bu sürücüde YOKTUR: yeni sabit commit + yeniden onay gerekir.
# KOŞU (talimat §3): her adım P1 → Y1 → P2 → Y2 → P3 → Y3 → P4 (+ audit_raw39.py --shard). Eşitleme: 15 dk'da bir fetch; diğer parçaların phase_done_<adım>.json'u eklendiği commit'ten dışa aktarılır;
#   `full39.py --sync` (deterministik) çalışır; Mk1 sync_Y<n>.json + pay_<n>.json'u kendi dalına gönderir, öteki makineler kendi sync dosyasını Mk1'inkiyle karşılaştırır (satır sonu normalleştirilerek); fark → HALT.
#   Her adımın temiz bitişinden sonra manifestle (phase_done + commit gövdesinde SHA'lar) commit+push; kısmi push yok. 6 saatte bir HEARTBEAT. Pay/çökme payı dolunca full39 çıkış 75 → BEKLIYOR işareti push, temiz çıkış;
#   Mk1 sürücüsü diğer makinelerin BEKLIYOR işaretlerini (ve adım sürerken kendi parçasınınkini) görür görmez `full39.py --pay` ile payları yeniden dağıtır (pay_<n>.json). Bekleme 48 saati aşarsa BEKLIYOR.
#   Kimlik: gh api user --jq .login parça planındaki github[k] ile aynı; github[k] = "*" ise yazma yetkili herhangi bir GitHub kullanıcısı (kullanıcı kararı, 6 Kasım: Mk3/Mk4 sonradan eklenir); yazma yetkisi her durumda true. HALT nedenleri: sıfır olmayan çıkış, stop.json, denetim/karşılaştırma FAIL, SHA uyuşmazlığı, yazar/kimlik hatası, ikinci makine, disk, push hatası.
# =====================================================================================================================================================
set -u -o pipefail
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1       # başlatma yönteminden bağımsız: Windows'ta cp1252/cp1254 stdout Türkçe karakterlerde (verify_locks.py, full39 günlükleri) UnicodeEncodeError verir
K="${1:-}"; shift || true
[[ "$K" =~ ^[1-9]$ ]] || { echo "kullanım: bash generator/ieee39_makine.sh <k: 1-9> [--repin] [--reapproved]" >&2; exit 64; }
REPIN=0; REAPPROVED=0; LOCKCMD=()
while (( $# )); do case "$1" in --repin) REPIN=1;; --reapproved) REAPPROVED=1;; --lock-run) shift; [[ "${1:-}" == "--" ]] && shift; LOCKCMD=("$@"); break;; *) echo "bilinmeyen bayrak: $1" >&2; exit 64;; esac; shift; done
REPO_SLUG="kemal-aygul/ieee14-39-dsa-fdia-dataset"
POLL_S="${IEEE39_POLL_S:-900}"                 # eşitleme/bekleme yoklaması: 15 dk (talimat §2)
WAIT_MAX_S="${IEEE39_WAIT_MAX_S:-172800}"      # bekleme üst sınırı: 48 sa (plan §7) → BEKLIYOR
HB_S="${IEEE39_HB_S:-21600}"                   # HEARTBEAT: 6 sa
PUSH_BACKOFF="${IEEE39_PUSH_BACKOFF:-20}"      # push yeniden deneme beklemesi (s; 1., 2., 3. denemede ×1, ×2, ×3)
WATCH_S="${IEEE39_WATCH_S:-300}"               # Mk1: adım sürerken diğerlerinin BEKLIYOR işaretini yoklama aralığı
MIN_FREE_MB="${IEEE39_MIN_FREE_MB:-2048}"
BR="uretim/ieee39-mk$K"; MK1BR="uretim/ieee39-mk1"
PLAN_REL="on_kayit/ieee39_shard_plan.json"; FREEZE_REL="on_kayit/ieee39_freeze.json"; S6_REL="on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S6.md"
case "$(uname -s 2>/dev/null)" in MINGW*|MSYS*|CYGWIN*) WIN=1;; *) WIN=0;; esac
SELF="${BASH_SOURCE[0]}"; SELF_DIR="$(cd "$(dirname "$SELF")" && pwd)"
if (( WIN )); then MDIR="$(cygpath -u "${LOCALAPPDATA:-$HOME/AppData/Local}" 2>/dev/null || echo "$HOME/AppData/Local")/ieee39"; else MDIR="$HOME/.cache/ieee39"; fi
MKD="$MDIR/mk$K"; mkdir -p "$MKD/snap" "$MKD/state" 2>/dev/null; LOGF="$MKD/surucu.log"; PINREC="$MKD/PINNED_COMMIT"
if (( WIN )) && [[ -r /proc/$$/winpid ]]; then MYPID="$(cat /proc/$$/winpid)"; else MYPID="$$"; fi
HOST="$(hostname 2>/dev/null || echo bilinmiyor)"
STEP_PID=""; CUR_STEP="baslangic"; LAST_HB=0; HELD_CPU=0; HELD_SURUCU=0; PAYARG=(); PY=""; WT=""; PINNED=""; RUN=""; KIND=""; EXT=(); NM=1; V8=""

log() { local m; m="$(date '+%Y-%m-%d %H:%M:%S') mk$K $*"; echo "$m" >> "$LOGF" 2>/dev/null; echo "$m"; }
nowt() { date +%s; }

# ---- Python yardımcıları (ANDES ortamının python'u; yalnız standart kütüphane + psutil)
read -r -d '' PYH <<'PYEOF'
import sys, os, json, hashlib, re, time, socket
def jget(path, key):
    d = json.load(open(path, encoding='utf-8'))
    for k in key.split('.'):
        d = d[int(k)] if isinstance(d, list) else d[k]
    print(str(d).lower() if isinstance(d, bool) else d)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def alive(info):
    try:
        import psutil
        p = psutil.Process(int(info['pid']))
        return abs(p.create_time() - float(info['start'])) < 3.0 and p.is_running()
    except Exception: return False
def lock_acquire(path, role, mk, pid, cmd):
    import psutil
    info = dict(pid=int(pid), start=psutil.Process(int(pid)).create_time(), host=socket.gethostname(), mk=int(mk), role=role, cmd=cmd, time=time.strftime('%Y-%m-%d %H:%M:%S'))
    for _ in range(2):
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            with os.fdopen(fd, 'w', encoding='utf-8') as f: json.dump(info, f)
            return 0
        except FileExistsError:
            try: cur = json.load(open(path, encoding='utf-8'))
            except Exception: cur = None
            if cur and alive(cur):
                if int(cur['pid']) == int(pid): return 0
                print(json.dumps(cur)); return 1
            try: os.remove(path)                                   # bayat kilit (süreç yok ya da başlangıç zamanı uyuşmuyor)
            except OSError: pass
    return 1
def lock_release(path, pid):
    try:
        cur = json.load(open(path, encoding='utf-8'))
        if int(cur['pid']) == int(pid): os.remove(path)
    except Exception: pass
def s6_verify(s6, root):
    txt = open(s6, encoding='utf-8').read(); lines = txt.splitlines()
    req = ['generator/full39.py', 'generator/gen_core39.py', 'generator/code_test39.py', 'generator/compare39.py', 'generator/ieee39_makine.sh', 'generator/audit_raw39.py',
           'verify_locks.py', 'requirements-andes.txt', 'on_kayit/ieee39_shard_plan.json', 'on_kayit/ieee39_freeze.json']
    bad = []
    for rel in req:
        want = None
        for l in lines:
            i = l.find(rel)
            if i >= 0:
                m = re.search(r'\b([0-9a-fA-F]{64})\b', l[i + len(rel):])
                if m: want = m.group(1).lower(); break
        p = os.path.join(root, rel)
        if want is None: bad.append(f"{rel}: S6'da SHA satırı yok")
        elif not os.path.exists(p): bad.append(f'{rel}: dosya yok')
        elif sha(p) != want: bad.append(f'{rel}: SHA uyuşmuyor ({sha(p)[:12]} ≠ {want[:12]})')
    print('\n'.join(bad)); sys.exit(1 if bad else 0)
def plan_get(plan, what, k=None):
    pl = json.load(open(plan, encoding='utf-8'))
    if what == 'n': print(pl['n_machines'])
    elif what == 'user': print(pl.get('github', {}).get(str(k), ''))
def snap_prune(d, step):
    pd = json.load(open(os.path.join(d, f'phase_done_{step}.json'), encoding='utf-8')); keep = set(pd['files']) | {f'phase_done_{step}.json'}
    for f in os.listdir(d):
        if f not in keep and os.path.isfile(os.path.join(d, f)): os.remove(os.path.join(d, f))
def part_info(d):
    best = 0
    if os.path.isdir(d):
        for f in os.listdir(d):
            if f.startswith('phase_done_P') and f.endswith('.json'):
                try: best = max(best, int(json.load(open(os.path.join(d, f), encoding='utf-8')).get('n_tds', 0)))
                except Exception: pass
    print(best)
def v8(gen):
    h = hashlib.sha256()
    for f in ('gen_core39.py', 'full39.py'): h.update(open(os.path.join(gen, f), 'rb').read())
    print(h.hexdigest()[:8])
def maxpay(d):
    best = (0, '')
    if os.path.isdir(d):
        for f in os.listdir(d):
            m = re.fullmatch(r'pay_(\d+)\.json', f)
            if m and int(m.group(1)) > best[0]: best = (int(m.group(1)), os.path.join(d, f))
    print(best[1])
def pay_headroom(part):
    """Mk1'in kendi BEKLIYOR'u için en son pay tavanı kullanımın ÜSTÜNDE mi? (BEKLIYOR yoksa 0)"""
    bk = os.path.join(part, 'BEKLIYOR.json')
    if not os.path.exists(bk): sys.exit(0)
    b = json.load(open(bk, encoding='utf-8')); best = (0, None)
    if b.get('kind') not in ('budget', 'crash'): sys.exit(0)                          # pay türü olmayan işaret bir pay beklemesi değildir
    for f in os.listdir(part):
        m = re.fullmatch(r'pay_(\d+)\.json', f)
        if m and int(m.group(1)) > best[0]: best = (int(m.group(1)), f)
    if best[1] is None: sys.exit(1)
    pay = json.load(open(os.path.join(part, best[1]), encoding='utf-8')); k = str(b['machine'])
    sys.exit(0 if ((b['kind'] == 'budget' and pay['budget_cap'][k] > b['n_tds']) or (b['kind'] != 'budget' and pay['crash_cap'][k] > b['crashes'])) else 1)
def sha_stdin(): print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest()[:16])
def write_json(path, **kw): json.dump(kw, open(path, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
def ozet(path, mk, branch, pinned, head, host, parts):
    write_json(path, machine=int(mk), branch=branch, pinned_commit=pinned, head_before_summary=head, host=host, finished=time.strftime('%Y-%m-%d %H:%M:%S'),
               status='MAKINE_TAMAM (dinamik)', uploaded_assets=[], parts=parts)
def pass_true(path, key):
    try: print('true' if json.load(open(path, encoding='utf-8')).get(key) is True else 'false')
    except Exception: print('false')
def norm_eq(a, b):
    x = open(a, 'rb').read().replace(b'\r\n', b'\n'); y = open(b, 'rb').read().replace(b'\r\n', b'\n'); sys.exit(0 if x == y else 1)
cmd = sys.argv[1]; args = sys.argv[2:]
{'jget': jget, 'sha': lambda p: print(sha(p)), 'lock-acquire': lambda *a: sys.exit(lock_acquire(*a)), 'lock-release': lock_release, 's6-verify': s6_verify, 'plan-get': plan_get,
 'snap-prune': snap_prune, 'part-info': part_info, 'v8': v8, 'maxpay': maxpay, 'write-json': lambda p, *kv: write_json(p, **dict(x.split('=', 1) for x in kv)), 'ozet': lambda *a: ozet(*a[:6], json.loads(a[6])),
 'pass-true': pass_true, 'norm-eq': norm_eq, 'sha-stdin': sha_stdin, 'pay-headroom': pay_headroom}[cmd](*args)
PYEOF

pyh() { "$PY" -c "$PYH" "$@"; }

descendants_pre() { local c; for c in $(pgrep -P "$1" 2>/dev/null); do echo "$c"; descendants_pre "$c"; done; }
descendants() { local c; for c in $(pgrep -P "$1" 2>/dev/null); do descendants "$c"; echo "$c"; done; }
kill_step_tree() {   # B3: TDS alt sürecini (python + havuz işçileri) ÖLDÜR ve bekle; kilitler bundan SONRA bırakılır (yetim işçi, kilitsiz koşmasın)
    [[ -n "${STEP_PID:-}" ]] || return 0
    local p="$STEP_PID" w d ds=""
    if (( WIN )); then w="$(cat "/proc/$p/winpid" 2>/dev/null || echo "$p")"; taskkill //PID "$w" //T //F >/dev/null 2>&1
    else                                                                                   # Linux: önce yukarıdan aşağı DONDUR (SIGSTOP; havuz yöneticisi yeni işçi doğuramaz), sonra hepsini öldür
        ds="$(descendants_pre "$p")"; kill -STOP "$p" 2>/dev/null; for d in $ds; do kill -STOP "$d" 2>/dev/null; done
        ds="$ds $(descendants_pre "$p")"; for d in $ds; do kill -KILL "$d" 2>/dev/null; done; kill -KILL "$p" 2>/dev/null
    fi
    kill -KILL "$p" 2>/dev/null; wait "$p" 2>/dev/null; STEP_PID=""
}
release_locks() { (( HELD_CPU )) && { pyh lock-release "$MDIR/cpu.lock" "$MYPID"; HELD_CPU=0; }; (( HELD_SURUCU )) && { pyh lock-release "$MDIR/surucu.lock" "$MYPID"; HELD_SURUCU=0; }; return 0; }
die() { log "BAŞLAMADI: $*"; release_locks; exit 78; }                       # ön koşul eksik: TDS yok, HALT.json yok
gw() { git -C "$WT" -c core.autocrlf=false -c core.safecrlf=false "$@"; }   # satır sonu dönüşümü YOK: çalışma ağacı baytları blob baytlarıdır (S6/kilit SHA'ları bunlara göredir)

halt() {   # halt <neden> [ayrıntı…]  → önce TDS alt süreç ağacı öldürülür (B3), HALT.json (makine dalı kökü) push edilir, sürücü durur; yeniden başlatma yeni onay ister
    local reason="$1"; shift; local detail="$*"
    kill_step_tree
    log "HALT: $reason $detail"
    if [[ -n "${WT:-}" && -d "$WT" ]]; then
        local tail_; tail_="$(tail -n 15 "$LOGF" 2>/dev/null | tr '\n"' ' _' | cut -c1-1500)"
        "$PY" -c "import json,sys,time; json.dump(dict(machine=int(sys.argv[1]), reason=sys.argv[2], detail=sys.argv[3], step=sys.argv[4], host=sys.argv[5], pinned=sys.argv[6], time=time.strftime('%Y-%m-%d %H:%M:%S'), log_tail=sys.argv[7]), open(sys.argv[8],'w',encoding='utf-8'), indent=1, ensure_ascii=False)" \
            "$K" "$reason" "$detail" "$CUR_STEP" "$HOST" "${PINNED:-}" "$tail_" "$WT/HALT.json"
        gw add -f -- HALT.json >/dev/null 2>&1
        gw commit -q -m "IEEE39 mk$K HALT: $reason" -m "ayrıntı: $detail ; adım: $CUR_STEP" >/dev/null 2>&1 && push_branch >/dev/null 2>&1
    fi
    release_locks; exit 2
}

push_branch() { local i; for i in 1 2 3; do gw push -q origin "HEAD:refs/heads/$BR" && return 0; log "push başarısız ($i/3)"; sleep $((PUSH_BACKOFF * i)); done; return 1; }
fetch_all() { local i; for i in 1 2 3; do gw fetch -q origin --prune && return 0; sleep $((10 * i)); done; return 1; }
rexists() { gw cat-file -e "$1" 2>/dev/null; }
free_mb() { df -Pm "$WT" 2>/dev/null | awk 'NR==2{print $4}'; }

commit_push() {   # commit_push <ileti> <yol…>: yalnız adımın temiz bitişinden sonra; gövdeye dosya listesi + SHA manifesti
    local msg="$1"; shift
    local big; big="$(cd "$WT" && find "$@" -type f -size +50M 2>/dev/null | head -n 1)"
    [[ -z "$big" ]] || halt big_file "50 MB'tan büyük dosya commit edilmez: $big"
    gw add -f -- "$@" >/dev/null 2>&1 || halt git_add "$*"
    gw diff --cached --quiet && return 0
    local body; body="$(cd "$WT" && git diff --cached --name-only | head -n 400 | while IFS= read -r f; do printf '%s %s\n' "$("$PY" -c "import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$f" 2>/dev/null)" "$f"; done)"
    gw commit -q -m "$msg" -m "manifest (SHA-256 dosya):"$'\n'"$body" >/dev/null 2>&1 || halt commit_fail "$msg"
    push_branch || halt push_fail "$msg"
    log "push: $msg"
}

heartbeat_if_due() {
    local t; t="$(nowt)"; (( t - LAST_HB < HB_S )) && return 0
    local tds; tds="$(pyh part-info "$WT/runs/${RUN:-x}_parca$K")"
    pyh write-json "$WT/HEARTBEAT" "machine=$K" "host=$HOST" "step=$CUR_STEP" "tds=$tds" "time=$(date '+%Y-%m-%d %H:%M:%S')" "pinned=${PINNED:-}"
    commit_push "IEEE39 mk$K HEARTBEAT: $CUR_STEP" HEARTBEAT; LAST_HB="$t"
}

# ---- kilitler
lock_cpu() {   # TDS adımı için; koordinatör işi tutuyorsa bekle (WAIT_MAX_S sonra BEKLIYOR)
    local t0 t; t0="$(nowt)"
    while ! pyh lock-acquire "$MDIR/cpu.lock" surucu "$K" "$MYPID" "ieee39_makine.sh $CUR_STEP" >/dev/null; do
        t="$(nowt)"; (( t - t0 > WAIT_MAX_S )) && bekliyor_exit cpu_lock_wait "cpu.lock 48 saatten uzun başka süreçte"
        log "cpu.lock başka süreçte ($(cat "$MDIR/cpu.lock" 2>/dev/null | cut -c1-200)); bekleniyor"; sleep 60
    done; HELD_CPU=1
}
unlock_cpu() { pyh lock-release "$MDIR/cpu.lock" "$MYPID"; HELD_CPU=0; }

bekliyor_exit() {   # bekliyor_exit <tür> <ayrıntı>: BEKLIYOR işareti (dal kökü) push; temiz çıkış 75
    local kind="$1"; shift; log "BEKLIYOR: $kind $*"; kill_step_tree
    local part="$WT/runs/${RUN:-x}_parca$K"
    local pk=""; [[ -f "$part/BEKLIYOR.json" ]] && pk="$(pyh jget "$part/BEKLIYOR.json" kind 2>/dev/null)"
    if [[ "$pk" == "budget" || "$pk" == "crash" ]]; then                          # PAY işareti (parçadaki BEKLIYOR.json'un kopyası): Mk1 bunu pay yeniden dağıtımında "bekleyen/alıcı" sayar
        cp "$part/BEKLIYOR.json" "$WT/BEKLIYOR.json"; commit_push "IEEE39 mk$K BEKLIYOR: $pk" BEKLIYOR.json
    else                                                                           # pay dışı (bekleme zaman aşımı, kilit beklemesi…): AYRI dosya; pay mantığını ETKİLEMEZ (B-1)
        pyh write-json "$WT/BEKLEME_ASIMI.json" "kind=$kind" "machine=$K" "run=${RUN:-}" "detail=$*" "time=$(date '+%Y-%m-%d %H:%M:%S')" "n_tds=$(pyh part-info "$part")"
        commit_push "IEEE39 mk$K BEKLEME_ASIMI: $kind" BEKLEME_ASIMI.json
    fi
    release_locks; exit 75
}

# ---- sabitleme, ağaç, kimlik (aşama 1)
login_ok() { [[ -n "$2" ]] && { [[ "$1" == "*" ]] || [[ "$1" == "$2" ]]; }; }   # $1 plandaki değer, $2 gh kullanıcısı; "*" = herhangi bir kullanıcı
check_identity() {
    command -v gh >/dev/null 2>&1 || die "gh yok"
    gh auth status >/dev/null 2>&1 || die "gh auth status geçmiyor (kullanıcı terminalde gh auth login yapmalı)"
    local login want push; login="$(gh api user --jq .login 2>/dev/null)"; want="$(pyh plan-get "$WT/$PLAN_REL" user "$K")"
    login_ok "$want" "$login" || halt identity "gh kullanıcısı '$login' ≠ parça planındaki '$want'"
    [[ "$want" == "*" ]] && log "kimlik: parça planı bu makinede herhangi bir yazma yetkili kullanıcıya izin veriyor; gh kullanıcısı '$login'"
    push="$(gh api "repos/$REPO_SLUG" --jq .permissions.push 2>/dev/null)"; [[ "$push" == "true" ]] || halt identity "repoya yazma yetkisi yok (permissions.push=$push)"
}

tree_identity() {   # değişmezlik (başlık madde 3)
    local out line st path bad=""
    out="$(gw diff --no-renames --name-status "$PINNED" 2>/dev/null)"
    while IFS= read -r line; do
        [[ -z "$line" ]] && continue; st="${line%%$'\t'*}"; path="${line#*$'\t'}"
        case "$st" in
            A) [[ "$path" =~ ^(makine_bilgisi/|runs/ieee39_codetest_mk[0-9]+/|runs/ieee39_full_v1[^/]*_parca[0-9]+/|runs/ieee39_makine_mk[0-9]+_ozet\.json$|HALT\.json$|BEKLIYOR\.json$|BEKLEME_ASIMI\.json$|HEARTBEAT$|MAKINE_TAMAM$) ]] || bad+="yeni izlenen dosya: $path; ";;
            *) bad+="$st $path; ";;
        esac
    done <<< "$out"
    [[ -z "$bad" ]] || halt tree_changed "sabitlenmiş ağaç değişmiş: ${bad:0:600}"
}

bootstrap() {   # aşama 1: ana ağaçtan çalışır
    MAIN_TREE="$(git -C "$SELF_DIR" rev-parse --show-toplevel 2>/dev/null)" || die "git deposu bulunamadı"
    WT="$(dirname "$MAIN_TREE")/ieee39-uretim-mk$K"
    find_py
    pyh lock-acquire "$MDIR/surucu.lock" surucu "$K" "$MYPID" "ieee39_makine.sh" >/dev/null || die "bu makinede başka bir sürücü çalışıyor: $(cat "$MDIR/surucu.lock" 2>/dev/null | cut -c1-200)"; HELD_SURUCU=1
    if [[ -f "$MDIR/makine_no" ]]; then [[ "$(tr -d '\r\n ' < "$MDIR/makine_no")" == "$K" ]] || die "makine_no ($(cat "$MDIR/makine_no")) ≠ $K"; else echo "$K" > "$MDIR/makine_no"; fi
    git -C "$MAIN_TREE" fetch -q origin --prune || die "git fetch başarısız (ağ?)"
    if [[ -f "$PINREC" && $REPIN -eq 0 ]]; then PINNED="$(pyh jget "$PINREC" commit)"
    else
        PINNED="$(git -C "$MAIN_TREE" rev-parse HEAD)"
        local f; for f in "$S6_REL" "$PLAN_REL" "$FREEZE_REL" generator/ieee39_makine.sh generator/full39.py; do git -C "$MAIN_TREE" cat-file -e "$PINNED:$f" 2>/dev/null || die "sabitlenecek commit ${PINNED:0:10} içinde yok: $f (S6, parça planı, dondurma kaydı ve sürücü olmadan başlanmaz)"; done
        pyh write-json "$PINREC" "commit=$PINNED" "time=$(date '+%Y-%m-%d %H:%M:%S')" "machine=$K" "host=$HOST" "main_tree=$MAIN_TREE" "branch=$BR"
        log "sabit commit: $PINNED"
    fi
    if [[ ! -e "$WT/.git" ]]; then        # --no-checkout + gw reset --hard: dosyalar core.autocrlf=false ile yazılır (Git for Windows'un varsayılan autocrlf=true'su SHA'ları bozar)
        if git -C "$MAIN_TREE" show-ref -q --verify "refs/heads/$BR"; then git -C "$MAIN_TREE" worktree add -q --no-checkout "$WT" "$BR" || die "worktree eklenemedi"
        elif git -C "$MAIN_TREE" show-ref -q --verify "refs/remotes/origin/$BR"; then git -C "$MAIN_TREE" worktree add -q --no-checkout -b "$BR" "$WT" "origin/$BR" || die "worktree eklenemedi (origin/$BR)"
        else git -C "$MAIN_TREE" worktree add -q --no-checkout -b "$BR" "$WT" "$PINNED" || die "worktree eklenemedi (yeni dal)"; fi
        gw reset -q --hard HEAD || die "çalışma ağacı doldurulamadı"
    fi
    gw rev-parse -q --verify "$PINNED^{commit}" >/dev/null || die "sabit commit depoda yok: $PINNED"
    if gw rev-parse -q --verify "refs/remotes/origin/$BR" >/dev/null 2>&1; then
        gw merge-base --is-ancestor "origin/$BR" HEAD || halt branch_diverged "origin/$BR yerel daldan ileride (başka bir klon/makine yazmış olabilir)"
    fi
    if [[ -f "$WT/HALT.json" ]] || rexists "origin/$BR:HALT.json"; then
        (( REAPPROVED )) || die "HALT.json var: yeni onay gerekir (--reapproved); sebep: $(cat "$WT/HALT.json" 2>/dev/null | head -c 300)"
        gw rm -q -f --ignore-unmatch HALT.json >/dev/null 2>&1; rm -f "$WT/HALT.json"; gw commit -q -m "IEEE39 mk$K: HALT temizlendi (yeni kullanıcı onayı)" >/dev/null 2>&1; log "HALT.json kaldırıldı (--reapproved)"
    fi
    if ! gw merge-base --is-ancestor "$PINNED" HEAD; then
        gw merge --no-ff --no-edit -q -m "IEEE39 sürücü: sabit commit ${PINNED:0:10} dala alındı (yalnız bu commit; origin/main değil)" "$PINNED" >/dev/null 2>&1 || { gw merge --abort >/dev/null 2>&1; halt merge_conflict "sabit commit dala alınamadı"; }
    fi
    tree_identity
    pyh s6-verify "$WT/$S6_REL" "$WT" > "$MKD/s6_verify.txt" 2>&1 || halt s6_sha "$(head -c 600 "$MKD/s6_verify.txt")"
    check_identity
    local hbr; hbr="$(gw show "origin/$BR:HEARTBEAT" 2>/dev/null | "$PY" -c "import sys,json; print(json.load(sys.stdin).get('host',''))" 2>/dev/null)"
    [[ -z "$hbr" || "$hbr" == "$HOST" ]] || halt second_machine "origin/$BR HEARTBEAT'i başka makine adı taşıyor ($hbr ≠ $HOST): aynı numara iki makinede olamaz"
    run_stage2
}
run_stage2() {   # sabitlenmiş ağaçtaki kopyayı ÇOCUK süreç olarak çalıştır (exec değil: MSYS'te exec Windows pid'ini değiştirebilir; surucu.lock bu sürecin pid'ine bağlı kalır)
    IEEE39_STAGE2=1 IEEE39_MAIN_TREE="$MAIN_TREE" IEEE39_PY="$PY" IEEE39_PINNED="$PINNED" IEEE39_WT="$WT" bash "$WT/generator/ieee39_makine.sh" "$K" &
    CHILD=$!; trap 'log "sinyal alındı; çocuk sürece iletiliyor"; kill "$CHILD" 2>/dev/null; wait "$CHILD" 2>/dev/null; release_locks; exit 130' INT TERM      # çocuk (aşama 2) kendi tuzağıyla TDS ağacını öldürür
    wait "$CHILD"; local rc=$?; release_locks; exit $rc
}

find_py() {
    PY=""; local base rel
    [[ -n "${ANDES_PY:-}" && -x "$ANDES_PY" ]] && PY="$ANDES_PY"
    if [[ -z "$PY" ]]; then for base in "${MAIN_TREE:-}" "${WT:-}"; do for rel in .venv-andes/Scripts/python.exe .venv-andes/bin/python; do [[ -z "$PY" && -x "$base/$rel" ]] && PY="$base/$rel"; done; done; fi
    [[ -n "$PY" ]] || die "ANDES python bulunamadı (ANDES_PY ya da <ana ağaç>/.venv-andes; talimat §3)"
}

# ---- diğer makineler: anlık görüntüler (yalnız phase_done manifestindeki dosyalar), pay, durum
snap_part() {   # snap_part <j> <adım> → klasör yolu (stdout); phase_done'ın EKLENDİĞİ commit'ten dışa aktarılır; yalnız manifestteki dosyalar kalır
    local j="$1" step="$2" br="uretim/ieee39-mk$1" path="runs/${RUN}_parca$1" c d tmp
    c="$(gw log --diff-filter=A --format=%H -n 1 "origin/$br" -- "$path/phase_done_$step.json" 2>/dev/null)"; [[ -n "$c" ]] || return 1
    d="$MKD/snap/${RUN}_parca$j"; tmp="$MKD/snap/.tmp$$"; rm -rf "$d" "$tmp"; mkdir -p "$d" "$tmp"
    gw archive --format=tar "$c" "$path" | tar -x -C "$tmp" || return 1
    cp -r "$tmp/$path/." "$d/" || return 1; rm -rf "$tmp"
    pyh snap-prune "$d" "$step" || return 1
    echo "$d"
}
others_ready() {   # diğer bütün makineler phase_done_<adım> taşıyor mu
    local j; for ((j = 1; j <= NM; j++)); do [[ $j -eq $K ]] && continue; rexists "origin/uretim/ieee39-mk$j:runs/${RUN}_parca$j/phase_done_$1.json" || return 1; done; return 0
}
select_pay() {   # PAYARG ayarla
    PAYARG=(); local f
    if [[ "$K" == "1" ]]; then f="$(pyh maxpay "$WT/runs/${RUN}_parca1")"
    else
        local last; last="$(gw ls-tree --name-only "origin/$MK1BR" "runs/${RUN}_parca1/" 2>/dev/null | grep -E 'pay_[0-9]+\.json$' | sed -E 's/.*pay_([0-9]+)\.json/\1/' | sort -n | tail -n 1)"
        f=""; if [[ -n "$last" ]]; then gw show "origin/$MK1BR:runs/${RUN}_parca1/pay_$last.json" > "$MKD/pay_current.json" 2>/dev/null && f="$MKD/pay_current.json"; fi
    fi
    [[ -n "$f" ]] && PAYARG=(--pay-file "$f")
}

wait_poll() {   # wait_poll <açıklama> <denetim işlevi>: POLL_S aralıkla fetch + heartbeat (+ Mk1: BEKLIYOR izleme); WAIT_MAX_S sonra BEKLIYOR
    local desc="$1" fn="$2" t0 t; t0="$(nowt)"
    while true; do
        fetch_all || log "fetch başarısız (geçici ağ hatası olabilir)"
        "$fn" && return 0
        t="$(nowt)"; (( t - t0 > WAIT_MAX_S )) && bekliyor_exit wait_timeout "$desc: 48 saati aştı"
        heartbeat_if_due; [[ "$K" == "1" ]] && watch_pay
        log "bekleniyor: $desc"; sleep "$POLL_S"
    done
}

watch_pay() {   # yalnız Mk1: BEKLIYOR işareti olan bir makine (diğerleri YA DA Mk1'in kendisi) varken, herhangi bir makinenin işaret/phase_done/sync durumu değiştikçe payları yeniden dağıt
    local j b run="" sig="" psig own osig
    for ((j = 2; j <= NM; j++)); do
        b="$(gw show "origin/uretim/ieee39-mk$j:BEKLIYOR.json" 2>/dev/null)" || continue
        r_="$(printf '%s' "$b" | "$PY" -c "import sys,json; d=json.load(sys.stdin); print(d.get('run','') if d.get('kind') in ('budget','crash') else '')" 2>/dev/null)"; [[ -n "$r_" ]] || continue     # pay türü olmayan işaret yok sayılır
        run="$r_"; sig+="b$j:$(printf '%s' "$b" | pyh sha-stdin);"
    done
    own="$WT/runs/${RUN}_parca1"
    [[ -z "$run" && -f "$own/BEKLIYOR.json" && "$(pyh jget "$own/BEKLIYOR.json" kind 2>/dev/null)" =~ ^(budget|crash)$ ]] && run="$RUN"
    [[ -n "$run" ]] || return 0
    for ((j = 2; j <= NM; j++)); do psig="$(gw ls-tree --name-only "origin/uretim/ieee39-mk$j" "runs/${run}_parca$j/" 2>/dev/null | grep -E 'phase_done_P[0-9]\.json$' | tr '\n' ' ')"; sig+="p$j:$psig;"; done
    osig="$(cd "$WT/runs/${run}_parca1" 2>/dev/null && ls 2>/dev/null | grep -E '^(phase_done_P[0-9]|sync_Y[0-9]|BEKLIYOR)' | tr '\n' ' ')$(cat "$WT/runs/${run}_parca1/BEKLIYOR.json" 2>/dev/null | pyh sha-stdin)"; sig+="m1:$osig;"
    sig="$(printf '%s' "$sig" | pyh sha-stdin)"
    [[ -f "$MKD/state/handled_pay_$sig" ]] && return 0
    log "BEKLIYOR işareti / durum değişikliği: paylar yeniden dağıtılıyor ($run)"
    compute_pay "$run" && touch "$MKD/state/handled_pay_$sig"
}

compute_pay() {   # compute_pay <koşu adı>: Mk1; bilinen kullanıma göre pay_<n>.json yaz + push
    local run="$1" jj d ext=() parts=() n
    fetch_all || { log "fetch başarısız (pay hesabı ertelendi)"; return 1; }
    [[ "$run" == *_ext_* ]] && ext=(--ext)
    for ((jj = 1; jj <= NM; jj++)); do
        if [[ $jj -eq 1 ]]; then parts+=("$WT/runs/${run}_parca1"); continue; fi
        d="$MKD/snap/${run}_parca$jj"; rm -rf "$d"; mkdir -p "$d"
        local br="uretim/ieee39-mk$jj" tmp="$MKD/snap/.t$$"; rm -rf "$tmp"; mkdir -p "$tmp"
        gw archive --format=tar "origin/$br" "runs/${run}_parca$jj" 2>/dev/null | tar -x -C "$tmp" 2>/dev/null
        cp "$tmp/runs/${run}_parca$jj"/phase_done_P*.json "$d"/ 2>/dev/null; rexists "origin/$br:BEKLIYOR.json" && gw show "origin/$br:BEKLIYOR.json" > "$d/BEKLIYOR.json" 2>/dev/null; rm -rf "$tmp"; parts+=("$d")
    done
    mkdir -p "$WT/runs/${run}_parca1"
    ( cd "$WT" && "$PY" generator/full39.py --full ${ext[@]+"${ext[@]}"} --pay --shard 1 --shard-plan "$PLAN_REL" --parts "${parts[@]}" >> "$LOGF" 2>&1 ) || { log "--pay başarısız"; return 1; }
    n="$(pyh maxpay "$WT/runs/${run}_parca1")"; commit_push "IEEE39 $run pay mk1: $(basename "$n")" "runs/${run}_parca1/$(basename "$n")" || return 1
    [[ "$(pyh jget "$n" decision)" == "None" ]] || halt "$(pyh jget "$n" decision)" "pay_ kararı: koşu durur (plan §3): $(basename "$n")"
    return 0
}

# ---- adımlar
disk_check() { local f; f="$(free_mb)"; [[ -n "$f" && "$f" -ge "$MIN_FREE_MB" ]] || halt disk "boş disk ${f:-?} MB < $MIN_FREE_MB MB"; }
clear_markers() {   # bir adım temiz bitince / sürücü yeniden başlayınca kök BEKLIYOR.json ve BEKLEME_ASIMI.json kaldırılır (bayat işaret pay mantığını kilitlemesin)
    local f; for f in BEKLIYOR.json BEKLEME_ASIMI.json; do if [[ -f "$WT/$f" ]]; then gw rm -q -f --ignore-unmatch "$f" >/dev/null 2>&1; rm -f "$WT/$f"; fi; done
}
run_tracked() {   # run_tracked <komut …>: TDS alt süreci arka planda, pid izlenir (B3: halt/bekliyor/tuzaklar ağacı öldürür); çıkış kodu döner; Mk1 adım sürerken BEKLIYOR izler
    ( cd "$WT" && "$@" >> "$LOGF" 2>&1 ) & STEP_PID=$!; local i rc
    while kill -0 "$STEP_PID" 2>/dev/null; do
        for ((i = 0; i < WATCH_S; i += 5)); do kill -0 "$STEP_PID" 2>/dev/null || break; sleep 5; done
        kill -0 "$STEP_PID" 2>/dev/null && { heartbeat_if_due; [[ "$K" == "1" ]] && { fetch_all >/dev/null 2>&1; watch_pay; }; }
    done
    wait "$STEP_PID"; rc=$?; STEP_PID=""; return $rc
}
run_py() { run_tracked "$PY" generator/full39.py "$@"; }

run_step() {   # run_step <n>
    local n="$1" rc tries=0 tries_c=0 pk tries_c_max part="$WT/runs/${RUN}_parca$K"
    CUR_STEP="$KIND:P$n"; tree_identity; disk_check
    tries_c_max="$(pyh jget "$WT/$FREEZE_REL" crash_threshold 2>/dev/null)"; [[ "$tries_c_max" =~ ^[0-9]+$ ]] || tries_c_max=1000; tries_c_max=$((tries_c_max + 100))     # dondurulmuş çökme eşiği t + 100
    while true; do
        if [[ -f "$part/phase_done_P$n.json" ]]; then rc=0                      # python adımı tamamdı; önceki oturum audit/commit'ten önce kesilmiş olabilir
        else
            select_pay; lock_cpu
            run_py --full ${EXT[@]+"${EXT[@]}"} --shard "$K" --shard-plan "$PLAN_REL" --codetest "ieee39_codetest_mk$K" --step "P$n" --approved ${PAYARG[@]+"${PAYARG[@]}"}; rc=$?
            unlock_cpu
        fi
        case $rc in
            0) break;;
            75) log "BEKLIYOR (çıkış 75): $RUN P$n"
                if [[ "$K" == "1" ]]; then
                    compute_pay "$RUN" || halt pay_fail "pay hesaplanamadı"
                    # tavan kullanımın üstüne çıkmadıysa TDS'siz bekle (diğer makinelerin bütçeyi bırakması); sayaç yalnız GERÇEK artışları sayar
                    pk="$(pyh jget "$part/BEKLIYOR.json" kind 2>/dev/null)"
                    pyh pay-headroom "$part" || wait_poll "Mk1 payı kullanımı aşmıyor: diğer makinelerin bütçeyi bırakması bekleniyor ($RUN P$n)" mk1_headroom
                    if [[ "$pk" == "crash" ]]; then (( ++tries_c > tries_c_max )) && halt pay_loop "Mk1 çökme payı $tries_c_max kez artırıldı"      # her çökme payı toplam çökmeyi ≥ 1 artırır: crash_limit kararı (toplam ≥ t) en geç t turda gelir, bu sınır (t + 100) ondan sonra
                    else (( ++tries > 20 )) && halt pay_loop "Mk1 bütçe payı 20 kez GERÇEKTEN artırılarak yeniden dağıtıldı"; fi
                    continue
                fi
                bekliyor_exit pay "makine $K $RUN P$n payı doldu";;
            *) if [[ -f "$part/stop.json" ]]; then halt stop_json "$(head -c 300 "$part/stop.json" | tr '\n' ' ')"; fi; halt step_failed "full39 P$n çıkış $rc";;
        esac
    done
    if (( n == 4 )); then ( cd "$WT" && "$PY" generator/audit_raw39.py "runs/${RUN}_parca$K" --shard >> "$LOGF" 2>&1 ) || halt audit_fail "audit_raw39 --shard FAIL"; fi
    clear_markers
    commit_push "IEEE39 $RUN P$n mk$K: tamam" "runs/${RUN}_parca$K"
}

mk1_headroom() { pyh pay-headroom "$WT/runs/${RUN}_parca1"; }
sync_ready() { others_ready "P$SYN_N"; }
mk1_sync_ready() { rexists "origin/$MK1BR:runs/${RUN}_parca1/sync_Y$SYN_N.json"; }
do_sync() {   # do_sync <n>
    local n="$1" rc parts=() j d part="$WT/runs/${RUN}_parca$K"; SYN_N="$n"; CUR_STEP="$KIND:Y$n"
    [[ -f "$MKD/state/${RUN}_Y$n.ok" ]] && return 0
    while true; do
        wait_poll "diğer parçaların P$n işareti ($RUN)" sync_ready
        parts=(); for ((j = 1; j <= NM; j++)); do
            if [[ $j -eq $K ]]; then parts+=("$part"); else d="$(snap_part "$j" "P$n")" || { log "anlık görüntü alınamadı: makine $j"; parts=(); break; }; parts+=("$d"); fi
        done
        [[ ${#parts[@]} -eq $NM ]] || { sleep "$POLL_S"; continue; }
        ( cd "$WT" && "$PY" generator/full39.py --full ${EXT[@]+"${EXT[@]}"} --sync "Y$n" --shard "$K" --shard-plan "$PLAN_REL" --parts "${parts[@]}" >> "$LOGF" 2>&1 ); rc=$?
        case $rc in 0) break;; 76) log "eşitleme: parçalar henüz tamam değil (76); yeniden denenecek"; sleep "$POLL_S";; *) halt sync_failed "full39 --sync Y$n çıkış $rc";; esac
    done
    if [[ "$K" == "1" ]]; then
        local pays; pays="$(cd "$WT" && ls "runs/${RUN}_parca1"/pay_*.json 2>/dev/null | tr '\n' ' ')"
        commit_push "IEEE39 $RUN Y$n mk1: eşitleme dosyası ve payları" "runs/${RUN}_parca1/sync_Y$n.json" $pays
    else
        wait_poll "Mk1'in sync_Y$n.json'u ($RUN)" mk1_sync_ready
        gw show "origin/$MK1BR:runs/${RUN}_parca1/sync_Y$n.json" > "$MKD/mk1_sync_Y$n.json" 2>/dev/null
        pyh norm-eq "$MKD/mk1_sync_Y$n.json" "$part/sync_Y$n.json" || halt sync_mismatch "sync_Y$n.json Mk1'inkinden farklı (deterministik olmalıydı)"
        log "sync_Y$n.json Mk1'inkiyle aynı"
    fi
    touch "$MKD/state/${RUN}_Y$n.ok"
}

run_cycle() {   # run_cycle <main|ext>
    KIND="$1"; EXT=(); RUN="ieee39_full_v1"
    if [[ "$KIND" == "ext" ]]; then EXT=(--ext); RUN="ieee39_full_v1_ext_$V8"; fi
    local n; for n in 1 2 3 4; do
        rexists "origin/$BR:runs/${RUN}_parca$K/phase_done_P$n.json" || run_step "$n"        # adım ancak phase_done'ı push edilmişse tamamdır
        (( n < 4 )) && do_sync "$n"
    done
}

do_f0() {
    CUR_STEP="F0"; RUN="f0"; tree_identity; disk_check
    local out="runs/ieee39_codetest_mk$K"
    ( cd "$WT" && "$PY" verify_locks.py >> "$LOGF" 2>&1 ) || halt verify_locks "verify_locks.py FAIL"
    if [[ ! -f "$WT/$out/report.json" ]]; then
        lock_cpu; run_tracked "$PY" generator/code_test39.py --approved --out "ieee39_codetest_mk$K"; local rc=$?; unlock_cpu
        [[ $rc -eq 0 ]] || halt codetest_failed "code_test39.py çıkış $rc"
    fi
    ( cd "$WT" && "$PY" generator/compare39.py "$out" runs/ieee39_codetest_v2 >> "$LOGF" 2>&1 ) || halt compare_fail "compare39.py FAIL (makine kabul edilmedi; compare_v2.json'a bakın)"
    commit_push "IEEE39 F0 mk$K: kod sınaması ve karşılaştırma" "$out"
}

# ---- durum belirleme (talimat §1)
own_done() { [[ -f "$WT/runs/$1_parca$K/phase_done_P4.json" ]] && [[ "$(pyh pass-true "$WT/runs/$1_parca$K/audit.json" pass_ 2>/dev/null)" == "true" ]]; }
m_main()  { rexists "origin/main:runs/ieee39_full_v1/phase_done_main.json"; }
m_smoke() { rexists "origin/main:runs/ieee39_full_v1_ext_smoke_$V8/phase_done_ext_smoke.json"; }
m_ext()   { rexists "origin/main:runs/ieee39_full_v1_ext_$V8/phase_done_ext.json"; }
m_lock()  { rexists "origin/main:on_kayit/analiz_kumesi_kilidi_ieee39.json"; }

finish() {   # MAKINE_TAMAM (dinamik)
    CUR_STEP="bitti"; local parts s
    parts="{\"main\": \"$(gw log -n 1 --format=%H -- runs/ieee39_full_v1_parca$K)\", \"ext\": \"$(gw log -n 1 --format=%H -- runs/ieee39_full_v1_ext_${V8}_parca$K)\", \"f0\": \"$(gw log -n 1 --format=%H -- runs/ieee39_codetest_mk$K)\"}"
    pyh ozet "$WT/runs/ieee39_makine_mk${K}_ozet.json" "$K" "$BR" "$PINNED" "$(gw rev-parse HEAD)" "$HOST" "$parts"
    echo "MAKINE_TAMAM (dinamik) $(date '+%Y-%m-%d %H:%M:%S')" > "$WT/MAKINE_TAMAM"
    commit_push "IEEE39 mk$K: MAKINE_TAMAM (dinamik)" "runs/ieee39_makine_mk${K}_ozet.json" MAKINE_TAMAM
    log "MAKINE_TAMAM (dinamik). Statik iş (S7) için yeni sabit commit ve yeniden onay gerekir."; release_locks; exit 0
}

main_loop() {
    NM="$(pyh plan-get "$WT/$PLAN_REL" n)"; V8="$(pyh v8 "$WT/generator")"; RUN="ieee39_full_v1"
    heartbeat_if_due
    [[ -f "$WT/BEKLEME_ASIMI.json" ]] && { clear_markers; gw commit -q -m "IEEE39 mk$K: BEKLEME_ASIMI işareti kaldırıldı (yeniden başlatma)" >/dev/null 2>&1 && push_branch; }
    while true; do
        fetch_all || halt net_fail "git fetch 3 kez başarısız"
        tree_identity
        if [[ "$(pyh pass-true "$WT/runs/ieee39_codetest_mk$K/compare_v2.json" pass)" != "true" ]]; then do_f0; continue; fi
        if ! m_main; then
            if own_done ieee39_full_v1 && rexists "origin/$BR:runs/ieee39_full_v1_parca$K/phase_done_P4.json"; then CUR_STEP="main:bekle"; RUN="ieee39_full_v1"; wait_poll "Mk1 birleşik ana koşu işareti (phase_done_main.json)" m_main; else run_cycle main; fi
            continue
        fi
        RUN="ieee39_full_v1_ext_$V8"
        if ! m_smoke; then CUR_STEP="ext:duman-bekle"; wait_poll "ek duman işareti (phase_done_ext_smoke.json)" m_smoke; continue; fi
        if ! m_ext; then
            if own_done "$RUN"; then CUR_STEP="ext:bekle"; wait_poll "Mk1 birleşik ek koşu işareti (phase_done_ext.json)" m_ext; else run_cycle ext; fi
            continue
        fi
        if ! m_lock; then CUR_STEP="kilit-bekle"; wait_poll "ana kilit IEEE39 (analiz_kumesi_kilidi_ieee39.json)" m_lock; continue; fi
        finish
    done
}

lock_run() {   # --lock-run: koordinatör TDS işi için cpu.lock
    MAIN_TREE="$(git -C "$SELF_DIR" rev-parse --show-toplevel 2>/dev/null)" || MAIN_TREE="$(cd "$SELF_DIR/.." && pwd)"; WT="$(dirname "$MAIN_TREE")/ieee39-uretim-mk$K"; find_py      # yalnız python'u bulmak için; git gerekmez
    pyh lock-acquire "$MDIR/cpu.lock" koordinator "$K" "$MYPID" "${LOCKCMD[*]}" >/dev/null || die "cpu.lock başka süreçte: $(cut -c1-200 "$MDIR/cpu.lock" 2>/dev/null)"; HELD_CPU=1
    "${LOCKCMD[@]}"; local rc=$?; unlock_cpu; exit $rc
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    trap 'kill_step_tree; release_locks' EXIT
    trap 'log "sinyal alındı; TDS ağacı öldürülüyor, çıkılıyor"; kill_step_tree; release_locks; exit 130' INT TERM
    if (( ${#LOCKCMD[@]} )); then lock_run; fi
    if [[ -z "${IEEE39_STAGE2:-}" ]]; then bootstrap
    else
        MAIN_TREE="$IEEE39_MAIN_TREE"; PY="$IEEE39_PY"; PINNED="$IEEE39_PINNED"; WT="$IEEE39_WT"; HELD_SURUCU=0       # surucu.lock'u üst süreç tutar
        log "aşama 2: sabitlenmiş ağaçtaki sürücü ($WT, commit ${PINNED:0:10})"
        main_loop
    fi
fi
