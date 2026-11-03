#!/bin/bash
# Kod sınaması + S-a/S-b duman koşuları + bağımsız denetimler; sırayla, tek süreç. Çıkış kodu her komuttan hemen sonra alınır.
export PYTHONIOENCODING=utf-8
PY="${ANDES_PY:?ANDES ortamının python yolunu ANDES_PY ile verin (README)}"
V8=$("$PY" -c "import hashlib;h=hashlib.sha256();[h.update(open(f,'rb').read()) for f in ('gen_core.py','static_core.py','static.py')];print(h.hexdigest()[:8])")
echo "$(date +%T) sürüm $V8"
"$PY" code_test_static.py > code_test_static.log 2>&1; rc=$?; echo "$(date +%T) kod sınaması çıkış $rc"
"$PY" static.py --stage a --smoke 2 > static_a_smoke.log 2>&1; rc=$?; echo "$(date +%T) S-a duman çıkış $rc (duman: 2 beklenir)"
"$PY" audit_static.py ../runs/static_a_smoke_$V8 > audit_a_smoke.log 2>&1; rc=$?; echo "$(date +%T) S-a denetim çıkış $rc"
"$PY" static.py --stage b --smoke 2 --sa-dir ../runs/static_a_smoke_$V8 > static_b_smoke.log 2>&1; rc=$?; echo "$(date +%T) S-b duman çıkış $rc (duman: 2 beklenir)"
"$PY" audit_static.py ../runs/static_b_smoke_$V8 > audit_b_smoke.log 2>&1; rc=$?; echo "$(date +%T) S-b denetim çıkış $rc"
echo "$(date +%T) bitti"
