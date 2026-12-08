# -*- coding: utf-8 -*-
"""第八轮核验：12 条残差引用，走 Semantic Scholar + doi.org（避开限流的 Crossref）。
每条检查「原文」与「建议替换」两个对象，输出结构化证据。"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request

UA = {'User-Agent': 'EpiSkills round8 verification'}

def s2_doi(doi, tries=3):
    """Semantic Scholar 按 DOI 查。"""
    u = ('https://api.semanticscholar.org/graph/v1/paper/DOI:' +
         urllib.parse.quote(doi, safe='') +
         '?fields=title,year,journal,externalIds,authors.name')
    for i in range(tries):
        try:
            req = urllib.request.Request(u, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode('utf-8', 'replace'))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(4 * (2 ** i))
        except Exception:
            time.sleep(4 * (2 ** i))
    return 'ERROR'

def s2_search(q, tries=3):
    """Semantic Scholar 题名检索。"""
    u = ('https://api.semanticscholar.org/graph/v1/paper/search?query=' +
         urllib.parse.quote(q) + '&limit=5&fields=title,year,journal,externalIds,authors.name')
    for i in range(tries):
        try:
            req = urllib.request.Request(u, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode('utf-8', 'replace'))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(4 * (2 ** i))
        except Exception:
            time.sleep(4 * (2 ** i))
    return 'ERROR'

def show(tag, res):
    print(f'-- {tag}')
    if res == 'ERROR':
        print('   [S2 ERROR]')
        return
    if res is None:
        print('   (404 / 无结果)')
        return
    items = res.get('data', [res]) if isinstance(res, dict) else [res]
    for it in items[:4]:
        j = it.get('journal') or {}
        jr = j.get('name', '') or ''
        vol = j.get('volume', '')
        pg = j.get('pages', '')
        au = '; '.join(a.get('name', '') for a in (it.get('authors') or [])[:3])
        doi = (it.get('externalIds') or {}).get('DOI', '')
        print(f"   {it.get('year')} | {jr} {vol}:{pg} | DOI:{doi} | {au}")
        print(f"      {it.get('title', '')[:100]}")

CHECKS = [
    # (编号, 说明, [(检索方式, 参数), ...])
    ('#1 原文 Armstrong 1998 IJE SIMEX',
     [('s', 'Armstrong effects of measurement error relative risk estimators 1998'),
      ('d', '10.1093/ije/27.5.865')]),
    ('#1 替换 Cook-Stefanski JASA 1994 SIMEX',
     [('s', 'Cook Stefanski simulation extrapolation estimation JASA 1994'),
      ('d', '10.1080/01621459.1994.10476874')]),
    ('#2 原文 Hutcheon 2019 IJE 48:1362',
     [('s', 'Hutcheon randomized controlled trials 2019 Int J Epidemiol'),
      ('d', '10.1093/ije/dyz128')]),
    ('#3 原文 Greenland AIM 2017 166:210-211',
     [('s', 'Greenland Annals Internal Medicine 2017 comment 166'),
      ('d', '10.7326/m16-2965')]),
    ('#4 原文 Greenland AJE 2016 183:193',
     [('s', 'Greenland Am J Epidemiol 2016 183 p-values'),
      ('d', '10.1093/aje/kwv341')]),
    ('#4 替换 Greenland Eur J Epidemiol 2016 31:337-350',
     [('d', '10.1007/s10654-016-0149-3')]),
    ('#5 原文 Imbens-Wooldridge Biometrika 1994',
     [('s', 'Imbens Wooldridge simple tests structural hypotheses Biometrika 1994')]),
    ('#5 替换 Frangakis-Rubin Biometrics 2002',
     [('d', '10.1111/j.0006-341x.2002.00021.x')]),
    ('#6 原文 Kulldorff Stat Med 1997',
     [('s', 'Kulldorff spatial scan statistic Statistics in Medicine 1997'),
      ('d', '10.1002/(sici)1097-0258(19970415)16:7<811::aid-sim500>3.0.co;2-z')]),
    ('#7 原文 Lawlor IJE 2008 37:1148',
     [('s', 'Lawlor Int J Epidemiol 2008 Mendelian randomization'),
      ('d', '10.1093/ije/dyn141')]),
    ('#7 替换 Lawlor Stat Med 2008 27:1133',
     [('d', '10.1002/sim.3147')]),
    ('#8 原文 Lau BMJ 1997 315:629（疑为 Egger 漏斗图）',
     [('d', '10.1136/bmj.315.7109.629')]),
    ('#8 替换 Lau-Schmid-Chalmers Stat Med 1995 14:1713',
     [('s', 'Lau Schmid Chalmers cumulative meta-analysis Stat Med 1995')]),
    ('#9 原文 Lash AJE 2009 169:1052',
     [('s', 'Lash Am J Epidemiol 2009 quantitative bias analysis'),
      ('d', '10.1093/aje/kwp008')]),
    ('#9 替换 Lash IJE 2014 43:1969',
     [('d', '10.1093/ije/dyu190')]),
    ('#10 原文 Rothman-Greenland AJE 1998 148:879',
     [('s', 'Rothman Greenland Am J Epidemiol 1998 148 modern criteria'),
      ('d', '10.1093/oxfordjournals.aje.a009606')]),
    ('#10 替换 Rothman-Greenland-Walker AJE 1980 112:467',
     [('d', '10.1093/oxfordjournals.aje.a113015')]),
    ('#11 原文 Rothman AJE 2002 155:364',
     [('s', 'Rothman Am J Epidemiol 2002 155'),
      ('d', '10.1093/aje/155.4.364')]),
    ('#11 替换 Zou AJE 2004 modified Poisson',
     [('d', '10.1093/aje/kwh090')]),
    ('#12 原文 Van Calster BMJ 364:l489（404）',
     [('d', '10.1136/bmj.l489')]),
    ('#12 替换 Van Calster BMJ 366:l1441',
     [('d', '10.1136/bmj.l1441')]),
]

out = {}
for tag, checks in CHECKS:
    print(tag)
    for mode, arg in checks:
        if mode == 'd':
            res = s2_doi(arg)
            show('DOI ' + arg, res)
            out.setdefault(tag, []).append({'mode': 'doi', 'q': arg,
                                            'title': (res or {}).get('title') if isinstance(res, dict) else None,
                                            'year': (res or {}).get('year') if isinstance(res, dict) else None,
                                            'journal': ((res or {}).get('journal') or {}).get('name') if isinstance(res, dict) else None,
                                            'vol': ((res or {}).get('journal') or {}).get('volume') if isinstance(res, dict) else None,
                                            'pages': ((res or {}).get('journal') or {}).get('pages') if isinstance(res, dict) else None,
                                            'authors': [a.get('name') for a in (res or {}).get('authors', [])[:4]] if isinstance(res, dict) else None})
        else:
            res = s2_search(arg)
            show(arg, res)
            data = res.get('data', []) if isinstance(res, dict) else []
            out.setdefault(tag, []).append({'mode': 'search', 'q': arg,
                                            'hits': [{'title': x.get('title'), 'year': x.get('year'),
                                                      'journal': (x.get('journal') or {}).get('name'),
                                                      'vol': (x.get('journal') or {}).get('volume'),
                                                      'pages': (x.get('journal') or {}).get('pages'),
                                                      'doi': (x.get('externalIds') or {}).get('DOI'),
                                                      'authors': [a.get('name') for a in (x.get('authors') or [])[:4]]} for x in data[:4]]})
    time.sleep(1.5)

json.dump(out, open('reports/round8_residual_verify.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\nsaved -> reports/round8_residual_verify.json')
