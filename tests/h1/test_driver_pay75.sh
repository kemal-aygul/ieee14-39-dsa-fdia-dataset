#!/usr/bin/env bash
# H1 TEST İSKELESİ (kod gate 3, nb2): Mk1 sürücüsünün kendi çıkış 75'i: full39 KISA DEVRESİ 75 döner, `--pay` tavanı kullanımın üstüne çıkarmaz → sürücü TDS'siz bekler (adım yeniden çalıştırılmaz),
# durum değişince (imza) yeni pay ve artış gelince adım sürer; pay_loop HALT yok. TDS yok.
#   bash tests/h1/test_driver_pay75.sh <geçici klasör (boşluksuz yol)>
REAL="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; SC="$1"; [[ -n "$SC" ]] || { echo "kullanım"; exit 64; }
PYX="${ANDES_PY:-E:/1001 projesi 2026/book chapter/.venv-andes/Scripts/python.exe}"
rm -rf "$SC"; mkdir -p "$SC"; SC="$(cd "$SC" && pwd)"; export PYTHONIOENCODING=utf-8 ANDES_PY="$PYX" IEEE39_POLL_S=2 IEEE39_WATCH_S=5 IEEE39_HB_S=100000 IEEE39_PUSH_BACKOFF=1
FAIL=0; ok() { echo "PASS $1"; }; bad() { echo "FAIL $1 ${2:-}"; FAIL=$((FAIL + 1)); }
t() { if eval "$2"; then ok "$1"; else bad "$1" "[$2]"; fi; }
alive() { "$PYX" -c "import psutil,sys; sys.exit(0 if psutil.pid_exists(int(sys.argv[1])) else 1)" "$1"; }
ORI="$SC/origin.git"; git init -q --bare "$ORI"; export GIT_CONFIG_GLOBAL="$SC/gitconfig"; printf '[core]\n\tautocrlf = true\n[user]\n\tname = t\n\temail = t@example.com\n' > "$GIT_CONFIG_GLOBAL"
mkdir -p "$SC/bin"; cat > "$SC/bin/gh" <<'GHEOF'
#!/usr/bin/env bash
case "$*" in
  "auth status") exit 0;;
  "api user --jq .login") echo "user1";;
  *"permissions.push"*) echo "true";;
  *) exit 1;;
esac
GHEOF
chmod +x "$SC/bin/gh"; export PATH="$SC/bin:$PATH"
SEED="$SC/seed"; git clone -q "$ORI" "$SEED" 2>/dev/null; cd "$SEED" || exit 1; git checkout -q -b main 2>/dev/null; mkdir -p generator on_kayit runs/ieee39_codetest_v2; echo x > README.md
cp "${DRIVER_SRC:-$REAL/generator/ieee39_makine.sh}" generator/; echo "dummy" > generator/gen_core39.py; echo "dummy" > requirements-andes.txt; echo '{}' > on_kayit/ieee39_freeze.json
cat > on_kayit/ieee39_shard_plan.json <<'EOF'
{"schema": "ieee39_shard_plan/1", "n_machines": 1, "github": {"1": "user1"}, "runs": {"main": {"1": [0]}, "ext": {"1": [60]}}}
EOF
printf 'import sys\nsys.exit(0)\n' > verify_locks.py
cat > generator/full39.py <<'EOF'
# KISA DEVRE (test): ilk --step çağrısı 75 (BEKLIYOR budget) döner; --pay tavanı mode dosyasına göre verir
import sys, os, json, hashlib, re
a = sys.argv[1:]; D = os.environ['STUB_DIR']; ROOT = os.path.dirname(os.path.abspath(__file__)); part = os.path.join(ROOT, '..', 'runs', 'ieee39_full_v1_parca1')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
if '--step' in a:
    open(os.path.join(D, 'steps'), 'a').write('x\n'); n = len(open(os.path.join(D, 'steps')).read().split())
    os.makedirs(part, exist_ok=True)
    if n == 1:
        json.dump(dict(kind='budget', machine=1, n_tds=100, crashes=0, pay_seq=0), open(os.path.join(part, 'BEKLIYOR.json'), 'w')); sys.exit(75)
    if os.path.exists(os.path.join(part, 'BEKLIYOR.json')): os.remove(os.path.join(part, 'BEKLIYOR.json'))
    json.dump(dict(shard=1), open(os.path.join(part, 'manifest.json'), 'w'))
    files = {f: sha(os.path.join(part, f)) for f in sorted(os.listdir(part)) if f in ('manifest.json',)}
    json.dump(dict(step='P1', shard=1, n_tds=100, crashes=0, files=files), open(os.path.join(part, 'phase_done_P1.json'), 'w'))
elif '--pay' in a:
    cap = 100 if open(os.path.join(D, 'mode')).read().strip() == 'stuck' else 150
    seq = 1 + max([int(m.group(1)) for f in os.listdir(part) for m in [re.fullmatch(r'pay_(\d+)\.json', f)] if m] + [0])
    json.dump(dict(seq=seq, decision=None, budget_cap={'1': cap}, crash_cap={'1': 5}), open(os.path.join(part, f'pay_{seq}.json'), 'w'))
elif '--sync' in a: sys.exit(76)                                               # eşitleme: parçalar hazır değil → sürücü bekler (HALT değil)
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
git add -A >/dev/null 2>&1; git commit -q -m "C1"; git push -q origin main 2>/dev/null
cd "$SC" || exit 1; mkdir -p m1; git clone -q "$ORI" m1/proje 2>/dev/null; git -C m1/proje config user.name user1; git -C m1/proje config user.email "1+user1@users.noreply.github.com"
LA="$SC/m1/localapp"; SD="$SC/stubdir"; mkdir -p "$SD"; echo stuck > "$SD/mode"; PART="$SC/m1/ieee39-uretim-mk1/runs/ieee39_full_v1_parca1"
launch() { ( cd "$SC/m1/proje" && export LOCALAPPDATA="$LA" STUB_DIR="$SD" && exec bash generator/ieee39_makine.sh 1 "$@" > "$SC/m1/driver.log" 2>&1 ) & DPID=$!; }
waitfor() { local i; for ((i = 0; i < ${2:-60}; i++)); do eval "$1" && return 0; sleep 1; done; return 1; }
nsteps() { wc -w < "$SD/steps" 2>/dev/null | tr -d ' '; }
p1_done() { [[ -f "$PART/phase_done_P1.json" && "$(nsteps)" == 2 ]]; }
launch
t "Mk1 P1 çıkış 75 verdi; sürücü pay hesapladı ve TDS'siz beklemeye geçti" 'waitfor "grep -q \"kullanımı aşmıyor\" $SC/m1/driver.log" 120'
sleep 6; t "bekleme sürerken adım YENİDEN çalıştırılmadı (yalnız 1 çağrı), sürücü canlı, HALT yok" '[[ "$(nsteps)" == 1 ]] && kill -0 $DPID 2>/dev/null && [[ ! -e "$SC/m1/ieee39-uretim-mk1/HALT.json" ]]'
echo ok > "$SD/mode"; : > "$PART/phase_done_P9.json"                       # durum imzası değişir (diğer makine phase_done'ı gibi) ve yeni pay artış verir
t "imza değişince yeni pay (tavan 150 > kullanım 100) ve adım yeniden çalıştı, P1 tamam" 'waitfor p1_done 90'
t "pay_loop/HALT yok" '! grep -q "pay_loop" "$SC/m1/driver.log" && [[ ! -e "$SC/m1/ieee39-uretim-mk1/HALT.json" ]]'
kill -TERM $DPID 2>/dev/null; waitfor "! kill -0 $DPID 2>/dev/null" 40
echo; [[ $FAIL -eq 0 ]] && echo "SONUÇ: HEPSİ GEÇTİ" || { echo "SONUÇ: BAŞARISIZ ($FAIL)"; tail -n 14 "$SC/m1/driver.log"; }; exit $FAIL
