#!/usr/bin/env python3
"""生成「人工确认版本清单」：书籍/指南 75 条 + 书目信息不全 102 条。

输出：
  docs/人工确认版本清单_20261207.md   人读版（按问题类型分组，带确认栏）
  reports/confirm_list.csv             Excel 版（可填写确认结果）

诊断逻辑：区分「真的需要人工定版」与「只是期刊缩写未被识别、可自动核验」，
避免用户把 177 条全当成人肉劳动。
"""
import argparse
import csv
import json
import os
import re
from collections import defaultdict

# 常见期刊别名：出现在锚点里但 anchor_utils 的期刊表未收录
JOURNAL_ALIASES = {
    'AER': 'Am Econ Rev', 'QJE': 'Q J Econ', 'J Econ Methods': '?',
    'J R Stat Soc B': 'J R Stat Soc B', 'PLoS Med': 'PLoS Med',
    'Multivar Behav Res': 'Multivariate Behav Res', 'Am Stat': 'Am Stat',
    'MMWR': 'MMWR Recomm Rep', 'Econometrica': 'Econometrica',
    'J Econometrics': 'J Econom', 'Stat Sci': 'Stat Sci',
    'J Am Stat Assoc': 'J Am Stat Assoc', 'Ann Stat': 'Ann Stat',
    'Biometrika': 'Biometrika', 'J Clin Epidemiol': 'J Clin Epidemiol',
    'Eur J Epidemiol': 'Eur J Epidemiol', 'Prev Med': 'Prev Med',
    'Int J Epidemiol': 'Int J Epidemiol', 'Soc Sci Med': 'Soc Sci Med',
    'Health Aff': 'Health Aff', 'J Health Econ': 'J Health Econ',
}
RECOGNIZED = {
    'Am J Epidemiol', 'Ann Intern Med', 'BMJ', 'JAMA', 'Lancet',
    'Epidemiology', 'Int J Epidemiol', 'J Clin Epidemiol', 'Biometrics',
    'Biostatistics', 'Stat Med', 'J Am Stat Assoc', 'Econometrics J',
    'J Mach Learn Res',
}

# 常见报告规范/指南的现行版本，用于把「确认版本」变成「打勾确认」
GUIDE_SUGGEST = [
    (r'CONSORT', '建议 Schulz KF, Altman DG, Moher D. CONSORT 2010 Statement. '
                 'BMJ. 2010;340:c332；扩展条目须注明具体扩展名'),
    (r'PRISMA-S', '建议 Page MJ, et al. PRISMA-S. 2021（检索策略扩展）'),
    (r'PRISMA', '现行 PRISMA 2020：Page MJ, et al. BMJ. 2021;372:n71；'
                '2009 版 Moher D, et al. BMJ. 2009;339:b2535 仅作历史引用'),
    (r'STROBE', '建议 von Elm E, et al. PLoS Med. 2007;4:e297（已有真值命中）'),
    (r'TRIPOD', '建议 Moons KGM, et al. BMJ. 2015;350:g7594；'
                'TRIPOD+AI 2024 用于预测模型 AI 场景'),
    (r'SPIRIT', '建议 Chan AW, et al. BMJ. 2013;346:f758'),
    (r'CHEERS', '现行 CHEERS 2022：Husereau D, et al. BMJ. 2022;376:e067975；'
                '2013 版为旧版'),
    (r'AMSTAR', '建议 Shea BJ, et al. BMJ. 2017;356:i6795（AMSTAR 2）'),
    (r'ROBINS', '建议 Sterne JA, et al. BMJ. 2016;355:i4919（ROBINS-I）'),
    (r'GRADE', '建议 Schünemann HJ, et al. GRADE Handbook. 2013；'
               '或 Balshem H, et al. BMJ. 2011;343:d4018'),
    (r'Cochrane Handbook', '建议 Higgins JPT, Thomas J, Chandler J, et al. '
                          'Cochrane Handbook v6.4（2023）；2019 对应 v6.0/6.1'),
    (r'NICE TSD', '确认 NICE TSD 具体编号与年份（如 TSD 10 / 2013）'),
]


def diagnose(status, anchor):
    """返回 (问题类型, 是否真的需要人工, 建议动作)。"""
    a = anchor.strip()
    has_year = bool(re.search(r'\b(19|20)\d{2}\b', a))
    has_page = bool(re.search(r'\b\d{1,4}\s*:\s*[\w\-]+', a))
    decorated = '*' in a or '——' in a
    alias = None
    for k in JOURNAL_ALIASES:
        if re.search(r'\b' + re.escape(k) + r'\b', a):
            alias = k
            break
    recognized = any(re.search(r'\b' + re.escape(j) + r'\b', a) for j in RECOGNIZED)

    if status == 'book_format_only':
        if recognized or (alias and has_year and has_page):
            return ('类型误判：实为期刊', False,
                    '扩展 anchor_utils.py 期刊表后重跑自动核验，无需人工定版')
        if re.search(r'CONSORT|PRISMA|STROBE|GRADE|COPE|CHEERS|SPIRIT|TRIPOD|AMSTAR|ROBINS|Cochrane|NICE', a, re.I):
            hint = next((s for pat, s in GUIDE_SUGGEST
                         if re.search(pat, a, re.I)),
                        '确认正式名称、发布年份与版本号')
            return ('指南/声明版本', True, hint)
        if re.search(r'COPE|CRediT|Declaration|Helsinki|ARRIVE|GPP', a, re.I):
            return ('其他规范', True,
                    '确认发布机构、年份与正式文件号（无 DOI 需在卡片注明）')
        return ('书籍版次/章节', True,
                '确认作者、书名、版次、出版年；有章节的补章节号')

    # needs_human
    if alias and has_year and has_page and not decorated:
        return ('期刊缩写未识别', False,
                f'别名「{alias}」→ 标准刊名「{JOURNAL_ALIASES[alias]}」，扩展期刊表后可自动核验')
    if alias and has_year and decorated:
        return ('装饰字符干扰 + 别名', False,
                f'去掉 Markdown 星号与中文说明，别名「{alias}」补入期刊表后自动核验')
    if recognized and not has_year:
        return ('缺年份', True, '补出版年份后重跑自动核验')
    if not has_year:
        return ('缺年份', True, '补出版年份；若确无年份，注明访问日期')
    if not has_page and re.search(r'\b\d{4}\b', a):
        return ('缺卷期页', True, '补卷、期、页码或文章号（DOI/PMID 也可）')
    return ('书目信息不全', True, '补全作者、题名、出处三者中缺失项')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--json', default='reports/anchor_verification.json')
    ap.add_argument('--out-md', default='docs/人工确认版本清单_20261207.md')
    ap.add_argument('--out-csv', default='reports/confirm_list.csv')
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    data = json.load(open(os.path.join(root, args.json), encoding='utf-8'))
    recs = data['records']
    if isinstance(recs, list):
        recs = {r['anchor']: r for r in recs}

    buckets = defaultdict(list)
    for anchor, r in recs.items():
        if r.get('status') not in ('book_format_only', 'needs_human'):
            continue
        typ, human, action = diagnose(r['status'], anchor)
        cards = r.get('cards', [])
        buckets[typ].append({
            'anchor': anchor, 'status': r['status'], 'cards': cards,
            'human': human, 'action': action,
        })

    csv_path = os.path.join(root, args.out_csv)
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['问题类型', '需人工', '锚点原文', '涉及卡片', '建议动作',
                    '确认结果(正确/修正为/删除)', '确认人', '确认日期'])
        for typ in sorted(buckets):
            for x in sorted(buckets[typ], key=lambda z: z['anchor']):
                w.writerow([typ, '是' if x['human'] else '否', x['anchor'],
                            ', '.join(x['cards']), x['action'], '', '', ''])

    md = [
        '# 人工确认版本清单（2026-12-07）',
        '',
        '> 来源：`reports/anchor_verification.json`（320 条锚点真值核验结果）',
        '> 适用：书籍/指南 75 条 + 书目信息不全 102 条，共 177 条。',
        '> **重要**：其中一部分只是期刊别名未被识别，可自动核验，已单独分出，',
        '> 请勿在这类条目上浪费人工时间。',
        '',
        '确认方式：在 `reports/confirm_list.csv` 的「确认结果」列填写 `正确` /',
        '`修正为:<新引用>` / `删除`，并填确认人与日期；或将本清单对应行复制到工作记录。',
        '',
    ]
    total_human = sum(1 for v in buckets.values() for x in v if x['human'])
    total_auto = sum(1 for v in buckets.values() for x in v if not x['human'])
    md += [
        '## 概览',
        '',
        '| 问题类型 | 条数 | 是否需人工 |',
        '|---|---:|---|',
    ]
    for typ in sorted(buckets, key=lambda t: -len(buckets[t])):
        vals = buckets[typ]
        need = '是' if any(x['human'] for x in vals) else '否（可自动核验）'
        md.append(f'| {typ} | {len(vals)} | {need} |')
    md += [
        f'| **合计** | **{total_human + total_auto}** | **需人工 {total_human} / 可自动 {total_auto}** |',
        '',
    ]

    for typ in sorted(buckets, key=lambda t: -len(buckets[t])):
        vals = sorted(buckets[typ], key=lambda z: z['anchor'])
        md += [f'## {typ}（{len(vals)} 条，'
               + ('需人工确认）' if vals[0]['human'] else '可自动核验）'),
               '',
               '| # | 锚点原文 | 涉及卡片 | 建议动作 | 确认 |',
               '|---:|---|---|---|---|']
        for i, x in enumerate(vals, 1):
            anchor = x['anchor'].replace('|', '\\|')
            md.append(f'| {i} | `{anchor}` | {", ".join(x["cards"])} | '
                      f'{x["action"]} | □正确 □修正为 □删除 |')
        md.append('')

    md += [
        '## 使用顺序',
        '',
        '1. 先处理「需人工确认」类：书籍版次、指南版本、缺年份/卷期页。',
        '2. 「可自动核验」类统一由 `anchor_utils.py` 扩展期刊表后重跑核验，不需手工。',
        '3. 确认结果写回 `scripts/card_specs/batch*.py` 的 `anchors` 字段，',
        '   并同步卡片；随后重跑 `anchor_batch_verify.py` 与 `skillguard.py`。',
        '4. 在全部高风险引用修完前，200 张卡保持 draft。',
        '',
    ]
    out_md = os.path.join(root, args.out_md)
    os.makedirs(os.path.dirname(out_md), exist_ok=True)
    open(out_md, 'w', encoding='utf-8').write('\n'.join(md) + '\n')
    print(f'written: {out_md}')
    print(f'written: {csv_path}')
    print(f'total={total_human + total_auto} human={total_human} auto={total_auto}')


if __name__ == '__main__':
    main()
