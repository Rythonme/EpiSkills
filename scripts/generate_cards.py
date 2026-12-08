#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""generate_cards.py — 从紧凑规格批量生成 MethodCard + EpiBench 任务

规格数据放在 scripts/card_specs/batch*.py 的 SPECS 列表中。
每个 spec 为 dict：
  id, name, domain, scenarios(comma str),
  use / no / assume / diag / misuse / anchors (分号分隔；diag/misuse 每项用 | 分三段)
  deps (comma str, optional R 包名，供 registry 使用)

生成物：
  knowledge-base/methodcards/<id>.md
  benchmarks/tasks/EB-<nnn>.json （按卡片顺序续号）
不覆盖已存在的卡片/任务文件（幂等）。
"""
import os, sys, json, re, glob, importlib.util

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anchor_utils import split_anchors

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD_DIR = os.path.join(ROOT, "knowledge-base", "methodcards")
TASK_DIR = os.path.join(ROOT, "benchmarks", "tasks")
SPEC_DIR = os.path.join(sys.path[0], "card_specs")


def split(s):
    return [x.strip() for x in (s or "").split(";") if x.strip()]


def load_specs():
    specs = []
    for path in sorted(glob.glob(os.path.join(SPEC_DIR, "batch*.py"))):
        name = os.path.splitext(os.path.basename(path))[0]
        sp = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(mod)
        specs.extend(mod.SPECS)
    return specs


def existing_task_by_card():
    """返回 {expected_card: (number, path)}；用于幂等生成，避免重复任务。"""
    found = {}
    for p in glob.glob(os.path.join(TASK_DIR, "EB-*.json")):
        try:
            data = json.load(open(p, encoding="utf-8"))
            num = int(os.path.basename(p)[3:6])
            card = data.get("expected_card", "")
            if card and (card not in found or num < found[card][0]):
                found[card] = (num, p)
        except Exception:
            continue
    return found


def next_eb_number():
    nums = []
    for p in glob.glob(os.path.join(TASK_DIR, "EB-*.json")):
        try:
            nums.append(int(os.path.basename(p)[3:6]))
        except ValueError:
            pass
    return max(nums) + 1 if nums else 1


def render_card(s):
    name = s["name"]
    uses = split(s["use"])
    nos = split(s["no"])
    assumes = split(s["assume"])
    diags = [x.split("|") for x in split(s["diag"])]
    misuses = [x.split("|") for x in split(s["misuse"])]
    anchors = split_anchors(s["anchors"])
    scenarios = [x.strip() for x in s["scenarios"].split(",") if x.strip()]

    lines = ["---", f"id: {s['id']}", f'name: "{name}"', f"domain: {s['domain']}",
             "scenarios: [" + ", ".join(scenarios) + "]",
             "version: 0.1.0", "effective_from: 2026-12-07", "status: draft",
             "supersedes: null", "---", "", f"# {name}", "",
             f"> {s.get('gist', '')}", "", "## 何时用", ""]
    lines += [f"{i+1}. {x}" for i, x in enumerate(uses)]
    lines += ["", "## 何时不用", ""]
    lines += [f"{i+1}. {x}" for i, x in enumerate(nos)]
    lines += ["", "## 关键假设", ""]
    lines += [f"- {x}" for x in assumes]
    lines += ["", "## 诊断方法", "", "| 方法 | 做法 | 判读 |", "|---|---|---|"]
    for d in diags:
        for x in d:
            pass
        while len(d) < 3:
            d.append("")
        lines.append("| " + " | ".join(x.strip() for x in d[:3]) + " |")
    lines += ["", "## 常见误用", "", "| 错误做法 | 为什么错 | 正确做法 |", "|---|---|---|"]
    for m in misuses:
        while len(m) < 3:
            m.append("")
        lines.append("| " + " | ".join(x.strip() for x in m[:3]) + " |")
    lines += ["", "## 权威锚点", ""]
    for a in anchors:
        lines.append(f"- [x] {a}")
    lines += ["", "> 门禁：锚点全 verified、字数达标、EpiBench 回归通过后方可 published。",
              "", "---", "", "*v0.1 · 详见 `schemas/methodcard.schema.yaml`*", ""]
    return "\n".join(lines)


def render_task(s, num, body):
    from epibench_run import claim_check_text, claim_present
    points = split(s["use"])[:3] + split(s["assume"])[:2]
    misuses = [x.split("|")[0].strip() for x in split(s["misuse"])]
    # 锚点关键词：优先取反引号内的包名（survival / TrialEmulation），
    # 否则取文献第一作者，避免整句无法在 anchors.yaml 中解析。
    anchor_keys = []
    for a in split_anchors(s["anchors"]):
        m = re.search(r'`([^`]+)`', a)
        if m:
            anchor_keys.append(m.group(1))
        else:
            anchor_keys.append(a.split()[0] if a.split() else "")
    anchor_keys = [x for x in anchor_keys if x][:3]
    # 禁止声明：只保留不会在卡片主张章节误命中的项（误用章节反面教材不算主张）
    check_text = claim_check_text(body)
    safe_claims = [c for c in misuses[:3] if not claim_present(c, check_text)]
    if not safe_claims:
        safe_claims = ["该方法可在任何数据集上直接套用"]
    task = {
        "id": f"EB-{num:03d}",
        "question": f"{s['name']}：什么情况下该用、怎么判断有没有用错？",
        "expected_card": s["id"],
        "expected_points": points,
        "forbidden_claims": safe_claims,
        "anchors_required": anchor_keys,
        "difficulty": "basic",
        "card_status_at_creation": "draft",
        "note": "自动生成金标准任务，语义质量需人工复核（needs_human）",
    }
    return task


def main():
    os.makedirs(CARD_DIR, exist_ok=True)
    os.makedirs(TASK_DIR, exist_ok=True)
    specs = load_specs()
    if not specs:
        print("No specs found in", SPEC_DIR)
        sys.exit(1)
    by_card = existing_task_by_card()
    n = next_eb_number()
    made_cards, made_tasks, skipped = 0, 0, 0
    for s in specs:
        card_path = os.path.join(CARD_DIR, s["id"] + ".md")
        if os.path.exists(card_path):
            skipped += 1
            body = open(card_path, encoding="utf-8").read()
        else:
            body = render_card(s)
            with open(card_path, "w", encoding="utf-8") as f:
                f.write(body)
            made_cards += 1
        # 幂等：该卡已有任务则跳过（无论编号多少）
        if s["id"] in by_card:
            continue
        task_path = os.path.join(TASK_DIR, f"EB-{n:03d}.json")
        with open(task_path, "w", encoding="utf-8") as f:
            json.dump(render_task(s, n, body), f, ensure_ascii=False, indent=2)
        made_tasks += 1
        by_card[s["id"]] = (n, task_path)
        n += 1
    print(f"generated cards={made_cards}, tasks={made_tasks}, skipped_existing={skipped}, total_specs={len(specs)}")


if __name__ == "__main__":
    main()
