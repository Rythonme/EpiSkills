#!/usr/bin/env python3
"""锚点核验结果合并器（基线保护）。

背景：
  - anchor_batch_verify.py 批量核验 320 条锚点（快，含 page_mismatch 标记），是当前权威基线；
  - anchor_verify.py 逐条续跑可补充 PMID，但写出时会覆盖批量结果且丢失 page_mismatch。

用法：
  python scripts/verification_merge.py --root . --seed
      # 把基线记录灌入逐条脚本的缓存，使其只重查真正的网络失败项（通常 6 条）

  python scripts/verification_merge.py --root . --merge --current reports/anchor_verification_peranchor.json
      # 把逐条增量中「真值命中」的记录升级进基线，保留 page_mismatch，
      # 再写回权威 verification.yaml / anchor_verification.json

  python scripts/verification_merge.py --root . --merge --current reports/anchor_verification_batch_backup_20261207.json
      # 用基线恢复权威文件（逐条脚本误覆盖后的回滚）
"""
import argparse
import json
import os
from collections import Counter
from datetime import datetime

BASELINE = "reports/anchor_verification_baseline.json"
CACHE = "reports/anchor_verify_cache.json"
OUT_YAML = "knowledge-base/anchors/verification.yaml"
OUT_JSON = "reports/anchor_verification.json"

TRUE_STATUS = ("verified_pmid", "verified_doi")
YAML_FIELDS = ("pmid", "doi", "title", "journal", "year", "volume", "pages", "note")


def load_json(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dump_json(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def as_records(obj):
    """anchor_verify.py 写 list，anchor_batch_verify.py 写 dict，统一成 dict。"""
    recs = obj.get("records", {})
    if isinstance(recs, list):
        return {r["anchor"]: r for r in recs
                if isinstance(r, dict) and r.get("anchor")}
    return recs


def seed(root, baseline_path, cache_path):
    base = as_records(load_json(os.path.join(root, baseline_path)))
    cache = load_json(os.path.join(root, cache_path))
    added = 0
    for anchor, rec in base.items():
        if anchor not in cache:
            cache[anchor] = rec
            added += 1
    dump_json(os.path.join(root, cache_path), cache)
    print(f"seeded={added} cache_total={len(cache)} baseline_total={len(base)}")
    print("逐条续跑现在只会重查缓存里被 --retry-failed 剔除的失败项。")


def write_outputs(root, records, out_yaml, out_json):
    def ys(s):
        return json.dumps(str(s or ""), ensure_ascii=False)

    lines = [
        "# 锚点真值核验表（批量基线 + 逐条增量合并，由 verification_merge.py 生成，勿手改）",
        f'# 核验时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
        "# status: verified_pmid = PubMed 真值命中；local_verified = 本机确认；"
        "book_format_only / needs_human / not_found = 未真值核实",
        "# page_mismatch: true 表示卷页与 PubMed 记录不符，引用须人工纠正",
        "",
        'schema_version: "0.2"',
        f'checked_at: "{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}"',
        f"total: {len(records)}",
        "records:",
    ]
    for anchor in sorted(records):
        r = records[anchor]
        lines.append(f"  - anchor: {ys(anchor)}")
        lines.append(f'    kind: {r.get("kind", "other")}')
        lines.append(f'    status: {r.get("status", "needs_human")}')
        if r.get("page_mismatch"):
            lines.append("    page_mismatch: true")
        for k in YAML_FIELDS:
            if r.get(k):
                lines.append(f"    {k}: {ys(r[k])}")
        lines.append("    cards: [" + ", ".join(r.get("cards", [])) + "]")
    ypath = os.path.join(root, out_yaml)
    os.makedirs(os.path.dirname(ypath), exist_ok=True)
    open(ypath, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    dump_json(os.path.join(root, out_json),
              {"generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
               "total": len(records), "records": records})


def merge(root, baseline_path, current_path, out_yaml, out_json):
    base = as_records(load_json(os.path.join(root, baseline_path)))
    cur = as_records(load_json(os.path.join(root, current_path)))
    merged = dict(base)
    upgraded, added, kept = 0, 0, 0

    for anchor, rec in cur.items():
        if anchor not in merged:
            merged[anchor] = rec
            added += 1
            continue
        old = merged[anchor]
        if (rec.get("status") in TRUE_STATUS
                and old.get("status") not in TRUE_STATUS):
            new = dict(rec)
            # 页码不符标记来自批量基线，保守保留，防止带病发布
            if old.get("page_mismatch"):
                new["page_mismatch"] = True
            merged[anchor] = new
            upgraded += 1
        else:
            kept += 1

    write_outputs(root, merged, out_yaml, out_json)
    c = Counter(r.get("status") for r in merged.values())
    pm = sum(1 for r in merged.values() if r.get("page_mismatch"))
    print(f"baseline={len(base)} current={len(cur)} merged={len(merged)}")
    print(f"upgraded={upgraded} added={added} kept={kept} page_mismatch={pm}")
    print("status:", dict(c))
    print(f"wrote {out_yaml} and {out_json}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--baseline", default=BASELINE)
    ap.add_argument("--cache", default=CACHE)
    ap.add_argument("--current", default="reports/anchor_verification.json")
    ap.add_argument("--out", default=OUT_YAML)
    ap.add_argument("--json", default=OUT_JSON)
    ap.add_argument("--seed", action="store_true", help="用基线填充逐条缓存")
    ap.add_argument("--merge", action="store_true", help="合并增量并写回权威文件")
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    if args.seed:
        seed(root, args.baseline, args.cache)
    if args.merge:
        merge(root, args.baseline, args.current, args.out, args.json)
    if not args.seed and not args.merge:
        ap.error("specify --seed or --merge")


if __name__ == "__main__":
    main()
