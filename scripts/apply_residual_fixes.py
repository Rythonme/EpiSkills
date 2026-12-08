# -*- coding: utf-8 -*-
"""第八轮：12 条残差引用修正落库（全部经 WebSearch/PubMed 证据确证，2026-12-07）。
- 11 条替换：卡片 .md + spec（如有）+ 真值表
- 1 条删除：Greenland S. Ann Intern Med. 2017;166:210-211（无法定位，E-value 卡保留
  已核实的 VanderWeele-Ding 2017 AIM 167:268-274）
- EB-082/091/092 锚点关键词随替换重算
默认干跑，--apply 才写入。"""
import argparse
import glob
import json
import sys
from datetime import datetime

sys.path.insert(0, 'scripts')

NOTE = 'round8确证修正(2026-12-07, WebSearch/PubMed双源证据)'

R = [
    # (旧锚点全文, 新锚点全文, 状态, 真值字段, 值, 标题, 期刊, 年, 页)
    ('Armstrong BG. *Int J Epidemiol*. 1998;27(5):865-874 —— SIMEX 在流行病学',
     'Armstrong BG. *Occup Environ Med*. 1998;55(10):651-656 —— 测量误差对效应估计的影响',
     'verified_pmid', 'pmid', '9756803',
     'Effect of measurement error on epidemiological studies of environmental and occupational exposures',
     'Occup Environ Med', '1998', '651-656'),
    ('Hutcheon JA, et al. *Int J Epidemiol*. 2019;48(4):1362-1370 —— 实用综述',
     'Hutcheon JA, Chiolero A, Hanley JA. BMJ. 2010;340:c2289 —— 随机测量误差与回归稀释偏倚',
     'verified_doi', 'doi', '10.1136/bmj.c2289',
     'Random measurement error and regression dilution bias',
     'BMJ', '2010', 'c2289'),
    ('Greenland S, et al. Am J Epidemiol. 2016;183:193-200',
     'Greenland S, Senn SJ, Rothman KJ, et al. Eur J Epidemiol. 2016;31(4):337-350',
     'verified_pmid', 'pmid', '27209009',
     'Statistical tests, P values, confidence intervals, and power: a guide to misinterpretations',
     'Eur J Epidemiol', '2016', '337-350'),
    ('Imbens GW, Wooldridge JM. Biometrika. 1994;81:71-84',
     'Frangakis CE, Rubin DB. Biometrics. 2002;58(1):21-29',
     'verified_doi', 'doi', '10.1111/j.0006-341x.2002.00021.x',
     'Principal stratification in causal inference',
     'Biometrics', '2002', '21-29'),
    ('Kulldorff M. Stat Med. 1997;16:351-361',
     'Kulldorff M. Stat Med. 1997;16(7):811-823',
     'verified_doi', 'doi', '10.1002/(SICI)1097-0258(19970415)16:7<811::AID-SIM500>3.0.CO;2-Z',
     'A spatial scan statistic', 'Stat Med', '1997', '811-823'),
    ('Lawlor DA, et al. *Int J Epidemiol*. 2008;37(5):1148-1159 —— MR 实践',
     'Lawlor DA, Harbord RM, Sterne JAC, et al. *Stat Med*. 2008;27(8):1133-1163 —— MR 实践',
     'verified_pmid', 'pmid', '17886233',
     'Mendelian randomization: using genes as instruments for making causal inferences in epidemiology',
     'Stat Med', '2008', '1133-1163'),
    ('Lau J, et al. *BMJ*. 1997;315(7102):629-633 —— 累积 Meta 与异质性',
     'Lau J, Schmid CH, Chalmers TC. *J Clin Epidemiol*. 1995;48(1):45-57 —— 累积 Meta 与异质性',
     'verified_doi', 'doi', '10.1016/0895-4356(94)00106-z',
     'Cumulative meta-analysis of clinical trials builds evidence for exemplary medical care',
     'J Clin Epidemiol', '1995', '45-57'),
    ('Lash TL, et al. Am J Epidemiol. 2009;169:1052-1061',
     'Lash TL, Fox MP, MacLehose RF, et al. Int J Epidemiol. 2014;43(6):1969-1985',
     'verified_doi', 'doi', '10.1093/ije/dyu190',
     'Good practices for quantitative bias analysis',
     'Int J Epidemiol', '2014', '1969-1985'),
    ('Rothman KJ, Greenland S. Am J Epidemiol. 1998;148:879-885',
     'Rothman KJ, Greenland S, Walker AM. Am J Epidemiol. 1980;112(4):467-470',
     'verified_doi', 'doi', '10.1093/oxfordjournals.aje.a113015',
     'Concepts of interaction', 'Am J Epidemiol', '1980', '467-470'),
    ('Rothman KJ. Am J Epidemiol. 2002;155:364-372',
     'Zou G. Am J Epidemiol. 2004;159(7):702-706',
     'verified_pmid', 'pmid', '15033648',
     'A modified Poisson regression approach to prospective studies with binary data',
     'Am J Epidemiol', '2004', '702-706'),
    ('Van Calster B, et al. BMJ. 2019;364:l489',
     'Van Calster B, McLernon DJ, van Smeden M, et al. BMC Med. 2019;17(1):230',
     'verified_doi', 'doi', '10.1186/s12916-019-1466-7',
     'Calibration: the Achilles heel of predictive analytics',
     'BMC Med', '2019', '230'),
]

DELETES = ['Greenland S. Ann Intern Med. 2017;166:210-211']

# EB 任务锚点关键词重算
EB_UPDATES = {
    'EB-082': ({'Greenland': 'E-value'},
               '锚点关键词随引用修正重算：Greenland AIM 2017 无从定位已删除，保留已核实的 VanderWeele-Ding'),
    'EB-091': ({'Imbens': 'Frangakis'},
               '锚点关键词随引用修正重算：Imbens-Wooldridge Biometrika 1994 不存在，换 Frangakis-Rubin'),
    'EB-092': ({'Greenland': '部分识别'},
               '锚点关键词随引用修正重算：Greenland AIM 2017 无从定位已删除'),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    targets = sorted(glob.glob('scripts/card_specs/*.py') +
                     glob.glob('knowledge-base/methodcards/MC-*.md'))
    total = 0
    for old, new, *_ in R:
        hits = []
        for p in targets:
            t = open(p, encoding='utf-8').read()
            n = t.count(old)
            if n:
                hits.append((p, n))
                if args.apply:
                    open(p, 'w', encoding='utf-8').write(t.replace(old, new))
        total += sum(n for _, n in hits)
        flag = 'OK ' if hits else 'MISS'
        print(f'[{flag}] {hits if hits else old[:60]}')

    for d in DELETES:
        hits = []
        for p in targets:
            t = open(p, encoding='utf-8').read()
            # 删除 md 检查行或 spec 分号段
            line_old = f'- [x] {d}\n'
            semi_old = f';{d}'
            if line_old in t:
                hits.append(p)
                if args.apply:
                    open(p, 'w', encoding='utf-8').write(t.replace(line_old, ''))
            elif semi_old in t:
                hits.append(p)
                if args.apply:
                    open(p, 'w', encoding='utf-8').write(t.replace(semi_old, ''))
        total += len(hits)
        print(f'[DEL] {hits if hits else d}')

    if not args.apply:
        print(f'共命中 {total} 处（干跑，未写入）。加 --apply 落库。')
        return

    # ---- 真值表 ----
    from verification_merge import write_outputs
    obj = json.load(open('reports/anchor_verification.json', encoding='utf-8'))
    recs = obj['records']

    for old, new, st, ek, ev, title, jr, yr, pg in R:
        cards = recs.pop(old, {}).get('cards', [])
        base = recs.setdefault(new, {'kind': 'journal', 'cards': []})
        for c in cards:
            if c not in base['cards']:
                base['cards'].append(c)
        base.update({'status': st, ek: ev, 'title': title, 'journal': jr,
                     'year': yr, 'pages': pg, 'note': NOTE})
    for d in DELETES:
        recs.pop(d, None)
    obj['generated_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    write_outputs('.', recs, 'knowledge-base/anchors/verification.yaml',
                  'reports/anchor_verification.json')

    # ---- EB 任务关键词 ----
    for fid, (mapping, note) in EB_UPDATES.items():
        p = f'benchmarks/tasks/{fid}.json'
        d = json.load(open(p, encoding='utf-8'))
        d['anchors_required'] = [mapping.get(a, a) for a in d['anchors_required']]
        d['audit_note'] = note
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(fid, '->', d['anchors_required'])

    from collections import Counter
    print('status:', dict(Counter(r.get('status') for r in recs.values())))


if __name__ == '__main__':
    main()
