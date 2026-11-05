#!/usr/bin/env bash
# H1 TEST İSKELESİ (B3): sürücü TDS alt sürecini YETİM bırakmamalı. Tek makineli sahte depo; full39 KISA DEVRESİ P1'de bir "işçi" süreç başlatıp uyur (TDS yok).
#   (a) sürücüye SIGTERM → python + işçi ölür, kilitler bırakılır;  (b) çalışırken HALT (heartbeat push hatası) → python + işçi ölür, çıkış 2, HALT.json.
#   bash tests/h1/test_driver_kill.sh <geçici klasör (boşluksuz yol)>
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
# KISA DEVRE (test): P adımı bir işçi süreç başlatıp uyur
import sys, os, subprocess, time
if '--step' in sys.argv:
    w = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'])
    open(os.environ['STUB_PIDF'], 'w').write(f'{os.getpid()} {w.pid}')
    time.sleep(600)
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
LA="$SC/m1/localapp"; PIDF="$SC/pids"
launch() { rm -f "$PIDF" "$SC/m1/rc"; ( cd "$SC/m1/proje" && export LOCALAPPDATA="$LA" STUB_PIDF="$PIDF" && exec bash generator/ieee39_makine.sh 1 "$@" > "$SC/m1/driver.log" 2>&1 ) & DPID=$!; }
waitfor() { local i; for ((i = 0; i < ${2:-60}; i++)); do eval "$1" && return 0; sleep 1; done; return 1; }
echo "===== (a) SIGTERM"
launch; t "TDS alt süreci (stub + işçi) başladı" 'waitfor "[[ -s $PIDF ]]" 90'
read -r SP WP < "$PIDF"; t "stub ve işçi canlı" 'alive $SP && alive $WP'; t "cpu.lock ve surucu.lock tutuluyor" '[[ -e "$LA/ieee39/cpu.lock" && -e "$LA/ieee39/surucu.lock" ]]'
kill -TERM $DPID; t "sürücü SIGTERM ile çıktı" 'waitfor "! kill -0 $DPID 2>/dev/null" 40'
t "stub ÖLDÜ (yetim kalmadı)" '! alive $SP'; t "işçi ÖLDÜ (yetim kalmadı)" '! alive $WP'
t "kilitler bırakıldı" '[[ ! -e "$LA/ieee39/cpu.lock" && ! -e "$LA/ieee39/surucu.lock" ]]'
echo "===== (b) çalışırken HALT (heartbeat push hatası)"
IEEE39_HB_S=1 launch --reapproved; t "yeniden başladı; TDS alt süreci çalışıyor" 'waitfor "[[ -s $PIDF ]]" 90'
read -r SP WP < "$PIDF"; t "stub ve işçi canlı (b)" 'alive $SP && alive $WP'
git -C "$SC/m1/proje" remote set-url origin "$SC/yok/yok.git"
t "sürücü HALT ile çıktı" 'waitfor "! kill -0 $DPID 2>/dev/null" 60'
wait $DPID 2>/dev/null; RC=$?
t "stub ÖLDÜ (b)" '! alive $SP'; t "işçi ÖLDÜ (b)" '! alive $WP'
t "HALT.json yazıldı (neden push_fail)" 'grep -q push_fail "$SC/m1/ieee39-uretim-mk1/HALT.json"'
t "kilitler bırakıldı (b)" '[[ ! -e "$LA/ieee39/cpu.lock" && ! -e "$LA/ieee39/surucu.lock" ]]'
echo "===== (c) BELGELENEN durdurma yöntemi: /usr/bin/kill -W -s TERM <surucu.lock pid'i = Windows pid'i>"
git -C "$SC/m1/proje" remote set-url origin "$ORI"
launch --reapproved; t "(c) TDS alt süreci çalışıyor" 'waitfor "[[ -s $PIDF ]]" 90'
read -r SP WP < "$PIDF"; LP="$("$PYX" -c "import json,sys; print(json.load(open(sys.argv[1]))['pid'])" "$LA/ieee39/surucu.lock")"
t "(c) surucu.lock pid'i canlı (psutil + başlangıç zamanı, sürücünün kendi denetimi gibi)" 'alive $LP'
if [[ "$(uname -s)" == MINGW* || "$(uname -s)" == MSYS* ]]; then /usr/bin/kill -W -s TERM "$LP"; else kill -TERM "$LP"; fi
t "(c) sürücü durdu (en çok 40 sn; bekleme sırasında 15 dk'ya kadar sürebilir)" 'waitfor "! alive $LP" 40'
t "(c) stub ÖLDÜ" '! alive $SP'; t "(c) işçi ÖLDÜ" '! alive $WP'
t "(c) kilitler bırakıldı" '[[ ! -e "$LA/ieee39/cpu.lock" && ! -e "$LA/ieee39/surucu.lock" ]]'
t "(c) günlük: sinyal alındı" 'grep -q "sinyal alındı" "$SC/m1/driver.log"'
echo; [[ $FAIL -eq 0 ]] && echo "SONUÇ: HEPSİ GEÇTİ" || { echo "SONUÇ: BAŞARISIZ ($FAIL)"; tail -n 12 "$SC/m1/driver.log"; }; exit $FAIL
