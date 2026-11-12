#!/usr/bin/env bash
# Z1c writer refusal paths through the REAL producer/auditor on full-scale synthetic ieee14 roots.
Z="$1"; S="$(dirname "$0")"; P=/c/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe
export OPENBLAS_NUM_THREADS=1 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8
OUT=runs/ieee14_localization_v1
mk() { $P $S/z1c_build.py "$1" ieee14 > /dev/null; }
prod() { $P "$1/generator/localization_labels.py" --system ieee14 --out $OUT --groups "$2" > /dev/null 2>&1; echo "  producer($2) exit=$?"; }
aud() { R="$1"; shift; $P "$R/generator/audit_localization.py" "$R/$OUT" --system ieee14 "$@" 2>&1 | tail -1 | cut -c1-60 | sed 's/^/  auditor: /'; }
wr() { R="$1"; C="$2"; shift 2; $P "$R/generator/write_lock_z1.py" --package Z1c --system ieee14 --dir "$R/$OUT" --card "$R/$C" --gate g --decisions d "$@" 2>&1 | tail -1 | cut -c1-200 | sed 's/^/  writer: /'; echo "  writer exit=${PIPESTATUS[0]} locks=[$(ls "$R/on_kayit" | grep _ek_Z1 | tr '\n' ' ')]"; }
ver() { $P "$1/generator/verify_lock_z1.py" --package all --require Z1c:ieee14 2>&1 | grep -E "^FAIL|kilit dogrulandi" | cut -c1-200 | sed 's/^/    verifier: /'; }
TRAIN=$($P -c "print(','.join(str(g) for g in range(120) if g % 20 < 12))")
echo "== R1 partial run (producer --groups train, auditor --groups <train>)"; R=$Z/r1; mk $R; prod $R train; aud $R --groups $TRAIN; wr $R on_kayit/Z1C_KOSU_EKI.md
echo "== R2 audit FAIL (one y_target bit flipped in a label file before audit)"; R=$Z/r2; mk $R; prod $R all
$P - "$R/$OUT/labels_loc_sb_g4.npz" <<'PY'
import sys, numpy as np
p = sys.argv[1]; z = dict(np.load(p)); y = z['y_target'].copy(); y[0, 9] = ~y[0, 9]; z['y_target'] = y; np.savez(p[:-4], **z)
PY
aud $R; wr $R on_kayit/Z1C_KOSU_EKI.md
echo "== R3 auditor run with --synthetic"; R=$Z/r3; mk $R; prod $R all; aud $R --synthetic; wr $R on_kayit/Z1C_KOSU_EKI.md
echo "== R4 auditor run on a group subset after a full producer run"; R=$Z/r4; mk $R; prod $R all; aud $R --groups $TRAIN; wr $R on_kayit/Z1C_KOSU_EKI.md
echo "== R5 clean full run: wrong-card variants (--dry), card outside on_kayit, konsol log inside, write twice"; R=$Z/r5; mk $R; prod $R all; aud $R
cp "E:/1001 projesi 2026/ieee14-39-dsa-fdia-dataset/on_kayit/Z1A_KOSU_KARTI.md" $R/on_kayit/Z1A_KOSU_KARTI.md; echo x > $R/plan_taslak/Z1C_KOSU_EKI.md
echo " -- --card = definition card on_kayit/Z1C_TANIM_KARTI.md (--dry)"; wr $R on_kayit/Z1C_TANIM_KARTI.md --dry
echo " -- --card = Z1a run card on_kayit/Z1A_KOSU_KARTI.md (--dry)"; wr $R on_kayit/Z1A_KOSU_KARTI.md --dry
echo " -- --card under plan_taslak"; wr $R plan_taslak/Z1C_KOSU_EKI.md
cp -r $R $Z/r5def; cp -r $R $Z/r5z1a; cp -r $R $Z/r5log
echo " -- write twice"; wr $R on_kayit/Z1C_KOSU_EKI.md; wr $R on_kayit/Z1C_KOSU_EKI.md; ver $R
echo " -- REAL write with --card = definition card, then verify"; wr $Z/r5def on_kayit/Z1C_TANIM_KARTI.md; ver $Z/r5def
echo " -- REAL write with --card = Z1a run card, then verify"; wr $Z/r5z1a on_kayit/Z1A_KOSU_KARTI.md; ver $Z/r5z1a
echo " -- konsol log inside folder"; echo x > $Z/r5log/$OUT/ieee14_localization_v1_konsol.log; wr $Z/r5log on_kayit/Z1C_KOSU_EKI.md
echo " -- Z1a package pointed at the Z1c folder"; $P "$Z/r5log/generator/write_lock_z1.py" --package Z1a --system ieee14 --dir "$Z/r5/$OUT" --card "$Z/r5/on_kayit/Z1C_KOSU_EKI.md" --gate g --decisions d 2>&1 | tail -1 | cut -c1-160 | sed 's/^/  writer: /'
