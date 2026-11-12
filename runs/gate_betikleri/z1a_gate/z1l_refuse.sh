#!/usr/bin/env bash
# Writer refusal paths through the REAL exporter/auditor on synthetic real-layout roots (ieee14).
Z="$1"; S="$(dirname "$0")"; P=/c/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe
export OPENBLAS_NUM_THREADS=1 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8
SA=runs/static_a_0411896d; SB=runs/static_b_0411896d
exp_() { $P "$1/generator/leakage_audit.py" --system ieee14 --out runs/ieee14_leakage_v1 --groups "$2" > /dev/null 2>&1; echo "  exporter($2) exit=$?"; }
aud_() { R="$1"; shift; $P "$R/generator/audit_leakage.py" "$R/runs/ieee14_leakage_v1" --system ieee14 --sa-dir "$R/$SA" --sb-dir "$R/$SB" "$@" 2>&1 | head -1 | sed 's/^/  auditor: /'; }
wr_() { R="$1"; shift; $P "$R/generator/write_lock_z1.py" --package Z1a --system ieee14 --dir "$R/runs/ieee14_leakage_v1" --gate g --decisions d "$@" 2>&1 | tail -1 | sed 's/^/  writer: /'; echo "  writer exit=${PIPESTATUS[0]} locks=[$(ls "$R/on_kayit" | grep _ek_Z1a | tr '\n' ' ')]"; }
CARD() { echo "--card $1/on_kayit/Z1A_KOSU_KARTI.md"; }
echo "== R1 train-only run (PASS_PARTIAL)"; R=$Z/r1; $P $S/z1l_build.py $R > /dev/null; exp_ $R train; aud_ $R --near-dup-rule binom --groups train; wr_ $R $(CARD $R)
echo "== R2 full run, auditor WITHOUT --near-dup-rule"; R=$Z/r2; $P $S/z1l_build.py $R > /dev/null; exp_ $R all; aud_ $R; wr_ $R $(CARD $R)
echo "== R3 data finding: ieee14 val group duplicates a train group"; R=$Z/r3; $P $S/z1l_build.py $R ieee14 > /dev/null; exp_ $R all; aud_ $R --near-dup-rule binom --near-dup-alpha 0.01 --ddof 0; wr_ $R $(CARD $R)
echo "   verifier --require ieee14,ieee39 (no locks):"; $P $R/generator/verify_lock_z1.py --require ieee14,ieee39 2>&1 | tail -2 | sed 's/^/    /'
echo "== R4 clean run: write once, then again; then --dry; card in plan_taslak; konsol log inside folder; report edited after audit"; R=$Z/r4; $P $S/z1l_build.py $R > /dev/null; exp_ $R all; aud_ $R --near-dup-rule binom
cp -r $R $Z/r4dry; cp -r $R $Z/r4card; cp -r $R $Z/r4log; cp -r $R $Z/r4rep
wr_ $R $(CARD $R); wr_ $R $(CARD $R) 
R=$Z/r4dry; $P "$R/generator/write_lock_z1.py" --package Z1a --system ieee14 --dir "$R/runs/ieee14_leakage_v1" --gate g --decisions d $(CARD $R) --dry > /dev/null 2>&1; echo "  dry exit=$? locks=[$(ls $R/on_kayit | grep _ek_Z1a | tr '\n' ' ')]"
R=$Z/r4card; cp $R/on_kayit/Z1A_KOSU_KARTI.md $R/plan_taslak/Z1A_KOSU_KARTI.md; wr_ $R --card $R/plan_taslak/Z1A_KOSU_KARTI.md
R=$Z/r4log; echo x > $R/runs/ieee14_leakage_v1/ieee14_leakage_v1_konsol.log; wr_ $R $(CARD $R)
R=$Z/r4rep; echo " " >> $R/runs/ieee14_leakage_v1/report.json; wr_ $R $(CARD $R)
echo "== R5 exporter code edited between audit and lock"; R=$Z/r5; $P $S/z1l_build.py $R > /dev/null; exp_ $R all; aud_ $R --near-dup-rule binom; echo "# x" >> $R/generator/leakage_audit.py; wr_ $R $(CARD $R)
echo "== R6 source file edited between audit and lock"; R=$Z/r6; $P $S/z1l_build.py $R > /dev/null; exp_ $R all; aud_ $R --near-dup-rule binom; echo " " >> $R/on_kayit/split_assignment_ext.json; wr_ $R $(CARD $R)
echo "== R7 audit run with --near-dup-alpha 0.05"; R=$Z/r7; $P $S/z1l_build.py $R > /dev/null; exp_ $R all; aud_ $R --near-dup-rule binom --near-dup-alpha 0.05; wr_ $R $(CARD $R)
echo "== R8 v2 folder (failure-policy path): exporter --out runs/ieee14_leakage_v2"; R=$Z/r8; $P $S/z1l_build.py $R > /dev/null
$P "$R/generator/leakage_audit.py" --system ieee14 --out runs/ieee14_leakage_v2 --groups all > /dev/null 2>&1; $P "$R/generator/audit_leakage.py" "$R/runs/ieee14_leakage_v2" --system ieee14 --sa-dir "$R/$SA" --sb-dir "$R/$SB" --near-dup-rule binom 2>&1 | head -1 | sed 's/^/  auditor: /'
$P "$R/generator/write_lock_z1.py" --package Z1a --system ieee14 --dir "$R/runs/ieee14_leakage_v2" --gate g --decisions d $(CARD $R) 2>&1 | tail -1 | sed 's/^/  writer: /'; $P $R/generator/verify_lock_z1.py --require ieee14 2>&1 | grep -E "FAIL|PASS|kilit" | head -3 | sed 's/^/    verifier: /'
