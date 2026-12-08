#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fix_audit_findings.py — 修复 card_audit 检出的批量生成缺陷

一次性修复（幂等，可重复运行）：
  1. 权威锚点段：用 anchor_utils.split_anchors 合并被分号切断的卷页
  2. EpiBench 任务的 anchors_required：去掉孤立页码，重算锚点关键词
  3. 15 处表格空单元格：按人工映射补写第三列

只处理 179 张生成卡（specs 覆盖），不动人工撰写的 21 张原卡。
"""
import os
import re
import sys
import json
import glob

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from generate_cards import load_specs, split
from anchor_utils import split_anchors

ROOT = os.path.dirname(HERE)
CARD_DIR = os.path.join(ROOT, 'knowledge-base', 'methodcards')
TASK_DIR = os.path.join(ROOT, 'benchmarks', 'tasks')

# 人工补写的第三列：按 (卡片, 章节) -> 依空单元格出现顺序排列的文案
CELL_FIX = {
    ('MC-031', '常见误用'): ['预设规则后按规则判定'],
    ('MC-060', '常见误用'): ['明确目标人群范围'],
    ('MC-062', '常见误用'): ['上界需有外部依据'],
    ('MC-070', '常见误用'): ['报告测量误差方向'],
    ('MC-082', '常见误用'): ['按缺失机制选择方法'],
    ('MC-084', '常见误用'): ['结局缺失需单独说明'],
    ('MC-109', '诊断方法'): ['解释边际与条件口径差异'],
    ('MC-115', '诊断方法'): ['校准曲线报告线性失配'],
    ('MC-121', '诊断方法'): ['无外部验证则降低结论强度'],
    ('MC-123', '诊断方法'): ['评估集不参与任何调参'],
    ('MC-129', '诊断方法'): ['区间类型混淆即判为错误'],
    ('MC-130', '诊断方法'): ['预测重要性不等于因果效应'],
    ('MC-152', '常见误用'): ['结合偏倚与不精确性综合判断'],
    ('MC-153', '常见误用'): ['按 indirect 证据等级标注'],
    ('MC-179', '常见误用'): ['按证据来源分级表述'],
}


def fix_table_cells(text, card_id):
    """逐行状态机：只在目标章节内修表格数据行，避免正则跨越章节。"""
    lines = text.splitlines(True)
    current, blank_idx, n = None, 0, 0
    for i, line in enumerate(lines):
        s = line.strip()
        m = re.match(r'^##\s+(.+?)\s*$', s)
        if m:
            current = m.group(1)
            blank_idx = 0
            continue
        if current not in ('诊断方法', '常见误用') or not s.startswith('|'):
            continue
        cells = [c.strip() for c in s.strip('|').split('|')]
        if set(''.join(cells)) <= set('-: '):
            continue
        if len(cells) == 3 and not cells[2]:
            fixes = CELL_FIX.get((card_id, current), [])
            if blank_idx < len(fixes):
                cells[2] = fixes[blank_idx]
                nl = '\r\n' if line.endswith('\r\n') else '\n'
                lines[i] = '| ' + ' | '.join(cells) + ' |' + nl
                n += 1
            blank_idx += 1
    return ''.join(lines), n


def render_anchor_block(anchors):
    return '## 权威锚点\n\n' + '\n'.join(f'- [x] {a}' for a in anchors)


def anchor_keys(anchors):
    keys = []
    for a in anchors:
        m = re.search(r'`([^`]+)`', a)
        keys.append(m.group(1) if m else (a.split()[0] if a.split() else ''))
    return [x for x in keys if x][:3]


def main():
    specs = {s['id']: s for s in load_specs()}
    card_fixes, cell_fixes, task_fixes = 0, 0, 0

    for sid, s in specs.items():
        path = os.path.join(CARD_DIR, sid + '.md')
        if not os.path.exists(path):
            continue
        text = open(path, encoding='utf-8').read()
        anchors = split_anchors(s['anchors'])

        m = re.search(r'## 权威锚点\s*\n(.*?)(?=\n---|\Z)', text, re.S)
        if m:
            new_block = render_anchor_block(anchors)
            old = m.group(0)
            text = text[:m.start()] + new_block + '\n\n' + text[m.end():].lstrip('\n')
            if old != new_block:
                card_fixes += 1

        text, ncell = fix_table_cells(text, sid)
        cell_fixes += ncell
        open(path, 'w', encoding='utf-8').write(text)

    for p in glob.glob(os.path.join(TASK_DIR, 'EB-*.json')):
        data = json.load(open(p, encoding='utf-8'))
        cid = data.get('expected_card', '')
        if cid not in specs:
            continue
        keys = anchor_keys(split_anchors(specs[cid]['anchors']))
        if data.get('anchors_required') != keys:
            data['anchors_required'] = keys
            data['audit_note'] = '锚点关键词已按合并后文献重算（2026-12-07）'
            json.dump(data, open(p, 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=2)
            task_fixes += 1

    print(f'cards_anchor_fixed={card_fixes} table_cells_fixed={cell_fixes} '
          f'tasks_anchors_fixed={task_fixes}')


if __name__ == '__main__':
    main()
