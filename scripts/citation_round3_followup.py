#!/usr/bin/env python3
"""第三轮补充：对 unresolved / error / mismatch 条目做定向 Crossref 检索，
输出 top 候选（题名/作者/卷/页/年/DOI）供人工判读，不自动判定。"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from citation_round3 import crossref_query, JOURNAL_HINTS  # noqa: E402

# 锚点片段 -> (检索词, 期刊碎片)
QUERIES = {
    'Abadie AER 2003': ('Abadie Gardeazabal economic costs conflict Basque Country', 'American Economic Review'),
    'Angrist Econometrica 1996': ('Angrist Imbens Krueger identification causal effects instrumental variables', 'Econometrica'),
    'Armstrong IJE 1998': ('Armstrong measurement error relative risk regression', 'International Journal of Epidemiology'),
    'Arnold AJE 2016': ('Arnold colford 2016 American Journal of Epidemiology', 'American Journal of Epidemiology'),
    'Athey JASA 2019': ('Athey Imbens 2019 machine learning', 'Journal of the American Statistical Association'),
    'Besag 1991 BYM': ('Besag York Mollié Bayesian image restoration spatial statistics', 'Annals of the Institute of Statistical Mathematics'),
    'CDC MMWR 1997': ('Case definitions infectious conditions MMWR recommendations', 'MMWR'),
    'Card Krueger AER 1994': ('Card Krueger minimum wages employment', 'American Economic Review'),
    'Cawley JMLR 2010': ('Cawley Talbot over-fitting model selection cross-validation', 'Journal of Machine Learning Research'),
    'Dahabreh AJE 2020': ('Dahabreh generalizing randomized trial results target population', 'American Journal of Epidemiology'),
    'Desquilbet AJE 2010': ('Desquilbet Mariotti dose-response using restricted cubic spline', 'American Journal of Epidemiology'),
    'Greenland AJE 2016 183': ('Greenland 2016 American Journal of Epidemiology 183', 'American Journal of Epidemiology'),
    'Greenland IJE 1995': ('Greenland 1995 International Journal of Epidemiology', 'International Journal of Epidemiology'),
    'Greenland AJE 2005': ('Greenland multiple-bias modelling analysis', 'American Journal of Epidemiology'),
    'Greenland AIM 2017': ('Greenland Annals of Internal Medicine 2017', 'Annals of Internal Medicine'),
    'Hutcheon IJE 2019': ('Hutcheon 2019 International Journal of Epidemiology', 'International Journal of Epidemiology'),
    'Imbens Biometrika 1994': ('Imbens Wooldridge 1994 Biometrika', 'Biometrika'),
    'Kulldorff StatMed 1997': ('Kulldorff spatial scan statistic', 'Statistics in Medicine'),
    'Lan DeMets 1983': ('Lan DeMets discrete sequential boundaries clinical trials', 'Biometrika'),
    'Lash AJE 2009': ('Lash 2009 American Journal of Epidemiology', 'American Journal of Epidemiology'),
    'Lau BMJ 1997': ('Lau cumulative meta-analysis heterogeneity', 'BMJ'),
    'Egger BMJ 1997 315 629': ('Egger bias meta-analysis detected simple graphical test', 'BMJ'),
    'Lawlor IJE 2008': ('Lawlor Mendelian randomization International Journal of Epidemiology 2008', 'International Journal of Epidemiology'),
    'Lipsitch AJE 2010': ('Lipsitch 2010 American Journal of Epidemiology', 'American Journal of Epidemiology'),
    'Lévesque AJE 2010': ('Lévesque interrupted time series', 'American Journal of Epidemiology'),
    'Moore BMJ 2015 h1258': ('process evaluation complex interventions Medical Research Council guidance', 'BMJ'),
    'Moran 1950': ('Moran notes continuous stochastic phenomena', 'Biometrika'),
    'Orsini IJE 2012': ('Orsini 2012 International Journal of Epidemiology', 'International Journal of Epidemiology'),
    'Riley BMJ 2020': ('Riley 2020 BMJ prediction', 'BMJ'),
    'Roberts BMJ 2018 k4869': ('Roberts 2018 BMJ', 'BMJ'),
    'Robins Biometrics 1994': ('Robins 1994 Biometrics', 'Biometrics'),
    'Rothman AJE 1998 148': ('Rothman Greenland 1998 American Journal of Epidemiology', 'American Journal of Epidemiology'),
    'Rothman AJE 2002': ('Rothman 2002 American Journal of Epidemiology 155', 'American Journal of Epidemiology'),
    'Salanti IJE 2011': ('Salanti 2011 International Journal of Epidemiology', 'International Journal of Epidemiology'),
    'SPIRIT 2013': ('SPIRIT 2013 statement defining standard protocol items clinical trials protocols', 'BMJ'),
    'Van Calster BMJ 2019': ('Van Calster 2019 BMJ', 'BMJ'),
    'VanderWeele Ding AIM 166': ('VanderWeele Ding sensitivity analysis observational E-value', 'Annals of Internal Medicine'),
    'VanderWeele AIM 2019': ('VanderWeele 2019 Annals of Internal Medicine E-value', 'Annals of Internal Medicine'),
    'VanderWeele AJE 2009': ('VanderWeele 2009 American Journal of Epidemiology 169', 'American Journal of Epidemiology'),
    'Wager Athey JASA 2018': ('Wager Athey estimation inference heterogeneous treatment effects random forests', 'Journal of the American Statistical Association'),
    'Wang BMJ 2015 h1258': ('BMJ 2015 350 h1258', 'BMJ'),
    'Whitaker AJE 2006': ('Whitaker 2006 American Journal of Epidemiology', 'American Journal of Epidemiology'),
    'White BMJ d5708': ('White 2011 BMJ multiple imputation missing', 'BMJ'),
    'White BMJ d3958': ('BMJ 2011 343 d3958', 'BMJ'),
    'Benchimol RECORD PLoS': ('Benchimol RECORD reporting studies observational routinely collected health data', 'PLoS Medicine'),
}


def show(tag, q, frag):
    try:
        d = crossref_query({'query.bibliographic': q, 'rows': '4'})
    except Exception as e:
        print(f'== {tag}: ERROR {e}')
        return
    print(f'== {tag} ({frag})')
    for it in d.get('message', {}).get('items', []):
        year = ''
        for k in ('published-print', 'published-online', 'issued'):
            dp = it.get(k, {}).get('date-parts', [[None]])
            if dp and dp[0] and dp[0][0]:
                year = str(dp[0][0]); break
        au = '; '.join(a.get('family', '') for a in it.get('author', [])[:3])
        print(f"   {year} | {it.get('volume', '?')}({it.get('issue', '')}):{it.get('page', '?')} | "
              f"{it.get('DOI', '')} | {au} | {(it.get('title', ['']) or [''])[0][:80]}")


def main():
    json.dump({k: v for k, v in QUERIES.items()}, open('reports/round3_followup_queries.json', 'w'), indent=1)
    for tag, (q, frag) in QUERIES.items():
        show(tag, q, frag)


if __name__ == '__main__':
    main()
