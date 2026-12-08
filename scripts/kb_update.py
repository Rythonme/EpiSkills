#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kb_update.py — 知识库增量更新流水线（动静结合的「静层更新」入口）

设计立场（重要）：
  "实时更新" ≠ 模型在对话中自由改知识库。
  这里是 **事件驱动的增量流水线**：发现变更 → 生成候选 → 人工审核 → 版本 bump → 门禁回归 → 发布。
  Skill 侧不缓存卡片，每次现读事实源，所以知识库一旦发布即"实时"对 Skill 生效。

五步命令：
  scan      扫描事实源与上游变更，列出待更新项（只读）
  propose   从 card_specs/ 生成新候选卡（draft），不覆盖已有卡
  review    列出待审核卡（draft 且 checksum 变化），输出审核清单
  bump      对指定卡做版本升级并置为 review（需 --card 与 --reason）
  regress   调用 kb_sync / epibench / skillguard 做全量回归
  publish   仅对 status=review 且通过回归的卡执行发布（受 200 张门槛约束）

零依赖：仅 Python 标准库。所有写操作留痕到 reports/kb_update_log.jsonl。
"""
import os, re, json, sys, glob, hashlib, argparse, subprocess, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD_DIR = os.path.join(ROOT, "knowledge-base", "methodcards")
SPEC_DIR = os.path.join(ROOT, "scripts", "card_specs")
REG_PATH = os.path.join(ROOT, "knowledge-base", "registry.yaml")
LOG_PATH = os.path.join(ROOT, "reports", "kb_update_log.jsonl")
PUBLISH_MIN_CARDS = 200


def log(action, detail):
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    rec = {"time": datetime.datetime.now().isoformat(timespec="seconds"),
           "action": action, "detail": detail}
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def card_paths():
    return sorted(glob.glob(os.path.join(CARD_DIR, "MC-*.md")))


def read_meta(path):
    text = open(path, encoding="utf-8").read()
    def f(name):
        m = re.search(r'^' + name + r':\s*"?([^"\n]+)"?\s*$', text, re.M)
        return m.group(1).strip() if m else ""
    return {"id": f("id"), "version": f("version"), "status": f("status"),
            "name": f("name"), "domain": f("domain")}


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]


def cmd_scan(args):
    cards = [read_meta(p) for p in card_paths()]
    by_status = {}
    for c in cards:
        by_status[c["status"]] = by_status.get(c["status"], 0) + 1
    # 上游变更：调用 researchradar 的报告（若存在）提取 HIGH/MEDIUM
    radar = os.path.join(ROOT, "reports", "radar_after_tier1.json")
    upstream = []
    if os.path.exists(radar):
        d = json.load(open(radar, encoding="utf-8"))
        upstream = [x for x in d.get("findings", []) if x["level"] in ("HIGH", "MEDIUM")]
    print("== 知识库状态扫描 ==")
    print(f"事实源卡片: {len(cards)} 张 | 状态分布: {by_status}")
    print(f"规格文件: {len(glob.glob(os.path.join(SPEC_DIR, 'batch*.py')))} 个")
    print(f"上游预警: {len(upstream)} 条（ResearchRadar）")
    for x in upstream[:5]:
        print(f"  [{x['level']}] {x['category']} {x['target']}: {x['message'][:60]}")
    print("结论: " + ("可进入审核/发布流程" if len(cards) >= PUBLISH_MIN_CARDS
                     else f"未达 {PUBLISH_MIN_CARDS} 张发布门槛，仅可 draft"))
    log("scan", {"cards": len(cards), "by_status": by_status})


def cmd_propose(args):
    script = os.path.join(ROOT, "scripts", "generate_cards.py")
    r = subprocess.run([sys.executable, script, "--root", ROOT],
                       capture_output=True, text=True, encoding="utf-8")
    print(r.stdout.strip())
    if r.returncode != 0:
        print(r.stderr[-500:])
    log("propose", {"stdout": r.stdout.strip()[-300:]})


def cmd_review(args):
    cards = [(p, read_meta(p)) for p in card_paths()]
    pending = [(p, c) for p, c in cards if c["status"] == "draft"]
    print(f"== 待方法学审核（draft）: {len(pending)} 张 ==")
    for p, c in pending[:args.limit]:
        print(f"  {c['id']:32} v{c['version']:8} {c['domain']:22} {c['name'][:24]}")
    if len(pending) > args.limit:
        print(f"  ... 另有 {len(pending)-args.limit} 张")
    print("\n审核要点：假设是否成立 / 诊断是否可判读 / 误用是否真实 / 锚点是否实检")
    print("审核通过后：python scripts/kb_update.py bump --card <ID> --reason <原因>")
    log("review", {"pending": len(pending)})


def cmd_bump(args):
    if not args.card or not args.reason:
        print("需要 --card <ID> 与 --reason <原因>")
        sys.exit(2)
    target = None
    for p in card_paths():
        if read_meta(p)["id"] == args.card:
            target = p
            break
    if not target:
        print(f"未找到卡片 {args.card}")
        sys.exit(2)
    text = open(target, encoding="utf-8").read()
    m = re.search(r'^version:\s*([0-9]+\.[0-9]+\.[0-9]+)', text, re.M)
    if not m:
        print("卡片缺少 version 字段")
        sys.exit(2)
    major, minor, patch = map(int, m.group(1).split("."))
    new_v = f"{major}.{minor}.{patch+1}"
    text = re.sub(r'^version:\s*[0-9]+\.[0-9]+\.[0-9]+', f'version: {new_v}', text, count=1, flags=re.M)
    text = re.sub(r'^status:\s*\w+', 'status: review', text, count=1, flags=re.M)
    text = re.sub(r'^\*v[0-9.]+', f'*v{new_v}', text, count=1, flags=re.M)
    open(target, "w", encoding="utf-8").write(text)
    print(f"{args.card}: {m.group(1)} -> {new_v}, status=draft -> review")
    print(f"原因: {args.reason}")
    print("下一步: python scripts/kb_update.py regress")
    log("bump", {"card": args.card, "from": m.group(1), "to": new_v, "reason": args.reason})


def cmd_regress(args):
    scripts = ["kb_sync.py", "epibench_run.py", "skillguard.py"]
    ok = True
    for s in scripts:
        p = os.path.join(ROOT, "scripts", s)
        r = subprocess.run([sys.executable, p, "--root", ROOT],
                           capture_output=True, text=True, encoding="utf-8")
        tail = "\n".join(r.stdout.strip().splitlines()[-3:])
        print(f"[{s}] exit={r.returncode}")
        print("  " + tail.replace("\n", "\n  "))
        if r.returncode != 0:
            ok = False
    print("回归结论: " + ("PASS" if ok else "FAIL — 禁止发布"))
    log("regress", {"pass": ok})
    if not ok:
        sys.exit(1)


def cmd_publish(args):
    cards = [read_meta(p) for p in card_paths()]
    review = [c for c in cards if c["status"] == "review"]
    if not review:
        print("无 status=review 的卡片；先执行 bump")
        return
    if len(cards) < PUBLISH_MIN_CARDS:
        print(f"卡片总数 {len(cards)} < {PUBLISH_MIN_CARDS}，禁止发布")
        sys.exit(1)
    # 检查是否有未通过的回归报告
    for report in ["epibench_200cards.json", "skillguard_200cards.json"]:
        p = os.path.join(ROOT, "reports", report)
        if not os.path.exists(p):
            print(f"缺少回归报告 {report}，先执行 regress")
            sys.exit(1)
        d = json.load(open(p, encoding="utf-8"))
        if d.get("gates") and isinstance(d["gates"], dict):
            failed = [k for k, v in d["gates"].items() if v is False]
            if failed:
                print(f"回归未通过: {failed}，禁止发布")
                sys.exit(1)
    print(f"待发布 {len(review)} 张（审核+回归已通过）:")
    for c in review:
        print(f"  {c['id']} v{c['version']} {c['name']}")
    print("\n注意：本命令只做门槛检查与清单输出；实际改 status=published 需人工确认后执行。")
    log("publish-check", {"review_cards": [c["id"] for c in review]})


def main():
    ap = argparse.ArgumentParser(description="EpiSkills 知识库增量更新流水线")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scan", help="扫描状态与上游变更（只读）")
    sub.add_parser("propose", help="生成新候选卡（draft）")
    pr = sub.add_parser("review", help="列出待审核卡")
    pr.add_argument("--limit", type=int, default=20)
    pb = sub.add_parser("bump", help="版本升级 draft->review")
    pb.add_argument("--card", required=True)
    pb.add_argument("--reason", required=True)
    sub.add_parser("regress", help="全量门禁回归")
    sub.add_parser("publish", help="发布门槛检查（不自动改状态）")
    args = ap.parse_args()
    {"scan": cmd_scan, "propose": cmd_propose, "review": cmd_review,
     "bump": cmd_bump, "regress": cmd_regress, "publish": cmd_publish}[args.cmd](args)


if __name__ == "__main__":
    main()
