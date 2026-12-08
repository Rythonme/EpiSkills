#!/usr/bin/env python3
"""第四轮定向核验：对剩余存疑条目用「作者+期刊+卷+年」精准 PubMed 检索 + DOI 直查。
输出候选明细供判读，不自动判定。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from citation_research_round2 import esearch, esummary, http_json  # noqa: E402

# (标签, PubMed 检索式 或 'DOI:xxx' 或 'CR:题名|期刊碎片')
TARGETS = [
    ('Armstrong IJE 1998 v27', 'Armstrong[Author] AND 1998[PDAT] AND Int J Epidemiol[Journal] AND 27[VI]'),
    ('Dahabreh AJE 2020 v189', 'Dahabreh[Author] AND 2020[PDAT] AND Am J Epidemiol[Journal] AND 189[VI]'),
    ('Lash AJE 2009 v169', 'Lash[Author] AND 2009[PDAT] AND Am J Epidemiol[Journal] AND 169[VI]'),
    ('Lawlor IJE 2008 v37', 'Lawlor[Author] AND 2008[PDAT] AND Int J Epidemiol[Journal] AND 37[VI]'),
    ('Rothman AJE 2002 v155', 'Rothman[Author] AND 2002[PDAT] AND Am J Epidemiol[Journal] AND 155[VI]'),
    ('Whitaker AJE 2006 v164', 'Whitaker[Author] AND 2006[PDAT] AND Am J Epidemiol[Journal] AND 164[VI]'),
    ('Kulldorff StatMed 1997 v16', 'Kulldorff[Author] AND 1997[PDAT] AND Stat Med[Journal] AND 16[VI]'),
    ('Lau StatMed 1995 v14', 'Lau[Author] AND 1995[PDAT] AND Stat Med[Journal] AND 14[VI]'),
    ('Arnold AJE 2016 v183', 'Arnold[Author] AND 2016[PDAT] AND Am J Epidemiol[Journal] AND 183[VI]'),
    ('Lipsitch Epidemiology 2010 v21', 'Lipsitch[Author] AND 2010[PDAT] AND Epidemiology[Journal] AND 21[VI]'),
    ('Greenland Epidemiology 1995 v6', 'Greenland[Author] AND 1995[PDAT] AND Epidemiology[Journal] AND 6[VI]'),
    ('Lévesque AJE 2010 v171', 'Lévesque[Author] AND 2010[PDAT] AND Am J Epidemiol[Journal] AND 171[VI]'),
    ('Hutcheon IJE 2019 v48', 'Hutcheon[Author] AND 2019[PDAT] AND Int J Epidemiol[Journal] AND 48[VI]'),
    ('Salanti IJE 2011 v40', 'Salanti[Author] AND 2011[PDAT] AND Int J Epidemiol[Journal] AND 40[VI]'),
    ('Orsini IJE 2012 v41', 'Orsini[Author] AND 2012[PDAT] AND Int J Epidemiol[Journal] AND 41[VI]'),
    ('Greenland AJE 2016 v183', 'Greenland[Author] AND 2016[PDAT] AND Am J Epidemiol[Journal] AND 183[VI]'),
    ('VanderWeele AJE 2009 v169', 'VanderWeele[Author] AND 2009[PDAT] AND Am J Epidemiol[Journal] AND 169[VI]'),
    ('PMID 26440803 RECORD', '26440803[PMID]'),
    ('Lau BMJ 1997 v315', 'Lau[Author] AND 1997[PDAT] AND BMJ[Journal] AND 315[VI]'),
    ('DOI bmj.d5708', 'DOI:10.1136/bmj.d5708'),
    ('DOI bmj.d3958', 'DOI:10.1136/bmj.d3958'),
    ('DOI bmj.e7586 SPIRIT?', 'DOI:10.1136/bmj.e7586'),
    ('DOI bmj.k4869', 'DOI:10.1136/bmj.k4869'),
    ('DOI bmj.m1428', 'DOI:10.1136/bmj.m1428'),
    ('CR Card-Krueger AER', 'CR:Minimum Wages and Employment A Case Study of the Fast-Food Industry in New Jersey and Pennsylvania|American Economic Review'),
    ('CR Angrist LATE', 'CR:Identification of Causal Effects Using Instrumental Variables|'),
    ('CR Imbens-Wooldridge 1994', 'CR:Imbens Wooldridge 1994|Biometrika'),
    ('CR Greenland 2017 AIM 166', 'CR:Greenland 2017|Annals of Internal Medicine'),
]


def crossref_bib(q, frag):
    import urllib.parse
    params = {'query.bibliographic': q, 'rows': '4', 'mailto': 'research@example.org'}
    u = 'https://api.crossref.org/works?' + urllib.parse.urlencode(params)
    import urllib.request
    req = urllib.request.Request(u, headers={'User-Agent': 'EpiSkills round4 (mailto:research@example.org)'})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read().decode('utf-8', 'replace'))
    for it in d.get('message', {}).get('items', []):
        year = ''
        for k in ('published-print', 'published-online', 'issued'):
            dp = it.get(k, {}).get('date-parts', [[None]])
            if dp and dp[0] and dp[0][0]:
                year = str(dp[0][0]); break
        au = '; '.join(a.get('family', '') for a in it.get('author', [])[:4])
        cont = ' '.join(it.get('container-title', []) or [])
        if frag and frag.lower() not in cont.lower():
            continue
        print(f"   CR {year} | {it.get('volume', '?')}({it.get('issue', '')}):{it.get('page', '?')} | "
              f"{it.get('DOI', '')} | {au} | {(it.get('title', ['']) or [''])[0][:80]}")


for tag, q in TARGETS:
    print(f'== {tag}')
    try:
        if q.startswith('DOI:'):
            doi = q[4:]
            u = 'https://api.crossref.org/works/' + doi
            import urllib.request
            req = urllib.request.Request(u, headers={'User-Agent': 'EpiSkills round4 (mailto:research@example.org)'})
            with urllib.request.urlopen(req, timeout=25) as r:
                it = json.loads(r.read().decode('utf-8', 'replace'))['message']
            year = ''
            for k in ('published-print', 'published-online', 'issued'):
                dp = it.get(k, {}).get('date-parts', [[None]])
                if dp and dp[0] and dp[0][0]:
                    year = str(dp[0][0]); break
            au = '; '.join(a.get('family', '') for a in it.get('author', [])[:4])
            print(f"   DOI {year} | {it.get('volume', '?')}({it.get('issue', '')}):{it.get('page', '?')} | "
                  f"{doi} | {au} | {(it.get('title', ['']) or [''])[0][:80]}")
        elif q.startswith('CR:'):
            t, frag = q[3:].split('|', 1)
            crossref_bib(t, frag)
        else:
            ids = esearch(q, retmax=6)
            if not ids:
                print('   (PubMed 无结果)')
            for x in esummary(ids):
                print(f"   PMID {x['pmid']} {x['year']} | {x['volume']}:{x['pages']} | {x['authors'][:45]} | {x['title'][:80]}")
    except Exception as e:
        print(f'   ERROR: {str(e)[:100]}')
