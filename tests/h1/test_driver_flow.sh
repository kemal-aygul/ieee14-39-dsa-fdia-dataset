#!/usr/bin/env bash
# H1 TEST İSKELESİ: ieee39_makine.sh iki makinelik (Mk1 + Mk2) uçtan uca durum makinesi sınaması; HİÇBİR TDS ya da gerçek full39/code_test39 YOK:
# sahte uzak depoda bu betikler python KISA DEVRE betikleriyle değiştirilir (aynı komut satırı arayüzü, deterministik küçük çıktılar). Sınanan: kilitler, önyükleme, F0, P1–P4, Y1–Y3
# (anlık görüntü dışa aktarma, Mk1 sync/pay push'u, Mk2 karşılaştırması), bekleme durumları (ana/duman/ek/kilit işaretleri), ek koşu, MAKINE_TAMAM, push'lar, HEARTBEAT.
#   bash tests/h1/test_driver_flow.sh <geçici klasör (boşluksuz yol)>
REAL="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; SC="$1"; [[ -n "$SC" ]] || { echo "kullanım"; exit 64; }
PYX="${ANDES_PY:-E:/1001 projesi 2026/book chapter/.venv-andes/Scripts/python.exe}"
rm -rf "$SC"; mkdir -p "$SC"; SC="$(cd "$SC" && pwd)"; export PYTHONIOENCODING=utf-8 ANDES_PY="$PYX" IEEE39_POLL_S=2 IEEE39_WATCH_S=5 IEEE39_HB_S=3600
FAIL=0; ok() { echo "PASS $1"; }; bad() { echo "FAIL $1 ${2:-}"; FAIL=$((FAIL + 1)); }
t() { if eval "$2"; then ok "$1"; else bad "$1" "[$2]"; fi; }
lf() { tr -d '\r'; }
ORI="$SC/origin.git"; git init -q --bare "$ORI"; export GIT_CONFIG_GLOBAL="$SC/gitconfig"; printf '[core]\n\tautocrlf = true\n[user]\n\tname = t\n\temail = t@example.com\n' > "$GIT_CONFIG_GLOBAL"
mkdir -p "$SC/bin"; cat > "$SC/bin/gh" <<'GHEOF'
#!/usr/bin/env bash
case "$*" in
  "auth status") exit 0;;
  "api user --jq .login") echo "$GH_USER";;
  *"permissions.push"*) echo "true";;
  *) exit 1;;
esac
GHEOF
chmod +x "$SC/bin/gh"; export PATH="$SC/bin:$PATH"
# ---- kısa devre betikleri ve plan
SEED="$SC/seed"; git clone -q "$ORI" "$SEED" 2>/dev/null; cd "$SEED" || exit 1; git checkout -q -b main 2>/dev/null; mkdir -p generator on_kayit runs/ieee39_codetest_v2; echo x > README.md; echo x > runs/ieee39_codetest_v2/manifest.json
cp "$REAL/generator/ieee39_makine.sh" generator/; echo "dummy" > generator/gen_core39.py; echo "dummy" > requirements-andes.txt; echo '{}' > on_kayit/ieee39_freeze.json
cat > on_kayit/ieee39_shard_plan.json <<'EOF'
{"schema": "ieee39_shard_plan/1", "n_machines": 2, "github": {"1": "user1", "2": "user2"}, "runs": {"main": {"1": [0], "2": [1]}, "ext": {"1": [60], "2": [61]}}}
EOF
printf 'import sys\nsys.exit(0)\n' > verify_locks.py
cat > generator/full39.py <<'EOF'
# KISA DEVRE (test): full39.py komut satırı arayüzünün sahtesi
import sys, os, json, hashlib, re
a = sys.argv[1:]
def arg(n, d=None): return a[a.index(n) + 1] if n in a else d
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
ROOT = os.path.dirname(os.path.abspath(__file__)); RUNS = os.path.join(ROOT, '..', 'runs')
h = hashlib.sha256(); [h.update(open(os.path.join(ROOT, f), 'rb').read()) for f in ('gen_core39.py', 'full39.py')]; v8 = h.hexdigest()[:8]
run = 'ieee39_full_v1' + (f'_ext_{v8}' if '--ext' in a else ''); K = int(arg('--shard', 0)); part = os.path.join(RUNS, f'{run}_parca{K}')
def parts():
    i = a.index('--parts') + 1; out = []
    while i < len(a) and not a[i].startswith('--'): out.append(a[i]); i += 1
    return out
if '--step' in a:
    n = int(arg('--step')[1]); os.makedirs(part, exist_ok=True)
    if n > 1 and not os.path.exists(os.path.join(part, f'sync_Y{n - 1}.json')): sys.exit('önce eşitleme')
    if not os.path.exists(os.path.join(part, 'manifest.json')): json.dump(dict(shard=K, run=run), open(os.path.join(part, 'manifest.json'), 'w'))
    open(os.path.join(part, f'data_P{n}.txt'), 'w').write(f'mk{K} {run} P{n}\n')
    files = {f: sha(os.path.join(part, f)) for f in sorted(os.listdir(part)) if not f.startswith(('phase_done_', 'pay_', 'audit'))}
    json.dump(dict(step=f'P{n}', shard=K, run=run, n_tds=10 * n, crashes=0, files=files), open(os.path.join(part, f'phase_done_P{n}.json'), 'w'), indent=1)
elif '--sync' in a:
    n = int(arg('--sync')[1]); ps = parts(); shas = {}
    for p in ps:
        pdf = os.path.join(p, f'phase_done_P{n}.json')
        if not os.path.exists(pdf): sys.exit(76)
        d = json.load(open(pdf)); shas[str(d['shard'])] = d['files'][f'data_P{n}.txt']
        if sha(os.path.join(p, f'data_P{n}.txt')) != shas[str(d['shard'])]: sys.exit('SHA uyuşmazlığı')
    json.dump(dict(sync=f'Y{n}', run=run, inputs=shas), open(os.path.join(part, f'sync_Y{n}.json'), 'w'), indent=1)
    if K == 1:
        seq = 1 + max([int(m.group(1)) for f in os.listdir(part) for m in [re.fullmatch(r'pay_(\d+)\.json', f)] if m] + [0]); json.dump(dict(seq=seq, decision=None), open(os.path.join(part, f'pay_{seq}.json'), 'w'))
elif '--pay' in a:
    os.makedirs(part, exist_ok=True); seq = 1 + max([int(m.group(1)) for f in os.listdir(part) for m in [re.fullmatch(r'pay_(\d+)\.json', f)] if m] + [0]); json.dump(dict(seq=seq, decision=None, via='pay'), open(os.path.join(part, f'pay_{seq}.json'), 'w'))
else: sys.exit('desteklenmeyen kip (kısa devre)')
EOF
cat > generator/audit_raw39.py <<'EOF'
import sys, os, json
json.dump(dict(pass_=True), open(os.path.join(sys.argv[1], 'audit.json'), 'w'))
EOF
cat > generator/code_test39.py <<'EOF'
import sys, os, json
out = sys.argv[sys.argv.index('--out') + 1]; d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', out); os.makedirs(d, exist_ok=True); json.dump(dict(all_pass=True), open(os.path.join(d, 'report.json'), 'w'))
EOF
cat > generator/compare39.py <<'EOF'
import sys, os, json
json.dump({'pass': True}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', sys.argv[1], 'compare_v2.json'), 'w'))
EOF
S6=on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S6.md; : > "$S6"
for f in generator/full39.py generator/gen_core39.py generator/code_test39.py generator/compare39.py generator/ieee39_makine.sh generator/audit_raw39.py verify_locks.py requirements-andes.txt on_kayit/ieee39_shard_plan.json on_kayit/ieee39_freeze.json; do echo "| $f | $("$PYX" -c "import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$f") |" >> "$S6"; done
git add -A >/dev/null 2>&1; git commit -q -m "C1" ; git push -q origin main 2>/dev/null; C1="$(git rev-parse HEAD)"
V8="$("$PYX" -c "import hashlib,sys; h=hashlib.sha256(); [h.update(open('generator/'+f,'rb').read()) for f in ('gen_core39.py','full39.py')]; print(h.hexdigest()[:8])")"
cd "$SC" || exit 1
for m in 1 2; do mkdir -p "m$m"; git clone -q "$ORI" "m$m/proje" 2>/dev/null; git -C "m$m/proje" config user.name "user$m"; git -C "m$m/proje" config user.email "$m+user$m@users.noreply.github.com"; done
launch() { local m=$1; ( cd "$SC/m$m/proje" && LOCALAPPDATA="$SC/m$m/localapp" GH_USER="user$m" bash generator/ieee39_makine.sh "$m" > "$SC/m$m/driver.log" 2>&1; echo $? > "$SC/m$m/rc" ) & }
rm -f "$SC"/m1/rc "$SC"/m2/rc; launch 1; launch 2
rexist() { git -C "$ORI" cat-file -e "$1" 2>/dev/null; }
waitfor() { local i; for ((i = 0; i < ${2:-90}; i++)); do eval "$1" && return 0; sleep 2; done; return 1; }
echo "===== ana koşu: F0, P1–P4, Y1–Y3 (iki makine)"
t "Mk1 F0 kanıtı push edildi" 'waitfor "rexist uretim/ieee39-mk1:runs/ieee39_codetest_mk1/compare_v2.json"'
t "Mk2 F0 kanıtı push edildi" 'waitfor "rexist uretim/ieee39-mk2:runs/ieee39_codetest_mk2/compare_v2.json"'
for m in 1 2; do t "mk$m: ana koşu P4 + audit push edildi" 'waitfor "rexist uretim/ieee39-mk$m:runs/ieee39_full_v1_parca$m/phase_done_P4.json" 120'; done
for y in 1 2 3; do
    t "Mk1 sync_Y$y.json + pay push edildi" 'rexist "uretim/ieee39-mk1:runs/ieee39_full_v1_parca1/sync_Y$y.json" && rexist "uretim/ieee39-mk1:runs/ieee39_full_v1_parca1/pay_$y.json"'
    t "Mk2 sync_Y$y.json Mk1'inkiyle aynı içerik (satır sonu normalleştirilmiş)" 'diff <(git -C "$ORI" show uretim/ieee39-mk1:runs/ieee39_full_v1_parca1/sync_Y$y.json | lf) <(lf < "$SC/m2/ieee39-uretim-mk2/runs/ieee39_full_v1_parca2/sync_Y$y.json") >/dev/null'
done
t "çalışma ağaçları proje yanında (ieee39-uretim-mk1/2)" '[[ -e "$SC/m1/ieee39-uretim-mk1/.git" && -e "$SC/m2/ieee39-uretim-mk2/.git" ]]'
t "HEARTBEAT iki dalda" 'rexist uretim/ieee39-mk1:HEARTBEAT && rexist uretim/ieee39-mk2:HEARTBEAT'
t "commit gövdesinde SHA manifesti" 'git -C "$ORI" log uretim/ieee39-mk1 -n 20 --format=%B | grep -q "manifest (SHA-256 dosya)"'
t "anlık görüntü yalnız manifestteki dosyaları içeriyor (veri, manifest, phase_done, sync)" '[[ -z "$(ls "$SC"/m2/localapp/ieee39/mk2/snap/*/ 2>/dev/null | grep -Ev "^(phase_done_P[0-9]\.json|sync_Y[0-9]\.json|data_P[0-9]\.txt|manifest\.json)$|^$|^/")" ]]'
t "sürücüler ana işaret bekliyor (çıkmadılar)" '[[ ! -f "$SC/m1/rc" && ! -f "$SC/m2/rc" ]]'
echo "===== koordinatör işaretleri (Mk1 koordinatörünü taklit eden ayrı klon): main'e yalnız işaret dosyaları"
COORD="$SC/coord"; git clone -q "$ORI" "$COORD" 2>/dev/null; git -C "$COORD" config user.name coord; git -C "$COORD" config user.email c@x
push_marker() { mkdir -p "$(dirname "$COORD/$1")"; echo '{}' > "$COORD/$1"; git -C "$COORD" add -A >/dev/null 2>&1; git -C "$COORD" commit -q -m "işaret $1"; git -C "$COORD" push -q origin main 2>/dev/null; }
push_marker runs/ieee39_full_v1/phase_done_main.json; push_marker "runs/ieee39_full_v1_ext_smoke_$V8/phase_done_ext_smoke.json"
for m in 1 2; do t "mk$m: ek koşu P4 push edildi (ana işaret + duman işareti sonrası)" 'waitfor "rexist uretim/ieee39-mk$m:runs/ieee39_full_v1_ext_${V8}_parca$m/phase_done_P4.json" 150'; done
t "ek koşu Mk1 sync_Y3 push" 'rexist "uretim/ieee39-mk1:runs/ieee39_full_v1_ext_${V8}_parca1/sync_Y3.json"'
t "sürücüler ek işareti bekliyor" '[[ ! -f "$SC/m1/rc" && ! -f "$SC/m2/rc" ]]'
push_marker "runs/ieee39_full_v1_ext_$V8/phase_done_ext.json"; push_marker on_kayit/analiz_kumesi_kilidi_ieee39.json
for m in 1 2; do t "mk$m: MAKINE_TAMAM push edildi" 'waitfor "rexist uretim/ieee39-mk$m:MAKINE_TAMAM" 90'; done
t "Mk1 özet dosyası" 'rexist uretim/ieee39-mk1:runs/ieee39_makine_mk1_ozet.json'
for m in 1 2; do t "mk$m: sürücü çıkış kodu 0" 'waitfor "[[ -f $SC/m$m/rc ]]" 30 && [[ "$(cat $SC/m$m/rc)" == 0 ]]'; done
t "main dalına sürücüler push etmedi (yalnız koordinatör işaretleri)" '[[ "$(git -C "$ORI" log main --format=%an | sort -u | tr "\n" " ")" == *coord* && "$(git -C "$ORI" log main --format=%an | grep -c "user[12]")" == 0 ]]'
t "makine dalında main'in koordinatör işareti YOK (origin/main birleştirilmedi)" '! git -C "$ORI" cat-file -e uretim/ieee39-mk1:runs/ieee39_full_v1/phase_done_main.json 2>/dev/null'
t "kilitler bırakıldı" '[[ ! -e "$SC/m1/localapp/ieee39/cpu.lock" && ! -e "$SC/m1/localapp/ieee39/surucu.lock" && ! -e "$SC/m2/localapp/ieee39/surucu.lock" ]]'
t "sahte crash/HALT yok" '! rexist uretim/ieee39-mk1:HALT.json && ! rexist uretim/ieee39-mk2:HALT.json'
echo "===== B2: Mk1 sürücüsü bir BEKLIYOR işaretini görünce payları yeniden dağıtır (sürücüler bittikten sonra watch_pay doğrudan çağrılır)"
B2C="$SC/b2c"; git clone -q -b uretim/ieee39-mk2 "$ORI" "$B2C" 2>/dev/null; git -C "$B2C" config user.name u2; git -C "$B2C" config user.email u2@x
echo '{"run": "ieee39_full_v1", "kind": "budget", "n_tds": 5, "crashes": 0, "machine": 2}' > "$B2C/BEKLIYOR.json"; git -C "$B2C" add -A >/dev/null 2>&1; git -C "$B2C" commit -q -m "BEKLIYOR (test)"; git -C "$B2C" push -q origin uretim/ieee39-mk2 2>/dev/null
export LOCALAPPDATA="$SC/m1/localapp"; source "$REAL/generator/ieee39_makine.sh" 1 >/dev/null 2>&1; PY="$PYX"; WT="$SC/m1/ieee39-uretim-mk1"; NM=2; RUN=ieee39_full_v1
NPAY0="$(ls "$WT"/runs/ieee39_full_v1_parca1/pay_*.json | wc -l)"; fetch_all; watch_pay >/dev/null 2>&1
t "watch_pay: yeni pay_<n>.json yazıldı ve push edildi" '[[ "$(ls "$WT"/runs/ieee39_full_v1_parca1/pay_*.json | wc -l)" -eq $((NPAY0 + 1)) ]] && rexist "uretim/ieee39-mk1:runs/ieee39_full_v1_parca1/pay_$((NPAY0 + 1)).json"'
watch_pay >/dev/null 2>&1; t "aynı durum için ikinci watch_pay yeni pay yazmaz (işlenmiş)" '[[ "$(ls "$WT"/runs/ieee39_full_v1_parca1/pay_*.json | wc -l)" -eq $((NPAY0 + 1)) ]]'
git -C "$B2C" rm -q BEKLIYOR.json; git -C "$B2C" commit -q -m "BEKLIYOR kaldırıldı (test)"; git -C "$B2C" push -q origin uretim/ieee39-mk2 2>/dev/null; fetch_all
echo '{"kind": "budget", "machine": 1, "n_tds": 5, "crashes": 0}' > "$WT/runs/ieee39_full_v1_parca1/BEKLIYOR.json"; rm -f "$MKD"/state/handled_pay_*; NPAY1="$(ls "$WT"/runs/ieee39_full_v1_parca1/pay_*.json | wc -l)"
watch_pay >/dev/null 2>&1; t "watch_pay: Mk1'in KENDİ BEKLIYOR'u da pay yeniden dağıtımını tetikler (c)" '[[ "$(ls "$WT"/runs/ieee39_full_v1_parca1/pay_*.json | wc -l)" -ge $((NPAY1 + 1)) ]]'
rm -f "$WT/runs/ieee39_full_v1_parca1/BEKLIYOR.json"; ( RUN=ieee39_full_v1; bekliyor_exit wait_timeout "test" ) >/dev/null 2>&1; BRC=$?
t "B-1: bekleme zaman aşımı çıkış 75; kök BEKLEME_ASIMI.json push edildi, kök BEKLIYOR.json YOK (pay işareti sayılmaz)" '[[ $BRC -eq 75 ]] && rexist uretim/ieee39-mk1:BEKLEME_ASIMI.json && ! rexist uretim/ieee39-mk1:BEKLIYOR.json'
echo; [[ $FAIL -eq 0 ]] && echo "SONUÇ: HEPSİ GEÇTİ" || { echo "SONUÇ: BAŞARISIZ ($FAIL)"; tail -n 15 "$SC/m1/driver.log" "$SC/m2/driver.log"; }; exit $FAIL
