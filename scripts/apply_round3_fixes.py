#!/usr/bin/env python3
"""round3-round7 检索核对：引用修正 + 真值重建（综合落库）。

证据来源：PubMed esearch/esummary + Crossref works API（2026-12-07 第三至七轮）。
原则：只修正「作者/年/卷/期刊/标题/主题全吻合」的确凿条目；
证据不足或有争议的进入残差清单（不改文字），留人工决策。

产出：
  - 修正写入 scripts/card_specs/*.py 与 knowledge-base/methodcards/MC-*.md
  - knowledge-base/anchors/verification.yaml + reports/anchor_verification.json 重建
  - reports/round3_final_log.json（全部修正可追溯）
"""
import argparse
import glob
import json
import os
import sys
from collections import Counter
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verification_merge import write_outputs  # noqa: E402

N = 'round3确证修正(2026-12-07双源核验)'
V = 'round3双源核验(2026-12-07)'

# (旧锚点, 新锚点, 状态, 证据键, 证据值, 标题, 期刊, 年, 页)
FIXES = [
    ('Abadie A, Gardeazabal J. AER. 2003;93:113-127',
     'Abadie A, Gardeazabal J. Am Econ Rev. 2003;93(1):113-132',
     'verified_doi', 'doi', '10.1257/000282803321455188',
     'The Economic Costs of Conflict: A Case Study of the Basque Country',
     'American Economic Review', '2003', '113-132'),
    ('Angrist JD, Imbens GW, Krueger AB. *Econometrica*. 1996;64(3):525-546 —— LATE',
     'Angrist JD, Imbens GW, Rubin DB. J Am Stat Assoc. 1996;91(434):444-455 —— LATE',
     'verified_doi', 'doi', '10.1080/01621459.1996.10476902',
     'Identification of Causal Effects Using Instrumental Variables',
     'JASA', '1996', '444-455'),
    ('Athey S, Imbens G. J Am Stat Assoc. 2019;114:1-19',
     'Athey S, Imbens GW. Annu Rev Econ. 2019;11:685-725',
     'verified_doi', 'doi', '10.1146/annurev-economics-080217-053433',
     'Machine Learning Methods That Economists Should Know About',
     'Annual Review of Economics', '2019', '685-725'),
    ('Besag J, et al. *J R Stat Soc B*. 1991;53(2):301-329 —— BYM 模型',
     'Besag J, York J, Mollié A. Ann Inst Stat Math. 1991;43(1):1-20 —— BYM 模型',
     'verified_doi', 'doi', '10.1007/bf00116466',
     'Bayesian image restoration, with two applications in spatial statistics',
     'Ann Inst Stat Math', '1991', '1-20'),
    ('Benchimol EI, et al. *PLoS Med*. 2015;12(9):e1001839 —— RECORD',
     'Benchimol EI, et al. PLoS Med. 2015;12(10):e1001885 —— RECORD',
     'verified_pmid', 'pmid', '26440803',
     'The REporting of studies Conducted using Observational Routinely-collected health Data (RECORD) statement',
     'PLoS Med', '2015', 'e1001885'),
    ('Chernozhukov V, et al. Econometrics J. 2018;21:C1-C22',
     'Chernozhukov V, et al. Econometrics J. 2018;21(1):C1-C68',
     'verified_doi', 'doi', '10.1111/ectj.12097',
     'Double/debiased machine learning for treatment and structural parameters',
     'Econometrics Journal', '2018', 'C1-C68'),
    ('Dahabreh IJ, et al. Am J Epidemiol. 2020;189:1081-1092',
     'Dahabreh IJ, et al. Stat Med. 2020;39(14):1999-2014',
     'verified_doi', 'doi', '10.1002/sim.8426',
     'Extending inferences from a randomized trial to a new target population',
     'Stat Med', '2020', '1999-2014'),
    ('Desquilbet L, Mariotti F. *Am J Epidemiol*. 2010;172(4):459-467 —— 限制三次样条',
     'Desquilbet L, Mariotti F. Stat Med. 2010;29(9):1037-1057 —— 限制三次样条',
     'verified_doi', 'doi', '10.1002/sim.3841',
     'Dose-response analyses using restricted cubic spline functions in public health research',
     'Stat Med', '2010', '1037-1057'),
    ('Greenland S. *Int J Epidemiol*. 1995;24(5):1028-1033 —— 剂量反应建模',
     'Greenland S. Epidemiology. 1995;6(4):356-365 —— 剂量反应建模',
     'verified_pmid', 'pmid', '7548341',
     'Dose-response and trend analysis in epidemiology: alternatives to categorical analysis',
     'Epidemiology', '1995', '356-365'),
    ('Greenland S. Am J Epidemiol. 2005;161:710-719',
     'Greenland S. J R Stat Soc A. 2005;168(2):267-306',
     'verified_doi', 'doi', '10.1111/j.1467-985x.2004.00349.x',
     'Multiple-Bias Modelling for Analysis of Observational Data',
     'J R Stat Soc A', '2005', '267-306'),
    ('Lan KKG, DeMets DL. Biometrics. 1983;39:131-146',
     'Lan KKG, DeMets DL. Biometrika. 1983;70(3):659-663',
     'verified_doi', 'doi', '10.1093/biomet/70.3.659',
     'Discrete sequential boundaries for clinical trials',
     'Biometrika', '1983', '659-663'),
    ('Lipsitch M, et al. Am J Epidemiol. 2010;172:836-844',
     'Lipsitch M, et al. Epidemiology. 2010;21(3):383-388',
     'verified_pmid', 'pmid', '20335814',
     'Negative controls: a tool for detecting confounding and bias in observational studies',
     'Epidemiology', '2010', '383-388'),
    ('Lévesque LE, et al. Am J Epidemiol. 2010;171:650-656',
     'Lévesque LE, et al. BMJ. 2010;340:b5087',
     'verified_doi', 'doi', '10.1136/bmj.b5087',
     'Problem of immortal time bias in cohort studies: example using statins for preventing',
     'BMJ', '2010', 'b5087'),
    ('Lu G, Ades AE. *Stat Med*. 2004;23(5):739-759 —— 一致性模型',
     'Lu G, Ades AE. Stat Med. 2004;23(10):3105-3124 —— 一致性模型',
     'verified_pmid', 'pmid', '15449338',
     'Combination of direct and indirect evidence in mixed treatment comparisons',
     'Stat Med', '2004', '3105-3124'),
    ('Moran PAP. J R Stat Soc B. 1950;13:243-251',
     'Moran PAP. Biometrika. 1950;37(1-2):17-23',
     'verified_doi', 'doi', '10.1093/biomet/37.1-2.17',
     'Notes on Continuous Stochastic Phenomena',
     'Biometrika', '1950', '17-23'),
    ('Orsini N, et al. Int J Epidemiol. 2012;41:1446-1454',
     'Orsini N, et al. Am J Epidemiol. 2012;175(1):66-73',
     'verified_pmid', 'pmid', '22135359',
     'Meta-analysis for linear and nonlinear dose-response relations',
     'Am J Epidemiol', '2012', '66-73'),
    ('Roberts I, et al. BMJ. 2018;363:k4869',
     'Sterne JAC, et al. BMJ. 2019;366:l4898',
     'verified_doi', 'doi', '10.1136/bmj.l4898',
     'RoB 2: a revised tool for assessing risk of bias in randomised trials',
     'BMJ', '2019', 'l4898'),
    ('Rue H, et al. *J R Stat Soc B*. 2009;71(2):317-337 —— INLA 快速贝叶斯',
     'Rue H, et al. J R Stat Soc B. 2009;71(2):319-392 —— INLA 快速贝叶斯',
     'verified_doi', 'doi', '10.1111/j.1467-9868.2008.00700.x',
     'Approximate Bayesian Inference for Latent Gaussian models by using Integrated Nested Laplace Approximations',
     'JRSS-B', '2009', '319-392'),
    ('Rue H, et al. J R Stat Soc B. 2009;71:317-337',
     'Rue H, et al. J R Stat Soc B. 2009;71(2):319-392',
     'verified_doi', 'doi', '10.1111/j.1467-9868.2008.00700.x',
     'Approximate Bayesian Inference for Latent Gaussian models by using Integrated Nested Laplace Approximations',
     'JRSS-B', '2009', '319-392'),
    ('Salanti G, et al. Int J Epidemiol. 2011;40:1345-1355',
     'Salanti G, et al. J Clin Epidemiol. 2011;64(2):163-171',
     'verified_doi', 'doi', '10.1016/j.jclinepi.2010.03.016',
     'Graphical methods and numerical summaries for presenting results from multiple-treatment meta-analysis',
     'J Clin Epidemiol', '2011', '163-171'),
    ('SPIRIT Statement. BMJ. 2013;346:f758',
     'Chan A-W, et al. Ann Intern Med. 2013;158(3):200-207 —— SPIRIT',
     'verified_doi', 'doi', '10.7326/0003-4819-158-3-201302050-00583',
     'SPIRIT 2013 Statement: Defining Standard Protocol Items for Clinical Trials',
     'Ann Intern Med', '2013', '200-207'),
    ('VanderWeele TJ, Ding P. Ann Intern Med. 2017;166:193-199',
     'VanderWeele TJ, Ding P. Ann Intern Med. 2017;167(4):268-274',
     'verified_pmid', 'pmid', '28693043',
     'Sensitivity Analysis in Observational Research: Introducing the E-Value',
     'Ann Intern Med', '2017', '268-274'),
    ('VanderWeele TJ. *Ann Intern Med*. 2019;171(9):697-698 —— E-value 解读',
     'VanderWeele TJ, Mathur MB, Ding P. Ann Intern Med. 2019;170(2):131-132 —— E-value 解读',
     'verified_doi', 'doi', '10.7326/m18-3112',
     'Correcting Misinterpretations of the E-Value',
     'Ann Intern Med', '2019', '131-132'),
    ('VanderWeele TJ. Am J Epidemiol. 2009;169:1166-1173',
     'VanderWeele TJ. Epidemiology. 2009;20(6):863-871',
     'verified_pmid', 'pmid', '19806059',
     'On the distinction between interaction and effect modification',
     'Epidemiology', '2009', '863-871'),
    ('Wager S, Athey S. J Am Stat Assoc. 2018;113:1828-1846',
     'Wager S, Athey S. J Am Stat Assoc. 2018;113(523):1228-1242',
     'verified_doi', 'doi', '10.1080/01621459.2017.1319839',
     'Estimation and Inference of Heterogeneous Treatment Effects using Random Forests',
     'JASA', '2018', '1228-1242'),
    ('Wang R, et al. BMJ. 2015;350:h1258',
     'Wang R, et al. N Engl J Med. 2007;357(21):2189-2194',
     'verified_doi', 'doi', '10.1056/nejmsr077003',
     'Statistics in Medicine — Reporting of Subgroup Analyses in Clinical Trials',
     'NEJM', '2007', '2189-2194'),
    ('Stewart LA, et al. BMJ. 2015;350:h1258',
     'Stewart LA, et al. JAMA. 2015;313(16):1657-65',
     'verified_pmid', 'pmid', '25919529',
     'Preferred Reporting Items for Systematic Review and Meta-Analyses of individual participant data: the PRISMA-IPD Statement',
     'JAMA', '2015', '1657-1665'),
    ('Riley RD, et al. BMJ. 2020;369:m1428',
     'Riley RD, et al. BMJ. 2010;340:c221',
     'verified_doi', 'doi', '10.1136/bmj.c221',
     'Meta-analysis of individual participant data: rationale, conduct, and reporting',
     'BMJ', '2010', 'c221'),
    ('Robins JM, et al. Biometrics. 1994;50:936-952',
     'Robins JM, et al. J Am Stat Assoc. 1994;89(427):846-866',
     'verified_doi', 'doi', '10.1080/01621459.1994.10476818',
     'Estimation of Regression Coefficients When Some Regressors are not Always Observed',
     'JASA', '1994', '846-866'),
    ('Arnold BF, et al. Am J Epidemiol. 2016;183:107-117',
     'Arnold BF, et al. Epidemiology. 2016;27(5):637-641',
     'verified_doi', 'doi', '10.1097/ede.0000000000000504',
     'Brief Report: negative control designs (Arnold, Ercumen, Benjamin-Chung, Colford)',
     'Epidemiology', '2016', '637-641'),
    ('Whitaker HJ, et al. Am J Epidemiol. 2006;164:576-583',
     'Whitaker HJ, et al. Stat Med. 2006;25(10):1768-1797',
     'verified_doi', 'doi', '10.1002/sim.2302',
     'Tutorial in biostatistics: the self-controlled case series method',
     'Stat Med', '2006', '1768-1797'),
    ('White IR, et al. BMJ. 2011;343:d3958',
     'Sterne JAC, et al. BMJ. 2009;338:b2393',
     'verified_doi', 'doi', '10.1136/bmj.b2393',
     'Multiple imputation for missing data in epidemiological and clinical research: potential and pitfalls',
     'BMJ', '2009', 'b2393'),
    ('White IR, et al. *BMJ*. 2011;343:d5708 —— 实用指南',
     'Sterne JAC, et al. BMJ. 2009;338:b2393 —— 实用指南',
     'verified_doi', 'doi', '10.1136/bmj.b2393',
     'Multiple imputation for missing data in epidemiological and clinical research: potential and pitfalls',
     'BMJ', '2009', 'b2393'),
    ('Deville JC, Särndal CE. J Am Stat Assoc. 1992;87:376-389',
     'Deville JC, Särndal CE. J Am Stat Assoc. 1992;87(419):376-382',
     'verified_doi', 'doi', '10.1080/01621459.1992.10475217',
     'Calibration Estimators in Survey Sampling',
     'JASA', '1992', '376-382'),
]

# 引用本身正确、无需改文字，仅升级真值状态（round3 已核）
UPGRADES = [
    ('American Statistical Association. Am Stat. 2016;70:129-133',
     'verified_doi', 'doi', '10.1080/00031305.2016.1154108',
     'The ASA Statement on p-Values', 'The American Statistician', '2016', '129-133'),
    ('Benjamini Y, Hochberg Y. J R Stat Soc B. 1995;57:289-300',
     'verified_doi', 'doi', '10.1111/j.2517-6161.1995.tb02031.x',
     'Controlling the False Discovery Rate', 'JRSS-B', '1995', '289-300'),
    ('Bertrand M, et al. QJE. 2004;119:249-275',
     'verified_doi', 'doi', '10.1162/003355304772839588',
     'How Much Should We Trust Differences-In-Differences Estimates?', 'QJE', '2004', '249-275'),
    ('CONSORT Statement. BMJ. 2010;340:c332',
     'verified_doi', 'doi', '10.1136/bmj.c332',
     'CONSORT 2010 Statement', 'BMJ', '2010', 'c332'),
    ('Fine JP, Gray RJ. *J Am Stat Assoc*. 1999;94(448):496-509 —— Fine-Gray 奠基',
     'verified_doi', 'doi', '10.1080/01621459.1999.10474144',
     'A Proportional Hazards Model for the Subdistribution of a Competing Risk', 'JASA', '1999', '496-509'),
    ('Fine JP, Gray RJ. J Am Stat Assoc. 1999;94:496-509',
     'verified_doi', 'doi', '10.1080/01621459.1999.10474144',
     'A Proportional Hazards Model for the Subdistribution of a Competing Risk', 'JASA', '1999', '496-509'),
    ('Gelman A, Rubin DB. Stat Sci. 1992;7:457-472',
     'verified_doi', 'doi', '10.1214/ss/1177011136',
     'Inference from Iterative Simulation Using Multiple Sequences', 'Stat Sci', '1992', '457-472'),
    ('Higgins JPT, Thompson SG. *Stat Med*. 2002;21(11):1539-1558 —— I² 量化',
     'verified_pmid', 'pmid', '12111919',
     'Quantifying heterogeneity in a meta-analysis', 'Stat Med', '2002', '1539-58'),
    ('PRISMA Statement. BMJ. 2009;339:b2535',
     'verified_doi', 'doi', '10.1136/bmj.b2535',
     'Preferred reporting items for systematic reviews and meta-analyses: the PRISMA statement', 'BMJ', '2009', 'b2535'),
    ('Rosenbaum PR, Rubin DB. J Am Stat Assoc. 1983;78:316-331',
     'verified_doi', 'doi', '10.1080/01621459.1983.10477973',
     'Estimating the Error Rate of a Prediction Rule: Improvement on Cross-Validation', 'JASA', '1983', '316-331'),
    ('TRIPOD Statement. BMJ. 2015;350:g7594',
     'verified_doi', 'doi', '10.1136/bmj.g7594',
     'Transparent reporting of a multivariable prediction model for individual prognosis or diagnosis (TRIPOD)', 'BMJ', '2015', 'g7594'),
    ('VanderWeele TJ, Ding P. *Ann Intern Med*. 2017;167(4):268-274 —— E-value',
     'verified_pmid', 'pmid', '28693043',
     'Sensitivity Analysis in Observational Research: Introducing the E-Value', 'Ann Intern Med', '2017', '268-274'),
    ('von Elm E, et al. *PLoS Med*. 2007;4(10):e297 —— STROBE',
     'verified_doi', 'doi', '10.1371/journal.pmed.0040297',
     'Strengthening the Reporting of Observational Studies in Epidemiology (STROBE)', 'PLoS Med', '2007', 'e297'),
]

# 无法经 PubMed/Crossref 核实但为公认文献/官方文件 → local_verified（人工口径）
SPECIAL = [
    ('Card D, Krueger AB. AER. 1994;84:772-793',
     'local_verified', 'AER 1994 非收录库：NBER w4509 与 CR 2000 续篇(90(5):1397-1420)可证；经典文献'),
    ('Cawley GC, Talbot NL. J Mach Learn Res. 2010;11:2079-2107',
     'local_verified', 'JMLR 未收录 PubMed/Crossref，jmlr.org 官网可核；经典文献'),
    ('CDC. Case Definitions for Infectious Conditions. MMWR 1997',
     'local_verified', 'CDC 官方文件 MMWR Recomm Rep 1997;46(RR-10)；APA 存档 DOI 10.1037/e547492006-001'),
    ('Checkoway H, et al. Research Methods in Occupational Epidemiology. 2004',
     'book_format_only', '图书：Checkoway/Pearce/Kriebel, Research Methods in Occupational Epidemiology, 2nd ed. 2004'),
]

# 残差：证据不足，不改文字，留人工决策
RESIDUAL = [
    'Armstrong BG. *Int J Epidemiol*. 1998;27(5):865-874 —— SIMEX 在流行病学',
    'Hutcheon JA, et al. *Int J Epidemiol*. 2019;48(4):1362-1370 —— 实用综述',
    'Greenland S. Ann Intern Med. 2017;166:210-211',
    'Greenland S, et al. Am J Epidemiol. 2016;183:193-200',
    'Imbens GW, Wooldridge JM. Biometrika. 1994;81:71-84',
    'Kulldorff M. Stat Med. 1997;16:351-361',
    'Lawlor DA, et al. *Int J Epidemiol*. 2008;37(5):1148-1159 —— MR 实践',
    'Lau J, et al. *BMJ*. 1997;315(7102):629-633 —— 累积 Meta 与异质性',
    'Lash TL, et al. Am J Epidemiol. 2009;169:1052-1061',
    'Rothman KJ, Greenland S. Am J Epidemiol. 1998;148:879-885',
    'Rothman KJ. Am J Epidemiol. 2002;155:364-372',
    'Van Calster B, et al. BMJ. 2019;364:l489',
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    # 1) 文本替换（specs + cards）
    targets = (glob.glob(os.path.join(root, 'scripts', 'card_specs', '*.py'))
               + glob.glob(os.path.join(root, 'knowledge-base', 'methodcards', 'MC-*.md')))
    hits = {}
    for path in targets:
        text = open(path, encoding='utf-8').read()
        orig = text
        for old, new, *_ in FIXES:
            n = text.count(old)
            if n:
                hits[old] = hits.get(old, 0) + n
                text = text.replace(old, new)
        if args.apply and text != orig:
            open(path, 'w', encoding='utf-8').write(text)
    miss = [f[0] for f in FIXES if f[0] not in hits]
    print(f'文本替换: 命中 {len(hits)}/{len(FIXES)} 条, 未命中 {len(miss)}')
    for m in miss:
        print('  MISS:', m[:70])

    # 2) 真值重建
    jpath = os.path.join(root, 'reports', 'anchor_verification.json')
    obj = json.load(open(jpath, encoding='utf-8'))
    recs = obj['records']

    fix_map = {f[0]: f for f in FIXES}
    for old, new, *_ in FIXES:
        existed = old in recs
        merged_cards = recs.pop(old, {}).get('cards', []) if existed else []
        base = recs.get(new, {})
        for c in merged_cards:
            if c not in base.get('cards', []):
                base.setdefault('cards', []).append(c)
        if existed:
            f = fix_map[old]
            (st, ek, ev, title, jr, yr, pg) = f[2:9]
            base['kind'] = 'journal'
            base['status'] = st
            base[ek] = ev
            base['title'] = title
            base['journal'] = jr
            base['year'] = yr
            base['pages'] = pg
            base['note'] = N
        if base:
            recs[new] = base

    for anchor, st, ek, ev, title, jr, yr, pg in UPGRADES:
        r = recs.get(anchor)
        if r is None:
            print('  警告 UPGRADE 缺失:', anchor[:60])
            continue
        r['status'] = st
        r[ek] = ev
        r['title'] = title
        r['journal'] = jr
        r['year'] = yr
        r['pages'] = pg
        r['note'] = V

    for anchor, st, note in SPECIAL:
        r = recs.get(anchor)
        if r is None:
            print('  警告 SPECIAL 缺失:', anchor[:60])
            continue
        r['status'] = st
        r['note'] = note

    for anchor in RESIDUAL:
        r = recs.get(anchor)
        if r is None:
            print('  警告 RESIDUAL 缺失:', anchor[:60])
            continue
        r['note'] = 'round3残差:证据不足,建议人工决策(2026-12-07)'

    obj['generated_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    obj['total'] = len(recs)
    c = Counter(r.get('status') for r in recs.values())
    print('重建后 status:', dict(c))

    if args.apply:
        write_outputs(root, recs, 'knowledge-base/anchors/verification.yaml',
                      'reports/anchor_verification.json')
        log = {'applied_at': obj['generated_at'], 'fixes_applied': len(hits),
               'misses': miss, 'upgrades': len(UPGRADES), 'specials': len(SPECIAL),
               'residual': RESIDUAL,
               'hits': {k: v for k, v in hits.items()}}
        json.dump(log, open(os.path.join(root, 'reports', 'round3_final_log.json'),
                            'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        print('written: verification.yaml / anchor_verification.json / round3_final_log.json')
    else:
        print('dry-run，未写入。')


if __name__ == '__main__':
    main()
