#!/bin/sh
# 89-capability-registry.sh — wrapper for scripts/capability_registry_check.py
#
# 把「四字段 + 锚点 + 新鲜度」检查接入既有 pre-commit 聚合器。
# EXIT1 = 登记表判红；EXIT3 = 仪器或底物缺失/selftest 未过（闸没执行 ≠ 通过）。
set -u
SELF_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$SELF_DIR/../../.." && pwd)
TOOL="$ROOT/scripts/capability_registry_check.py"
REGISTRY="$ROOT/examples/capability-registry.md"

if [ ! -f "$TOOL" ] || [ ! -f "$REGISTRY" ]; then
  echo "[capability-registry] EXIT3 仪器或底物缺失: $TOOL / $REGISTRY（闸没执行 ≠ 通过）" >&2
  exit 3
fi

LOG=/tmp/capability-registry-selftest.log
if ! python3 "$TOOL" --selftest >"$LOG" 2>&1; then
  echo "[capability-registry] EXIT3 selftest 未过（闸本身坏了 ≠ 通过）: $LOG" >&2
  exit 3
fi

python3 "$TOOL"
rc=$?
case "$rc" in
  0) exit 0 ;;
  1) echo "[capability-registry] 阻断：能力登记表判红（四字段/锚点/新鲜度）。" >&2
     exit 1 ;;
  *) echo "[capability-registry] EXIT3 无法判定（exit=$rc，闸没执行 ≠ 通过）" >&2
     exit 3 ;;
esac
