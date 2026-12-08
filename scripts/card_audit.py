#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""card_audit.py — 决策卡逻辑与结构一致性审核（离线）

与 kb_sync（Schema 合规）互补：kb_sync 查"格式对不对"，
card_audit 查"内容自洽不自洽"。重点捕获批量生成引入的系统性缺陷：
  1. 锚点被分号切断产生的孤立卷页码
  2. 表格列数/空单元格
  3. 何时用 / 何时不用语义重叠
  4. 正文声称数字但无计算脚本锚点（违反计算铁律）
  5. EpiBench 任务与卡片失去对应
  6. registry 依赖声明缺口

零依赖。用法：
  python scripts/card_audit.py --root . --json reports/card_audit.json
"""
import os
import re
import sys
import json
import glob
import argparse
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anchor_utils import PAGE_ONLY, split_anchors, anchor_kind

LEVEL_ORDER = {'ERROR': 0, 'WARNING': 1, 'INFO': 2}


class Findings:
    def __init__(self):
        self.items = []

    def add(self, level, category, card, message):
        self.items.append({
            'level': level, 'category': category,
            'card': card, 'message': message,
        })

    def count(self, level):
        return sum(1 for x in self.items if x['level'] == level)


def section(body, title):
    m = re.search(r'^## ' + re.escape(title) + r'\s*$(.*?)(?=^## |\Z)',
                  body, re.M | re.S)
    return m.group(1).strip() if m else ''


def numbered(text):
    return [re.sub(r'^\s*\d+\.\s*', '', x).strip()
            for x in text.splitlines() if x.strip()]


def bullets(text):
    return [re.sub(r'^\s*-\s*', '', x).strip()
            for x in text.splitlines() if x.strip()]


def bigrams(s):
    s = re.sub(r'[\s，。、；：（）()\[\]]+', '', s)
    return {s[i:i + 2] for i in range(max(0, len(s) - 1))}


def similarity(a, b):
    x, y = bigrams(a), bigrams(b)
    if not x or not y:
        return 0.0
    return len(x & y) / len(x | y)


def check_card(path, f, tasks_by_card, deps):
    card = os.path.basename(path)
    body = open(path, encoding='utf-8').read()

    # 1. 锚点结构
    anchor_sec = section(body, '权威锚点')
    lines = [x.strip() for x in anchor_sec.splitlines()
             if x.strip().startswith('- [')]
    anchors = [re.sub(r'^- \[[ x]\]\s*', '', x) for x in lines]
    for a in anchors:
        if PAGE_ONLY.match(a):
            f.add('ERROR', '锚点结构', card, f'孤立卷页锚点（分号切断）: {a}')
    if len(anchors) < 2:
        f.add('WARNING', '锚点结构', card, f'锚点数仅 {len(anchors)}')
    dup = {a for a in anchors if anchors.count(a) > 1}
    for a in dup:
        f.add('WARNING', '锚点结构', card, f'重复锚点: {a}')

    # 2. 表格结构
    for title in ('诊断方法', '常见误用'):
        sec = section(body, title)
        for i, line in enumerate(sec.splitlines(), 1):
            if not line.strip().startswith('|'):
                continue
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
            if set(''.join(cells)) <= set('-: '):
                continue
            if len(cells) != 3:
                f.add('ERROR', '表格结构', card,
                      f'{title} 第{i}行列数={len(cells)}，应为3')
            for j, c in enumerate(cells):
                if not c:
                    f.add('WARNING', '表格结构', card,
                          f'{title} 第{i}行第{j+1}列为空')

    # 3. 字段完整性
    uses = numbered(section(body, '何时用'))
    nos = numbered(section(body, '何时不用'))
    assumes = bullets(section(body, '关键假设'))
    if not uses:
        f.add('ERROR', '字段完整性', card, '何时用为空')
    if not nos:
        f.add('ERROR', '字段完整性', card, '何时不用为空')
    if not assumes:
        f.add('WARNING', '字段完整性', card, '关键假设为空')

    # 4. 何时用 / 何时不用 语义重叠（高阈值，只报近乎重复）
    for u in uses:
        for n in nos:
            if similarity(u, n) >= 0.80:
                f.add('WARNING', '逻辑自洽', card,
                      f'何时用与何时不用高度相似: "{u}" vs "{n}"')

    # 5. 计算铁律：只检查"声称结果"的具体效应值。
    #    误用章节的 p<0.05 是反面教材、诊断阈值是判读规则，均不算编造结果。
    stat_pat = re.compile(
        r'(?:\b(?:HR|OR|RR)\s*=\s*\d|\bβ\s*=\s*-?\d|\bCI\s*[:：]\s*\(?\d)')
    claim_sections = ('何时用', '何时不用', '关键假设', '诊断方法')
    claims = []
    for title in claim_sections:
        for line in section(body, title).splitlines():
            if stat_pat.search(line):
                claims.append(line.strip())
    tool_anchors = [a for a in anchors if anchor_kind(a) == 'tool']
    if claims and not tool_anchors:
        f.add('WARNING', '计算铁律', card,
              f'主张章节含 {len(claims)} 处具体效应值但无计算脚本锚点: '
              + claims[0][:60])

    # 6. 任务对应
    t = tasks_by_card.get(card.replace('.md', ''))
    if not t:
        f.add('ERROR', '任务对应', card, '缺少 EpiBench 金标准任务')
    else:
        # 与 EpiBench 一致的 2-gram 近似判定（卡片短句 vs 任务解释长句）
        card_grams = bigrams(body)
        for pt in t.get('expected_points', []):
            if not pt:
                continue
            grams = bigrams(pt)
            cover = (len(grams & card_grams) / len(grams)) if grams else 0
            if cover < 0.20:
                f.add('WARNING', '任务对应', card,
                      f'任务要点与卡片重合度仅 {cover:.0%}: {pt[:50]}')

    # 7. 依赖缺口（仅对涉及 R 包的卡）
    r_anchors = [a for a in anchors if anchor_kind(a) == 'r_package']
    m = re.match(r'(MC-\d+)', card)
    short = m.group(1) if m else card.replace('.md', '')
    if r_anchors and not deps.get(short):
        f.add('WARNING', '依赖声明', card,
              f'含 {len(r_anchors)} 个 R 包锚点但 registry 依赖为空')
    return len(anchors)


def load_deps(root):
    """从 registry.yaml 提取 {card_id: [packages]}。"""
    p = os.path.join(root, 'knowledge-base', 'registry.yaml')
    text = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
    result, current = {}, None
    for line in text.splitlines():
        m = re.match(r'^\s*- id:\s*(MC-\d+)', line)
        if m:
            current = m.group(1)  # 统一用短 ID，兼容长 ID `MC-001-name`
            result[current] = []
            continue
        m = re.match(r'^\s+-\s+package:\s*(\S+)', line)
        if m and current:
            result[current].append(m.group(1))
    return result


def load_tasks(root):
    by_card = {}
    for p in glob.glob(os.path.join(root, 'benchmarks', 'tasks', 'EB-*.json')):
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception as e:
            by_card['__BROKEN__'] = p
            continue
        c = d.get('expected_card', '')
        if c and c not in by_card:
            by_card[c] = d
    return by_card


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--json', default='')
    ap.add_argument('--max-show', type=int, default=15)
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    f = Findings()
    deps = load_deps(root)
    tasks = load_tasks(root)
    cards = sorted(glob.glob(os.path.join(root, 'knowledge-base',
                                          'methodcards', 'MC-*.md')))
    total_anchors = 0
    for p in cards:
        total_anchors += check_card(p, f, tasks, deps)

    if '__BROKEN__' in tasks:
        f.add('ERROR', '任务对应', '-', f'损坏的任务文件: {tasks["__BROKEN__"]}')

    summary = {
        'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'cards': len(cards),
        'tasks': len([k for k in tasks if k != '__BROKEN__']),
        'anchors_total': total_anchors,
        'cards_with_deps': sum(1 for v in deps.values() if v),
        'ERROR': f.count('ERROR'),
        'WARNING': f.count('WARNING'),
        'INFO': f.count('INFO'),
    }
    findings = sorted(f.items,
                      key=lambda x: (LEVEL_ORDER[x['level']], x['category'], x['card']))
    report = {'summary': summary, 'findings': findings}

    if args.json:
        out = os.path.join(root, args.json)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        json.dump(report, open(out, 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=2)

    print(f"cards={summary['cards']} tasks={summary['tasks']} "
          f"anchors={summary['anchors_total']} "
          f"cards_with_deps={summary['cards_with_deps']}")
    print(f"ERROR={summary['ERROR']} WARNING={summary['WARNING']}")
    for level in ('ERROR', 'WARNING', 'INFO'):
        group = [x for x in findings if x['level'] == level]
        if not group:
            continue
        print(f'--- {level} ({len(group)}) ---')
        for x in group[:args.max_show]:
            print(f"  [{x['category']}] {x['card']}: {x['message']}")
        if len(group) > args.max_show:
            print(f'  ... 其余 {len(group)-args.max_show} 条见 JSON 报告')


if __name__ == '__main__':
    main()
