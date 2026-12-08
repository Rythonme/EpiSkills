#!/usr/bin/env python3
"""应用「检索核对确证」的引用修正到 card_specs 与卡片。

修正来源：reports/citation_research.json（PubMed esummary 证据）
原则：只改证据确凿的条目——
  A. 7 条页码错误：作者/年/卷/期刊/标题全吻合，仅页码抄错；
  B. 4 条卷期页错误：作者/标题/主题全吻合，卷期页写错。
不确定的条目（Whitaker 期刊变更、Higgins 页码缩写）不动，留人工判断。

同时输出 reports/citation_fixes_applied.json 作为可追溯记录。
"""
import argparse
import glob
import json
import os
from datetime import datetime

# (旧锚点, 新锚点, PMID, 类别, 依据)
FIXES = [
    ('Greenland S. Am J Epidemiol. 2000;151:29-36',
     'Greenland S. Am J Epidemiol. 2000;151:531-9',
     '10707923', '页码', 'Problems due to small samples and sparse data in conditional logistic regression analysis'),
    ('Maclure M. Am J Epidemiol. 1991;133:613-619',
     'Maclure M. Am J Epidemiol. 1991;133:144-53',
     '1985444', '页码', 'The case-crossover design: a method for studying transient effects'),
    ('Robins JM, et al. Biometrics. 2000;56:483-490',
     'Robins JM, et al. Biometrics. 2000;56:779-88',
     '10985216', '页码', 'Correcting for noncompliance and dependent censoring in an AIDS Clinical Trial'),
    ('Greenland S. Am J Epidemiol. 1995;142:327-337',
     'Greenland S. Am J Epidemiol. 1995;142:1255-64',
     '7503045', '页码', 'A critical look at methods for handling missing covariates'),
    ('Harron K, et al. Int J Epidemiol. 2017;46:1060-1071',
     'Harron K, et al. Int J Epidemiol. 2017;46:1699-1710',
     '29025131', '页码', 'A guide to evaluating linkage quality for the analysis of linked data'),
    ('Bauer P, Einfälter J. Biometrics. 1994;50:1028-1037',
     'Bauer P, Einfälter J. Biometrics. 1994;50:1029-41',
     '7786985', '页码', 'Evaluation of experiments with adaptive interim analyses'),
    ('Rutter CM, Gatsonis CA. Stat Med. 2001;20:469-489',
     'Rutter CM, Gatsonis CA. Stat Med. 2001;20:2865-84',
     '11568945', '页码', 'A hierarchical regression approach to meta-analysis of diagnostic test accuracy'),
    ('Cori A, et al. Am J Epidemiol. 2013;177:182-190',
     'Cori A, et al. Am J Epidemiol. 2013;178:1505-12',
     '24043437', '卷期页', 'A new framework and software to estimate time-varying reproduction numbers'),
    ('Shea BJ, et al. BMJ. 2017;356:i6795',
     'Shea BJ, et al. BMJ. 2017;358:j4008',
     '28935701', '卷期页', 'AMSTAR 2: a critical appraisal tool for systematic reviews'),
    ('Husereau D, et al. BMJ. 2013;347:f6570',
     'Husereau D, et al. BMJ. 2013;346:f1049',
     '23529982', '卷期页', 'Consolidated Health Economic Evaluation Reporting Standards (CHEERS) statement'),
    ('Snowden JM, et al. Am J Epidemiol. 2011;174:859-868',
     'Snowden JM, et al. Am J Epidemiol. 2011;173:731-8',
     '21415029', '卷期页', 'Implementation of G-computation on a simulated data set'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--apply', action='store_true', help='实际写入；默认 dry-run')
    ap.add_argument('--log', default='reports/citation_fixes_applied.json')
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    targets = (glob.glob(os.path.join(root, 'scripts', 'card_specs', '*.py'))
               + glob.glob(os.path.join(root, 'knowledge-base', 'methodcards', 'MC-*.md')))
    counts = {old: {'files': 0, 'hits': 0} for old, *_ in FIXES}
    for path in targets:
        text = open(path, encoding='utf-8').read()
        orig = text
        for old, new, *_ in FIXES:
            n = text.count(old)
            if n:
                counts[old]['files'] += 1
                counts[old]['hits'] += n
                text = text.replace(old, new)
        if args.apply and text != orig:
            open(path, 'w', encoding='utf-8').write(text)

    report = {
        'applied_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'mode': 'APPLY' if args.apply else 'DRY-RUN',
        'total_fixes': len(FIXES),
        'fixes': [{'old': o, 'new': n, 'pmid': p, 'category': c,
                   'evidence_title': t, 'files_hit': counts[o]['files'],
                   'occurrences': counts[o]['hits']}
                  for o, n, p, c, t in FIXES],
    }
    logpath = os.path.join(root, args.log)
    os.makedirs(os.path.dirname(logpath), exist_ok=True)
    json.dump(report, open(logpath, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    miss = [o for o, *_ in FIXES if counts[o]['hits'] == 0]
    print(f'mode={report["mode"]} fixes={len(FIXES)} misses={len(miss)}')
    for o, *_ in FIXES:
        print(f'  {counts[o]["hits"]}x {o[:58]}')
    if miss:
        print('NOT FOUND:', miss)
    print('written:', args.log)


if __name__ == '__main__':
    main()
