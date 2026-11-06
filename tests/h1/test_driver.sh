#!/usr/bin/env bash
# H1 TEST İSKELESİ: ieee39_makine.sh için TDS'siz sınamalar (yardımcılar + sahte uzak depoyla önyükleme/HALT yolu; `gh` kısa devre betiğiyle).
#   bash tests/h1/test_driver.sh <geçici klasör (boşluksuz yol)>
# Gerçek full39/code_test39 çalıştırılmaz: sahte depoda verify_locks.py bilerek başarısız olur → F0'da HALT (TDS'ye varmadan).
REAL="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"; SC="$1"; [[ -n "$SC" ]] || { echo "kullanım: test_driver.sh <klasör>"; exit 64; }
PYX="${ANDES_PY:-E:/1001 projesi 2026/book chapter/.venv-andes/Scripts/python.exe}"
rm -rf "$SC"; mkdir -p "$SC"; SC="$(cd "$SC" && pwd)"
export LOCALAPPDATA="$SC/localapp" ANDES_PY="$PYX" PYTHONIOENCODING=utf-8 IEEE39_POLL_S=2 IEEE39_WATCH_S=5
FAIL=0; ok() { echo "PASS $1"; }; bad() { echo "FAIL $1 ${2:-}"; FAIL=$((FAIL + 1)); }
t() { if eval "$2"; then ok "$1"; else bad "$1" "[$2]"; fi; }

echo "===== yardımcılar (kaynak olarak yüklenir; ana akış çalışmaz)"
source "$REAL/generator/ieee39_makine.sh" 1 >/dev/null 2>&1; PY="$PYX"
t "bash -n" 'bash -n "$REAL/generator/ieee39_makine.sh"'
# kimlik kuralı: tam eşleşme ya da "*" (herhangi bir kullanıcı); boş kullanıcı asla
t "login_ok: aynı ad kabul" 'login_ok ali ali'
t "login_ok: farklı ad red" '! login_ok ali veli'
t "login_ok: * herhangi bir adı kabul" 'login_ok "*" veli'
t "login_ok: * ile boş kullanıcı red" '! login_ok "*" ""'
t "login_ok: plan boşsa red" '! login_ok "" veli'
# kilit: aynı pid yeniden alınabilir; başka CANLI süreç tutuyorsa meşgul; ölü süreç bayat
LK="$SC/x.lock"; ( sleep 60 ) & SPID=$!; if [[ -r /proc/$SPID/winpid ]]; then SW="$(cat /proc/$SPID/winpid)"; else SW=$SPID; fi
t "lock: ilk alım" 'pyh lock-acquire "$LK" test 1 "$MYPID" cmd >/dev/null'
t "lock: aynı pid ikinci alım (yeniden giriş)" 'pyh lock-acquire "$LK" test 1 "$MYPID" cmd >/dev/null'
t "lock: başka canlı süreç meşgul görür (çıkış 1)" '! pyh lock-acquire "$LK" test 1 "$SW" cmd >/dev/null'
pyh lock-release "$LK" "$MYPID"; t "lock: bırakılınca dosya yok" '[[ ! -e "$LK" ]]'
echo '{"pid": 99999999, "start": 1.0, "host": "x", "mk": 1, "role": "x", "cmd": "x"}' > "$LK"; t "lock: bayat (ölü pid) devralınır" 'pyh lock-acquire "$LK" test 1 "$MYPID" cmd >/dev/null'
pyh lock-release "$LK" "$MYPID"; kill $SPID 2>/dev/null
# S6 doğrulaması
S6D="$SC/s6t"; mkdir -p "$S6D/generator" "$S6D/on_kayit"; for f in generator/full39.py generator/gen_core39.py generator/code_test39.py generator/compare39.py generator/ieee39_makine.sh generator/audit_raw39.py verify_locks.py requirements-andes.txt on_kayit/ieee39_shard_plan.json on_kayit/ieee39_freeze.json; do echo "içerik $f" > "$S6D/$f"; done
( for f in generator/full39.py generator/gen_core39.py generator/code_test39.py generator/compare39.py generator/ieee39_makine.sh generator/audit_raw39.py verify_locks.py requirements-andes.txt on_kayit/ieee39_shard_plan.json on_kayit/ieee39_freeze.json; do echo "| \`$f\` | $(pyh sha "$S6D/$f") |"; done ) > "$S6D/S6.md"
t "s6-verify: doğru SHA'lar geçer" 'pyh s6-verify "$S6D/S6.md" "$S6D" >/dev/null'
echo "değişti" >> "$S6D/generator/compare39.py"; t "s6-verify: değişen dosya yakalanır" '! pyh s6-verify "$S6D/S6.md" "$S6D" >/dev/null'
grep -v 'audit_raw39' "$S6D/S6.md" > "$S6D/S6b.md"; t "s6-verify: SHA satırı eksik dosya yakalanır" '! pyh s6-verify "$S6D/S6b.md" "$S6D" >/dev/null'
# snap-prune, maxpay, norm-eq, plan-get, v8
SN="$SC/snap"; mkdir -p "$SN"; echo '{"files": {"a.json": "x"}}' > "$SN/phase_done_P1.json"; echo 1 > "$SN/a.json"; echo 2 > "$SN/gizli.txt"; pyh snap-prune "$SN" P1
t "snap-prune: manifest dışı dosya silinir, listelenen kalır" '[[ -f "$SN/a.json" && ! -f "$SN/gizli.txt" && -f "$SN/phase_done_P1.json" ]]'
MP="$SC/mp"; mkdir -p "$MP"; echo '{}' > "$MP/pay_2.json"; echo '{}' > "$MP/pay_10.json"; echo '{}' > "$MP/pay_x.json"; t "maxpay: en büyük sayısal n (10)" '[[ "$(pyh maxpay "$MP")" == *pay_10.json ]]'
printf 'a\r\nb\r\n' > "$SC/n1"; printf 'a\nb\n' > "$SC/n2"; t "norm-eq: CRLF/LF farkı yok sayılır" 'pyh norm-eq "$SC/n1" "$SC/n2"'; printf 'a\nc\n' > "$SC/n3"; t "norm-eq: içerik farkı yakalanır" '! pyh norm-eq "$SC/n1" "$SC/n3"'
echo '{"schema": "x", "n_machines": 4, "github": {"2": "kullanici2"}}' > "$SC/plan.json"; t "plan-get n/user" '[[ "$(pyh plan-get "$SC/plan.json" n)" == 4 && "$(pyh plan-get "$SC/plan.json" user 2)" == kullanici2 ]]'
t "v8 = code_version[:8] (full39+gen_core39 bayt birleşimi)" '[[ "$(pyh v8 "$REAL/generator")" == "$("$PY" -c "import hashlib; h=hashlib.sha256(); [h.update(open(\"$(cygpath -m "$REAL")/generator/\"+f,\"rb\").read()) for f in (\"gen_core39.py\",\"full39.py\")]; print(h.hexdigest()[:8])")" ]]'

HR="$SC/hr"; mkdir -p "$HR"; echo '{"kind": "budget", "machine": 1, "n_tds": 50, "crashes": 0}' > "$HR/BEKLIYOR.json"
echo '{"budget_cap": {"1": 50}, "crash_cap": {"1": 2}}' > "$HR/pay_1.json"; t "pay-headroom: tavan = kullanım → artış yok (çıkış 1)" '! pyh pay-headroom "$HR"'
echo '{"budget_cap": {"1": 51}, "crash_cap": {"1": 2}}' > "$HR/pay_2.json"; t "pay-headroom: tavan > kullanım → artış var (0)" 'pyh pay-headroom "$HR"'
echo '{"kind": "crash", "machine": 1, "n_tds": 5, "crashes": 2}' > "$HR/BEKLIYOR.json"; echo '{"budget_cap": {"1": 99}, "crash_cap": {"1": 2}}' > "$HR/pay_3.json"; t "pay-headroom (crash): çökme tavanı = çökme → artış yok (1)" '! pyh pay-headroom "$HR"'
echo '{"budget_cap": {"1": 99}, "crash_cap": {"1": 3}}' > "$HR/pay_4.json"; t "pay-headroom (crash): çökme tavanı > çökme → artış var (0)" 'pyh pay-headroom "$HR"'
echo '{"kind": "wait_timeout", "machine": 1, "n_tds": 5}' > "$HR/BEKLIYOR.json"; t "pay-headroom: pay türü olmayan işaret pay beklemesi değil (0)" 'pyh pay-headroom "$HR"'
rm "$HR/BEKLIYOR.json"; t "pay-headroom: BEKLIYOR yoksa 0" 'pyh pay-headroom "$HR"'
echo "===== --lock-run (Mk1 koordinatör TDS işleri cpu.lock'u alır)"
( bash "$REAL/generator/ieee39_makine.sh" 1 --lock-run -- bash -c 'sleep 8' > "$SC/lockrun.log" 2>&1; echo $? > "$SC/lockrun.rc" ) &
sleep 4
t "lock-run: cpu.lock role=koordinator tutuluyor" 'grep -q koordinator "$LOCALAPPDATA/ieee39/cpu.lock"'
t "lock-run sürerken başka bir talip (sürücü) meşgul görür" '! pyh lock-acquire "$LOCALAPPDATA/ieee39/cpu.lock" surucu 1 "$MYPID" x >/dev/null'
wait; t "lock-run: komut bitince çıkış 0 ve kilit bırakıldı" '[[ "$(cat "$SC/lockrun.rc")" == 0 && ! -e "$LOCALAPPDATA/ieee39/cpu.lock" ]]'
ENVF="$SC/env_out.txt"; env -u PYTHONIOENCODING -u PYTHONUTF8 bash "$REAL/generator/ieee39_makine.sh" 1 --lock-run -- bash -c 'echo "$PYTHONIOENCODING $PYTHONUTF8" > "$0"' "$ENVF" > /dev/null 2>&1
t "sürücü PYTHONIOENCODING=utf-8 ve PYTHONUTF8=1'i KENDİSİ export eder (ortamda yokken)" '[[ "$(tr -d "" < "$ENVF")" == "utf-8 1" ]]'
echo "===== sahte uzak depo: önyükleme, eski dalı devralma, HALT"
ORI="$SC/origin.git"; MAIN="$SC/proje"; git init -q --bare "$ORI"; git clone -q "$ORI" "$MAIN" 2>/dev/null; cd "$MAIN" || exit 1
git config user.name test-user-1; git config user.email "1+test-user-1@users.noreply.github.com"; git checkout -q -b main 2>/dev/null
echo "eski" > README.md; git add -A; git commit -q -m "C0 eski main"; git push -q origin main 2>/dev/null; C0="$(git rev-parse HEAD)"
git checkout -q -b uretim/ieee39-mk1; mkdir -p makine_bilgisi; echo '{"cpu": "x"}' > makine_bilgisi/mk1.json; git add -A; git commit -q -m "makine bilgisi (§0a)"; git push -q origin uretim/ieee39-mk1 2>/dev/null
git checkout -q main; git branch -q -D uretim/ieee39-mk1                 # §0a sonrası yerel dal bırakılabilir/silinebilir; origin dalı eski main tabanlı kalır
mkdir -p generator on_kayit; cp "$REAL/generator/ieee39_makine.sh" generator/
for f in generator/full39.py generator/gen_core39.py generator/code_test39.py generator/compare39.py generator/audit_raw39.py requirements-andes.txt on_kayit/ieee39_freeze.json; do echo "içerik $f" > "$f"; done
printf 'import sys\nsys.exit(1)\n' > verify_locks.py                      # F0'ın ilk adımı: bilerek başarısız → HALT (TDS'ye varmadan)
echo '{"schema": "ieee39_shard_plan/1", "n_machines": 2, "github": {"1": "test-user-1", "2": "test-user-2"}, "runs": {"main": {"1": [0], "2": [1]}}}' > on_kayit/ieee39_shard_plan.json
( for f in generator/full39.py generator/gen_core39.py generator/code_test39.py generator/compare39.py generator/ieee39_makine.sh generator/audit_raw39.py verify_locks.py requirements-andes.txt on_kayit/ieee39_shard_plan.json on_kayit/ieee39_freeze.json; do echo "- $f $(pyh sha "$f")"; done ) > on_kayit/IEEE39_SOZLESME_DEGISIKLIK_S6.md
git add -A; git commit -q -m "C1 üretim dosyaları"; git push -q origin main 2>/dev/null; C1="$(git rev-parse HEAD)"
mkdir -p "$SC/bin"; cat > "$SC/bin/gh" <<'GHEOF'
#!/usr/bin/env bash
case "$*" in
  "auth status") exit 0;;
  "api user --jq .login") echo "test-user-1";;
  *"permissions.push"*) echo "true";;
  *) exit 1;;
esac
GHEOF
chmod +x "$SC/bin/gh"; export PATH="$SC/bin:$PATH"
git -C "$MAIN" status --porcelain > "$SC/main_status_before.txt"
bash "$MAIN/generator/ieee39_makine.sh" 1 > "$SC/run1.log" 2>&1; RC=$?
t "önyükleme + F0 HALT: çıkış 2" '[[ $RC -eq 2 ]]'; tail -5 "$SC/run1.log"
WTD="$SC/ieee39-uretim-mk1"; BRN="uretim/ieee39-mk1"
t "çalışma ağacı proje yanında kuruldu" '[[ -e "$WTD/.git" ]]'
t "sabit commit kaydı = C1" '[[ "$(pyh jget "$LOCALAPPDATA/ieee39/mk1/PINNED_COMMIT" commit)" == "$C1" ]]'
t "eski dal devralındı: makine_bilgisi/mk1.json duruyor" '[[ -f "$WTD/makine_bilgisi/mk1.json" ]]'
t "pin commit'i (yalnız C1) dala alındı" 'git -C "$ORI" merge-base --is-ancestor "$C1" "$BRN"'
t "origin/main DEĞİL: dalın birleştirme commit mesajı sabit commit'i anıyor" 'git -C "$ORI" log "$BRN" --format=%s | grep -q "sabit commit"'
t "ağaç özdeşliği: P ile fark yalnız izinli eklemeler" '[[ -z "$(git -C "$WTD" diff --no-renames --name-status "$C1" | grep -v "^A")" ]]'
t "HALT.json origin dalında (neden verify_locks)" 'git -C "$ORI" show "$BRN:HALT.json" | grep -q verify_locks'
t "HEARTBEAT origin dalında" 'git -C "$ORI" cat-file -e "$BRN:HEARTBEAT"'
t "ana çalışma ağacı değişmedi (HEAD C1, durum aynı)" '[[ "$(git -C "$MAIN" rev-parse HEAD)" == "$C1" && "$(git -C "$MAIN" status --porcelain)" == "$(cat "$SC/main_status_before.txt")" ]]'
t "main dalına push edilmedi" '[[ "$(git -C "$ORI" rev-parse main)" == "$C1" ]]'
t "çalışma ağacı dosyaları blob baytları (LF; autocrlf=false ile dolduruldu)" '! "$PY" -c "import sys; sys.exit(0 if b\"\r\" in open(sys.argv[1], \"rb\").read() else 1)" "$WTD/generator/compare39.py"'
bash "$MAIN/generator/ieee39_makine.sh" 1 > "$SC/run2.log" 2>&1; RC=$?; t "HALT sonrası --reapproved olmadan başlamaz (78)" '[[ $RC -eq 78 ]]'
# başka bir sürücü canlıyken başlamaz
( sleep 20 ) & SP=$!; if [[ -r /proc/$SP/winpid ]]; then SW="$(cat /proc/$SP/winpid)"; else SW=$SP; fi
pyh lock-acquire "$LOCALAPPDATA/ieee39/surucu.lock" surucu 1 "$SW" x >/dev/null; bash "$MAIN/generator/ieee39_makine.sh" 1 --reapproved > "$SC/run3.log" 2>&1; RC=$?; t "surucu.lock canlıyken ikinci sürücü başlamaz (78)" '[[ $RC -eq 78 ]]'; kill $SP 2>/dev/null; rm -f "$LOCALAPPDATA/ieee39/surucu.lock"
# değiştirilmiş sabit dosya → HALT
echo "kurcalandı" >> "$WTD/generator/compare39.py"; bash "$MAIN/generator/ieee39_makine.sh" 1 --reapproved > "$SC/run4.log" 2>&1; RC=$?
t "sabit dosya yerelde değişince HALT (2) tree_changed" '[[ $RC -eq 2 ]] && git -C "$ORI" show "$BRN:HALT.json" | grep -q tree_changed'
git -C "$WTD" -c core.autocrlf=false checkout -q -- generator/compare39.py
# yanlış kullanıcı → HALT identity
sed -i 's/echo "test-user-1"/echo "baska-kisi"/' "$SC/bin/gh"; bash "$MAIN/generator/ieee39_makine.sh" 1 --reapproved > "$SC/run5.log" 2>&1; RC=$?
t "gh kullanıcısı plandakiyle farklı: HALT identity" '[[ $RC -eq 2 ]] && git -C "$ORI" show "$BRN:HALT.json" | grep -q identity'
echo; [[ $FAIL -eq 0 ]] && echo "SONUÇ: HEPSİ GEÇTİ" || echo "SONUÇ: BAŞARISIZ ($FAIL)"; exit $FAIL
