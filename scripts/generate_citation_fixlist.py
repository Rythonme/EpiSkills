#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""generate_citation_fixlist.py — 从真值核验表生成引用待修清单

不自动改写引用：页码不符可能是匹配到同卷同作者的另一篇文章，
自动改页码会引入新错误。本脚本只生成可执行的核对清单。
"""
import os
import re
import json
import argparse
from datetime import datetime
from collections import defaultdict

MED_JOURNALS = ('Am J Epidemiol', 'Int J Epidemiol', 'Ann Intern Med',
                'BMJ', 'JAMA', 'Lancet', 'Biometrics', 'Stat Med',
                'J Clin Epidemiol', 'Epidemiology', 'Biostatistics')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--verification', default='reports/anchor_verification.json')
    ap.add_argument('--out', default='docs/引用核对待修清单_20261207.md')
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    v = json.load(open(os.path.join(root, args.verification),
                       encoding='utf-8'))
    records = v['records']

    page_bad, med_missing, other_missing = [], [], []
    for anchor, r in records.items():
        item = {'anchor': anchor, 'cards': r.get('cards', []),
                'note': r.get('note', ''), 'pmid': r.get('pmid', ''),
                'title': r.get('title', ''), 'pages': r.get('pages', '')}
        if r.get('page_mismatch'):
            page_bad.append(item)
        elif r.get('status') == 'not_found':
            if any(j in anchor for j in MED_JOURNALS):
                med_missing.append(item)
            else:
                other_missing.append(item)

    lines = [
        '# 引用核对待修清单（2026-12-07）',
        '',
        f'> 生成时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
        '> 来源：`reports/anchor_verification.json`（PubMed 批量真值核验）',
        '> 原则：**不自动改写引用**。页码不符可能是匹配到同卷同作者的另一篇文献，',
        '> 自动替换会引入新错误。请逐条核对后人工修改卡片与 `scripts/card_specs/`。',
        '',
        '## 一、页码不符（高风险，共 %d 条）' % len(page_bad),
        '',
        '这些锚点按「作者+期刊+年+卷」匹配到了 PubMed 文献，但页码与记录不符。',
        '可能是页码抄错，也可能是匹配到同卷另一篇文章——必须看标题确认。',
        '',
        '| 卡片 | 锚点 | PubMed 候选 PMID/页码 | 标题 |',
        '|---|---|---|---|',
    ]
    for x in sorted(page_bad, key=lambda z: z['cards'][0] if z['cards'] else ''):
        a = x['anchor'].replace('|', '\\|')
        t = x['title'][:70].replace('|', '\\|')
        lines.append(f"| {', '.join(x['cards'][:2])} | {a} | "
                     f"{x['pmid']} / {x['pages']} | {t} |")

    lines += [
        '',
        '## 二、医学期刊引用未命中（疑似编造，共 %d 条）' % len(med_missing),
        '',
        '以下引用使用 PubMed 收录的期刊，但按「作者+期刊+年+卷」检索无命中。',
        '真实文献存在但卷/年/作者写错的概率高；请到 PubMed 核对后修正或删除。',
        '',
        '| 卡片 | 锚点 |',
        '|---|---|',
    ]
    for x in sorted(med_missing, key=lambda z: z['cards'][0] if z['cards'] else ''):
        lines.append(f"| {', '.join(x['cards'][:2])} | "
                     f"{x['anchor'].replace('|', '\\|')} |")

    lines += [
        '',
        '## 三、非医学期刊未命中（可能仅因 PubMed 不收录，共 %d 条）' % len(other_missing),
        '',
        'JASA / JMLR / Econometrica 等期刊不在 PubMed 索引范围，',
        '未命中**不等于**引用错误。可用 Crossref 或期刊官网复核。',
        '',
        '| 卡片 | 锚点 |',
        '|---|---|',
    ]
    for x in sorted(other_missing, key=lambda z: z['cards'][0] if z['cards'] else ''):
        lines.append(f"| {', '.join(x['cards'][:2])} | "
                     f"{x['anchor'].replace('|', '\\|')} |")

    lines += [
        '',
        '## 四、处理建议',
        '',
        '1. 优先处理第一节 7 条页码不符：打开 PMID 看标题，确认是否同一篇。',
        '2. 第二节 24 条逐条到 PubMed 检索，修正卷期页或换成真实文献。',
        '3. 同步改 `scripts/card_specs/batch*.py` 中的 `anchors` 字段，',
        '   再用 `python scripts/fix_audit_findings.py` 写回卡片，避免重生成时复现。',
        '4. 修完重跑：`python scripts/anchor_batch_verify.py` → '
        '`python scripts/skillguard.py --root .`。',
        '5. 在全部高风险引用修完前，200 张卡保持 draft，不得发布。',
        '',
    ]

    out = os.path.join(root, args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write('\n'.join(lines))
    print(f'written: {out}')
    print(f'page_mismatch={len(page_bad)} med_missing={len(med_missing)} '
          f'other_missing={len(other_missing)}')


if __name__ == '__main__':
    main()
