#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""update_registry.py — 从 methodcards/ 事实源重建 registry.yaml 版本矩阵

原则：Markdown 卡片是事实源，registry 是派生物。
保留旧 registry 中已有卡片的 dependencies（人工维护的依赖矩阵），
新卡默认 dependencies: []，后续由人工补依赖声明。
"""
import os, re, glob, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARD_DIR = os.path.join(ROOT, "knowledge-base", "methodcards")
REG_PATH = os.path.join(ROOT, "knowledge-base", "registry.yaml")


def parse_old_deps(text):
    """从旧 registry 提取 {card_id: dependency_lines}。"""
    blocks = re.split(r'^  - id:\s*', text, flags=re.M)[1:]
    out = {}
    for b in blocks:
        cid = b.splitlines()[0].strip().split()[0]
        lines = b.splitlines()
        dep_lines = []
        in_deps = False
        for ln in lines:
            if re.match(r'^\s+dependencies:', ln):
                in_deps = True
                dep_lines.append(ln.rstrip())
                continue
            if in_deps:
                if re.match(r'^\s+- package:', ln) or re.match(r'^\s+min_version:', ln) or re.match(r'^\s+functions:', ln):
                    dep_lines.append(ln.rstrip())
                elif ln.strip() and not ln.startswith('      ') and re.match(r'^\s+\w', ln):
                    in_deps = False
        out[cid] = dep_lines or ["    dependencies: []"]
    return out


def read_card_meta(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    def field(name):
        m = re.search(r'^' + name + r':\s*"?([^"\n]+)"?\s*$', text, re.M)
        return m.group(1).strip() if m else ""
    return {
        "id": field("id"),
        "version": field("version"),
        "status": field("status"),
        "effective_from": field("effective_from"),
        "domain": field("domain"),
        "name": field("name"),
    }


DOMAIN_CN = {
    "design_causal": "研究设计与因果推断",
    "data_measurement": "数据与测量",
    "statistics_modeling": "统计与建模",
    "evidence_synthesis": "证据综合",
    "reporting_repro": "报告与复现",
}


def main():
    old_text = open(REG_PATH, encoding="utf-8").read()
    old_deps = parse_old_deps(old_text)
    cards = []
    for p in sorted(glob.glob(os.path.join(CARD_DIR, "MC-*.md"))):
        cards.append(read_card_meta(p))
    cards.sort(key=lambda x: x["id"])
    published = sum(1 for c in cards if c["status"] == "published")
    draft = sum(1 for c in cards if c["status"] == "draft")

    lines = [
        "# 知识库版本矩阵 v0.4（200 卡全量）",
        "# 由 scripts/update_registry.py 从 methodcards/ 事实源生成",
        "# 依赖矩阵为人工维护，新卡默认 []，需方法学审核后补声明",
        "",
        'schema_version: "0.4"',
        'generated: "2026-12-07"',
        'source_of_truth: "Git 中的 Markdown 文件"',
        "",
        "kb:",
        '  version: "0.7.0"',
        "  status: cards-expanded-200",
        f"  card_count: {len(cards)}",
        f"  published_count: {published}",
        f"  draft_count: {draft}",
        "",
        "cards:",
    ]
    last_domain = None
    for c in cards:
        dom = c["domain"]
        if dom != last_domain:
            lines.append(f"  # {DOMAIN_CN.get(dom, dom)}")
            last_domain = dom
        lines += [
            f"  - id: {c['id']}",
            f"    version: {c['version']}",
            f"    status: {c['status']}",
            f'    effective_from: "{c["effective_from"]}"',
            f"    domain: {dom}",
        ]
        lines += old_deps.get(c["id"], ["    dependencies: []"])
    # 保留治理段（从 compat_matrix 开始）
    m = re.search(r'^compat_matrix:', old_text, re.M)
    if m:
        lines += ["", old_text[m.start():].rstrip()]
    with open(REG_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"registry rebuilt: {len(cards)} cards ({draft} draft, {published} published)")


if __name__ == "__main__":
    main()
