#!/usr/bin/env bash
# usage: z1l_pipeline.sh ROOT [dupval_systems] ; runs real exporter -> real auditor (binom) -> real writer -> real verifier, all from ROOT/generator copies
ROOT="$1"; DUP="$2"; P=/c/ieee39/ieee14-39-dsa-fdia-dataset/.venv-andes/Scripts/python.exe
export OPENBLAS_NUM_THREADS=1 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8
$P "$(dirname "$0")/z1l_build.py" "$ROOT" "$DUP" || exit 9
for SYS in ieee14 ieee39; do
  if [ $SYS = ieee14 ]; then SA=runs/static_a_0411896d; SB=runs/static_b_0411896d; else SA=runs/ieee39_static_a_88d748d4; SB=runs/ieee39_static_b_88d748d4; fi
  OUT=runs/${SYS}_leakage_v1
  echo "== $SYS exporter"; $P "$ROOT/generator/leakage_audit.py" --system $SYS --out $OUT --groups all > "$ROOT/runs/${SYS}_leakage_v1_konsol.log" 2>&1; echo "exit=$?"; tail -6 "$ROOT/runs/${SYS}_leakage_v1_konsol.log"
  echo "== $SYS auditor"; $P "$ROOT/generator/audit_leakage.py" "$ROOT/$OUT" --system $SYS --sa-dir "$ROOT/$SA" --sb-dir "$ROOT/$SB" --near-dup-rule binom --near-dup-alpha 0.01 --ddof 0 > "$ROOT/runs/${SYS}_leakage_v1_audit.log" 2>&1; echo "exit=$?"; head -1 "$ROOT/runs/${SYS}_leakage_v1_audit.log"
  echo "== $SYS writer"; $P "$ROOT/generator/write_lock_z1.py" --package Z1a --system $SYS --dir "$ROOT/$OUT" --card "$ROOT/on_kayit/Z1A_KOSU_KARTI.md" --gate "scratch result gate PASS" --decisions "scratch decisions" --open-item "scratch open item"; echo "exit=$?"
done
echo "== verifier"; $P "$ROOT/generator/verify_lock_z1.py" --require ieee14,ieee39; echo "exit=$?"
