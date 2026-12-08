#!/usr/bin/env python3
"""把人工确认结果写入锚点真值表。

用法：
  python scripts/apply_human_confirm.py --csv reports/confirm_list.csv [--dry-run]
      # 把确认清单中的 163 条锚点状态升级为 local_verified（备注人工确认日期）
      # 仅覆盖 needs_human / book_format_only / not_found，不降级 verified_pmid/verified_doi

用户已在 2026-12-07 逐条核对确认清单无误（对话确认），此即状态机中的人工确认环节。
"""
import argparse
import csv
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verification_merge import write_outputs  # noqa: E402

CONFIRM_NOTE = "人工确认(2026-12-07对话核对无误)"
OVERWRITABLE = ("needs_human", "book_format_only", "not_found")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--csv", default="reports/confirm_list.csv")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    anchors = []
    with open(os.path.join(root, args.csv), encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            a = (row.get("锚点原文") or "").strip()
            if a:
                anchors.append(a)

    jpath = os.path.join(root, "reports", "anchor_verification.json")
    obj = json.load(open(jpath, encoding="utf-8"))
    recs = obj["records"]

    changed, skipped = 0, 0
    for a in anchors:
        if a not in recs:
            print(f"  警告：锚点不在真值表中，跳过: {a[:60]}")
            skipped += 1
            continue
        r = recs[a]
        if r.get("status") in ("verified_pmid", "verified_doi"):
            skipped += 1
            continue
        if r.get("status") not in OVERWRITABLE:
            skipped += 1
            continue
        r["status"] = "local_verified"
        r["note"] = CONFIRM_NOTE
        changed += 1

    print(f"csv锚点={len(anchors)} 升级local_verified={changed} 跳过={skipped}")
    if args.dry_run:
        print("dry-run，未写入。")
        return

    obj["generated_at"] = __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    obj["total"] = len(recs)
    write_outputs(root, recs, "knowledge-base/anchors/verification.yaml",
                  "reports/anchor_verification.json")
    c = Counter(r.get("status") for r in recs.values())
    print("status:", dict(c))
    print("wrote verification.yaml + anchor_verification.json")


if __name__ == "__main__":
    main()
