#!/usr/bin/env python3
"""生成「引用修正后仍待人工判断」清单：带 PubMed 检索证据，便于快速决策。

来源：reports/citation_research.json + reports/citation_research_round2.json
排除：已在 apply_citation_fixes.py 中修正的 11 条。
"""
import argparse
import json
import os
import re

FIXED_OLD = [
    'Greenland S. Am J Epidemiol. 2000;151:29-36',
    'Maclure M. Am J Epidemiol. 1991;133:613-619',
    'Robins JM, et al. Biometrics. 2000;56:483-490',
    'Greenland S. Am J Epidemiol. 1995;142:327-337',
    'Harron K, et al. Int J Epidemiol. 2017;46:1060-1071',
    'Bauer P, Einfälter J. Biometrics. 1994;50:1028-1037',
    'Rutter CM, Gatsonis CA. Stat Med. 2001;20:469-489',
    'Cori A, et al. Am J Epidemiol. 2013;177:182-190',
    'Shea BJ, et al. BMJ. 2017;356:i6795',
    'Husereau D, et al. BMJ. 2013;347:f6570',
    'Snowden JM, et al. Am J Epidemiol. 2011;174:859-868',
]
# 明确真值命中、只是格式/页码缩写导致误判，不需修正
ALREADY_OK = {
    'Higgins JPT, Thompson SG. *Stat Med*. 2002;21(11):1539-1558 —— I² 量化':
        'PubMed PMID 12111919，21:1539-58（=1539-1558），引用正确；仅星号/中文说明干扰自动核验',
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--research', default='reports/citation_research.json')
    ap.add_argument('--round2', default='reports/citation_research_round2.json')
    ap.add_argument('--out', default='docs/引用待决策清单_20261207.md')
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    d1 = json.load(open(os.path.join(root, args.research), encoding='utf-8'))
    try:
        d2 = json.load(open(os.path.join(root, args.round2), encoding='utf-8'))
    except Exception:
        d2 = {'results': []}
    r2 = {x['anchor']: x for x in d2['results']}

    rows = []
    for r in d1['results']:
        a = r.get('anchor', '')
        if a in FIXED_OLD or a in ALREADY_OK:
            continue
        cands = r.get('candidates', [])
        extra = r2.get(a, {}).get('candidates', [])
        seen = set()
        cand_lines = []
        for c in cands[:3] + extra[:3]:
            key = c.get('pmid')
            if not key or key in seen:
                continue
            seen.add(key)
            cand_lines.append(f'{c.get("pmid")} | {c.get("volume","")}:{c.get("pages","")} | '
                              f'{c.get("title","")[:78]}')
        verdict = ('无候选：判为编造引用，建议删除或替换为真实文献'
                   if not cand_lines else
                   '有候选但主题不全吻合：须人工看标题后决定改/删')
        rows.append({'anchor': a, 'cards': r.get('cards', []),
                     'mode': r.get('mode'), 'cands': cand_lines,
                     'verdict': verdict})

    lines = [
        '# 引用待决策清单（2026-12-07 检索核对后）',
        '',
        f'> 共 {len(rows)} 条：已在 `docs/引用检索核对报告_20261207.md` 给出证据，',
        '> 本清单是「修正 11 条确凿条目 + 排除 1 条格式误判」后仍需人工拍板的部分。',
        '> **不自动改写**：候选标题与卡片主题不全吻合时，自动替换会引入新错误。',
        '',
        '## 一、引用本身正确、仅格式干扰（无需修改）',
        '',
    ]
    for a, note in ALREADY_OK.items():
        lines.append(f'- `{a}`：{note}')
    lines += ['', '## 二、需人工决策', '',
              '| 卡片 | 原锚点 | PubMed 候选（PMID\\|卷:页\\|标题） | 建议 |',
              '|---|---|---|---|']
    for r in rows:
        cands = '<br>'.join(r['cands']) if r['cands'] else '—'
        lines.append('| ' + ', '.join(r['cards'][:3]) + ' | `'
                     + r['anchor'].replace('|', '\\|') + '` | '
                     + cands.replace('|', '\\|', 1) + ' | ' + r['verdict'] + ' |')
    lines += ['', '## 三、决策后操作', '',
              '1. 在 `scripts/card_specs/batch*.py` 的 `anchors` 字段同步修改/删除；',
              '2. 重跑 `python scripts/apply_citation_fixes.py --root . --apply`（若新增修正）',
              '   或手动改卡片；',
              '3. 重跑 `python scripts/anchor_batch_verify.py` 与 `python scripts/skillguard.py --root .`。', '']
    out = os.path.join(root, args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('written:', args.out)
    print('rows:', len(rows), 'with_candidates:', sum(1 for r in rows if r['cands']))


if __name__ == '__main__':
    main()
