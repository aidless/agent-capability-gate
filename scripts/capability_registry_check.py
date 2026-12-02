#!/usr/bin/env python3
"""Check the capability registry table for OpenXSys-style four fields.

The registry is deliberately a separate Markdown table: scripts/ledger_append.py
documents that only 29.8% of existing ledger blocks have all six schema fields,
so hard-adding fields there would break existing practice.

Usage:
  python3 scripts/capability_registry_check.py
  python3 scripts/capability_registry_check.py --selftest
"""
from pathlib import Path
from datetime import date
import os
import re
import sys

DEFAULT_REGISTRY = Path("examples/capability-registry.md")
ALLOWED_STATUS = {"设计", "候选或草稿", "已测试实现", "已验证能力", "可复用能力"}
FIELDS = (
    "能力ID",
    "状态",
    "让谁做到什么",
    "适用条件",
    "输入→输出",
    "最后验证（锚点）",
    "失败/切换信号",
)
ANCHOR = re.compile(r"(?:[A-Za-z0-9_./\\-]+:\d+(?:-\d+)?|\d{4}-\d{2}-\d{2})")
HIGH_STATUS = {"已验证能力", "可复用能力"}
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
MAX_ANCHOR_AGE_DAYS = 180


def read_rows(text):
    lines = text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == "## 能力登记表")
    except StopIteration as exc:
        raise ValueError("missing section: ## 能力登记表") from exc
    end = next(
        (i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")),
        len(lines),
    )
    rows = []
    for i in range(start + 1, end):
        line = lines[i].strip()
        if not line.startswith("| CAP-"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        rows.append((i + 1, cells))
    return lines, rows


def check(text, today=None, max_age_days=MAX_ANCHOR_AGE_DAYS, enforce_freshness=True):
    errors = []
    try:
        lines, rows = read_rows(text)
    except ValueError as exc:
        return [str(exc)]
    if not rows:
        errors.append("no CAP- rows in registry")
    seen = set()
    for lineno, cells in rows:
        if len(cells) != len(FIELDS):
            errors.append(f"L{lineno}: {len(cells)} cells != {len(FIELDS)} fields")
            continue
        cap_id, status, *values = cells
        if cap_id in seen:
            errors.append(f"L{lineno}: duplicate capability id {cap_id}")
        seen.add(cap_id)
        if status not in ALLOWED_STATUS:
            errors.append(f"L{lineno}: status {status!r} not in allowed set")
        for name, value in zip(FIELDS[2:], values):
            if not value or value in {"—", "-", "TODO"}:
                errors.append(f"L{lineno}: empty field {name}")
        anchor = values[3]
        if not ANCHOR.search(anchor):
            errors.append(f"L{lineno}: anchor missing in 最后验证（锚点）")
        elif status in HIGH_STATUS and enforce_freshness:
            dates = [date.fromisoformat(m.group()) for m in DATE.finditer(anchor)]
            if not dates:
                errors.append(f"L{lineno}: high-status row missing verification date")
            elif today is not None:
                age = (today - max(dates)).days
                if age > max_age_days:
                    errors.append(
                        f"L{lineno}: verification anchor older than {max_age_days}d (age={age})"
                    )
    return errors


def replace_cells(lines, lineno, cells):
    lines[lineno - 1] = "| " + " | ".join(cells) + " |"
    return "\n".join(lines)


def selftest(registry_path):
    base = registry_path.read_text(encoding="utf-8")
    lines, rows = read_rows(base)
    if check(base):
        print("SELFTEST FAIL: baseline registry is not green")
        return 1
    if len(rows) < 2:
        print("SELFTEST FAIL: need at least two rows for mutation tests")
        return 1

    first_line, first_cells = rows[0]
    blank_applicability = list(first_cells)
    blank_applicability[3] = ""
    blank_text = replace_cells(list(lines), first_line, blank_applicability)
    if not check(blank_text):
        print("SELFTEST FAIL: empty 适用条件 was not caught")
        return 1

    second_line, second_cells = rows[1]
    duplicate_id = list(second_cells)
    duplicate_id[0] = first_cells[0]
    duplicate_text = replace_cells(list(lines), second_line, duplicate_id)
    if not check(duplicate_text):
        print("SELFTEST FAIL: duplicate capability id was not caught")
        return 1

    fresh_date = date(2026, 11, 26)
    stale_cells = list(first_cells)
    stale_cells[5] = "2025-01-01；SYSTEM.md:1"
    stale_text = replace_cells(list(lines), first_line, stale_cells)
    if not any("older than" in e for e in check(stale_text, today=fresh_date)):
        print("SELFTEST FAIL: stale high-status anchor was not caught")
        return 1
    if any("older than" in e for e in check(stale_text, today=fresh_date, enforce_freshness=False)):
        print("SELFTEST FAIL: stale anchor caught with freshness mechanism disabled")
        return 1
    low_status_cells = list(stale_cells)
    low_status_cells[1] = "设计"
    stale_low = replace_cells(list(lines), first_line, low_status_cells)
    if any("older than" in e for e in check(stale_low, today=fresh_date)):
        print("SELFTEST FAIL: stale anchor was wrongly required on low-status row")
        return 1
    print(f"problems=0 SELFTEST PASS: baseline green; 2 mutations red + 2 freshness direction probes ({len(rows)} rows)")
    return 0


def main(argv):
    registry_path = Path(os.environ.get("CAPABILITY_REGISTRY", str(DEFAULT_REGISTRY)))
    args = [a for a in argv[1:] if a != "--selftest"]
    if args:
        registry_path = Path(args[0])
    if "--selftest" in argv[1:]:
        return selftest(registry_path)
    errors = check(registry_path.read_text(encoding="utf-8"), today=date.today())
    if errors:
        print(f"problems={len(errors)} FAIL {registry_path}")
        for error in errors:
            print(f"  {error}")
        return 1
    _, rows = read_rows(registry_path.read_text(encoding="utf-8"))
    print(f"problems=0 PASS {registry_path}: {len(rows)} capabilities, 4 fields + anchors present")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
