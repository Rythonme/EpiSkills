#!/usr/bin/env python3
"""第三轮核验：对全部 not_found 锚点做「PubMed + Crossref」双源清洗检索。

对第一/二轮未命中的原因做针对性处理：
  1. 格式干扰：去掉 markdown 星号与「—— 中文注释」尾巴后再解析；
  2. 非 PubMed 收录期刊（AER/QJE/Econometrica/JMLR 等）：直接走 Crossref；
  3. 声明类（CONSORT/PRISMA/TRIPOD/SPIRIT）：按题名关键词检索；
  4. 页码规范化比较（1539-1558 == 1539-58）。

输出 reports/citation_round3.json：
  verified_pmid / verified_doi / mismatch(卷年作者符但页码不符) / non_pubmed / unresolved
不自动改卡，只产出证据；确凿修正由后续脚本应用。
"""
import argparse
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from citation_research_round2 import http_json, esearch, esummary  # noqa: E402

CROSSREF = 'https://api.crossref.org/works'
UA_CR = {'User-Agent': 'EpiSkills/0.8 citation audit round3 (mailto:research@example.org)'}

# PubMed 收录存疑/不收录的期刊（直接走 Crossref）
NON_PUBMED = ('AER', 'QJE', 'Econometrica', 'Econometrics J', 'J Mach Learn Res',
              'J R Stat Soc B', 'Biometrika', 'Stat Sci', 'Am Stat')

JOURNAL_HINTS = {  # 用于 Crossref container-title 匹配的碎片
    'AER': 'American Economic Review', 'Am Econ Rev': 'American Economic Review',
    'QJE': 'Quarterly Journal of Economics', 'Econometrica': 'Econometrica',
    'Econometrics J': 'Econometrics Journal', 'J Mach Learn Res': 'Journal of Machine Learning Research',
    'J Am Stat Assoc': 'Journal of the American Statistical Association',
    'J R Stat Soc B': 'Journal of the Royal Statistical Society',
    'Biometrika': 'Biometrika', 'Stat Sci': 'Statistical Science',
    'Am Stat': 'American Statistician', 'Am J Epidemiol': 'American Journal of Epidemiology',
    'Int J Epidemiol': 'International Journal of Epidemiology', 'BMJ': 'BMJ',
    'Ann Intern Med': 'Annals of Internal Medicine', 'Stat Med': 'Statistics in Medicine',
    'Biometrics': 'Biometrics', 'PLoS Med': 'PLoS Medicine',
    'Control Clin Trials': ' Controlled Clinical Trials', 'Educ Psychol Meas': 'Educational and Psychological Measurement',
}


def clean(a):
    """去星号、去「—— 注释」尾巴。"""
    t = a.replace('*', '')
    t = re.split(r'\s*[—-]{2,}\s*', t)[0]  # 全角破折号注释
    return t.strip().rstrip(' -')


# 声明类：按题名关键词检索（无作者可依）
STATEMENTS = {
    'CONSORT': 'CONSORT 2010 statement updated guideline reporting parallel group randomised trials',
    'PRISMA': 'Preferred reporting items for systematic reviews and meta-analyses the PRISMA statement',
    'SPIRIT': 'SPIRIT 2013 statement defining standard protocol items for clinical trials protocols',
    'TRIPOD': 'Transparent reporting of a multivariable prediction model individual prognosis diagnosis TRIPOD',
}


def parse_cit(t):
    author = ''
    m = re.match(r'^\s*([A-ZÀ-ÿ][^,\.]+?)(,| et al|\.| and)', t)
    if m and 'Statement' not in t[:m.end()]:
        author = m.group(1).strip()
    if m and not author and 'Statement' not in m.group(1):
        author = m.group(1).strip()
    first_author = author.split(',')[0].strip()
    y = re.search(r'\b((?:19|20)\d{2})\b', t)
    year = y.group(1) if y else ''
    vol, pages, issue = '', '', ''
    mp = re.search(r'[;\.\s](\d{1,4})\s*(\(([\w]+)\))?\s*:\s*([A-Za-z]?\d[\w\-\+]*)(?:-([A-Za-z]?\d[\w\-\+]*))?', t)
    if mp:
        vol = mp.group(1)
        issue = mp.group(3) or ''
        pages = mp.group(4) + ('-' + mp.group(5) if mp.group(5) else '')
    eloc = ''
    me = re.search(r'\b([a-z]\d{3,7})\b', t)  # eLocator 如 c332 / e1001829 / f758 / h1258
    if me:
        eloc = me.group(1)
    j = None
    for k in JOURNAL_HINTS:
        if re.search(r'\b' + re.escape(k) + r'\b', t):
            j = k
            break
    return {'author': first_author, 'year': year, 'volume': vol, 'issue': issue,
            'pages': pages, 'eloc': eloc, 'journal': j, 'text': t}


def norm_pages(p):
    """1539-1558 → ('1539','1558'); 1539-58 → ('1539','1558') 展开尾部缩写。"""
    if not p or '-' not in p:
        return (p or '', p or '')
    a, b = p.split('-', 1)
    a = re.sub(r'^[a-z]', '', a)
    b = re.sub(r'^[a-z]', '', b)
    if len(b) < len(a):
        b = a[:len(a) - len(b)] + b
    return (a, b)


def pages_match(p1, p2):
    if not p1 or not p2:
        return False
    a1, b1 = norm_pages(p1)
    a2, b2 = norm_pages(p2)
    if a1 != a2:
        return False
    return b1 == b2 or b1.startswith(b2) or b2.startswith(b1)


def author_match(name1, name2):
    if not name1 or not name2:
        return False
    s1 = name1.split()[0].lower()
    s2 = name2.split()[0].lower()
    return s1.startswith(s2) or s2.startswith(s1)


_cr_lock = threading.Lock()
_cr_last = [0.0]


def crossref_query(params, rows=6):
    """带节流与 429 退避重试。"""
    q = {'rows': str(rows), 'mailto': 'research@example.org'}
    q.update(params)
    u = CROSSREF + '?' + urllib.parse.urlencode(q)
    last = None
    for i in range(5):
        try:
            with _cr_lock:
                w = 1.1 - (time.time() - _cr_last[0])
                if w > 0:
                    time.sleep(w)
                with urllib.request.urlopen(urllib.request.Request(u, headers=UA_CR), timeout=30) as r:
                    d = json.loads(r.read().decode('utf-8', 'replace'))
                _cr_last[0] = time.time()
            return d
        except Exception as e:
            last = e
            time.sleep(2.0 * (2 ** i))
    raise last


def cr_match(cit):
    """Crossref 检索并匹配。返回 (status, evidence)。"""
    frag = JOURNAL_HINTS.get(cit['journal'], '')
    bib = ' '.join(x for x in [cit['author'], frag, cit['year'],
                               'volume:' + cit['volume'] if cit['volume'] else '',
                               cit['eloc'] or ('page ' + cit['pages'] if cit['pages'] else '')] if x)
    try:
        d = crossref_query({'query.bibliographic': bib})
    except Exception as e:
        return 'error', {'error': str(e)[:120]}
    for it in d.get('message', {}).get('items', []):
        year = ''
        for k in ('published-print', 'published-online', 'issued'):
            dp = it.get(k, {}).get('date-parts', [[None]])
            if dp and dp[0] and dp[0][0]:
                year = str(dp[0][0])
                break
        if year and cit['year'] and year != cit['year']:
            continue
        vol = str(it.get('volume', ''))
        if cit['volume'] and vol and vol != cit['volume']:
            continue
        cont = ' '.join(it.get('container-title', []) or [])
        if frag and frag.lower() not in cont.lower():
            continue
        pg = it.get('page', '') or it.get('article-number', '')
        ev_authors = '; '.join(a.get('family', '') for a in it.get('author', [])[:4])
        title = (it.get('title', ['']) or [''])[0]
        is_statement = not cit['author']
        if is_statement:
            # 声明类：核对题名关键词是否包含「XXX Statement」主词
            key = next((k for k in STATEMENTS if k.lower() in (cit['text'] or '').lower()), None)
            if key and key.lower() not in title.lower():
                continue
        if cit['eloc']:
            if (cit['eloc'].lower() in pg.lower() or cit['eloc'].lower() in (it.get('DOI', '') or '').lower()) \
                    and (author_match(cit['author'], ev_authors) or is_statement):
                return 'verified_doi', {'doi': it.get('DOI', ''), 'title': title,
                                        'journal': cont, 'volume': vol, 'pages': pg, 'year': year,
                                        'authors': ev_authors}
            continue
        if cit['pages'] and pages_match(pg, cit['pages']):
            return 'verified_doi', {'doi': it.get('DOI', ''), 'title': title,
                                    'journal': cont, 'volume': vol, 'pages': pg, 'year': year,
                                    'authors': ev_authors}
        # 卷年作者符但页码不符 → 记 mismatch 候选
        if vol == cit['volume'] and year == cit['year'] and author_match(
                cit['author'], ev_authors):
            return 'mismatch', {'doi': it.get('DOI', ''), 'title': title,
                                'journal': cont, 'volume': vol, 'pages': pg, 'year': year,
                                'authors': ev_authors}
    return 'unresolved', {}


def pubmed_match(cit):
    terms = []
    j = cit['journal'] or ''
    jmap = {'PLoS Med': 'PLoS Med', 'Am J Epidemiol': 'Am J Epidemiol',
            'Int J Epidemiol': 'Int J Epidemiol', 'BMJ': 'BMJ',
            'Ann Intern Med': 'Ann Intern Med', 'Stat Med': 'Stat Med', 'Biometrics': 'Biometrics'}
    if j in jmap:
        t = []
        if cit['author']:
            t.append(cit['author'] + '[Author]')
        if cit['year']:
            t.append(cit['year'] + '[PDAT]')
        t.append(jmap[j] + '[Journal]')
        if cit['volume']:
            t.append(cit['volume'] + '[VI]')
        terms.append(' AND '.join(t))
    if cit['author'] and cit['year']:
        terms.append(f"{cit['author']}[Author] AND {cit['year']}[PDAT] AND {cit['volume']}[VI]"
                     if cit['volume'] else f"{cit['author']}[Author] AND {cit['year']}[PDAT]")
    for term in terms:
        try:
            ids = esearch(term, retmax=8)
        except Exception:
            continue
        if not ids:
            continue
        for x in esummary(ids):
            if cit['year'] and x['year'] != cit['year']:
                continue
            if cit['volume'] and x['volume'] != cit['volume']:
                continue
            if cit['pages'] and not pages_match(x['pages'], cit['pages']):
                continue
            if cit['eloc'] and cit['eloc'] not in x['pages']:
                continue
            if not cit['pages'] and not cit['eloc'] and not author_match(cit['author'], x['authors']):
                continue  # 无页码无 eLocator 的引用必须有作者佐证，防误配书名式引用
            return 'verified_pmid', x
        # 卷年作者符但页码不符候选
        for x in esummary(ids):
            if cit['year'] and x['year'] != cit['year']:
                continue
            if cit['volume'] and x['volume'] != cit['volume']:
                continue
            if author_match(cit['author'], x['authors']):
                return 'mismatch', x
    return 'unresolved', {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--resume', action='store_true', help='跳过上轮已 verified_* 的锚点')
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    recs = json.load(open(os.path.join(root, 'reports', 'anchor_verification.json'),
                          encoding='utf-8'))['records']
    targets = {a: r for a, r in recs.items() if r.get('status') == 'not_found'}
    prev = {}
    prev_path = os.path.join(root, 'reports', 'citation_round3.json')
    if args.resume and os.path.exists(prev_path):
        prev = json.load(open(prev_path, encoding='utf-8')).get('results', {})
    # 上轮误报（eLocator 松匹配）强制重查
    FORCE_RECHECK = ('Checkoway', 'SPIRIT', 'Riley')
    skip = {a for a, r in prev.items()
            if str(r.get('status', '')).startswith('verified')
            and not any(f in a for f in FORCE_RECHECK)}
    todo = {a: r for a, r in targets.items() if a not in skip}
    print('not_found 总数:', len(targets), '| 已验证跳过:', len(targets) - len(todo), '| 本轮待查:', len(todo))
    out, cnt = dict(prev), Counter()
    for i, (anchor, rec) in enumerate(sorted(todo.items()), 1):
        cit = parse_cit(clean(anchor))
        status, ev = ('non_pubmed_or_crossref', {})
        if cit['journal'] in NON_PUBMED:
            status, ev = cr_match(cit)
        else:
            status, ev = pubmed_match(cit)
            if status == 'unresolved':
                status, ev = cr_match(cit)
        out[anchor] = {'kind': rec.get('kind'), 'cards': rec.get('cards', []),
                       'cited': {k: cit[k] for k in ('author', 'year', 'volume', 'pages', 'eloc', 'journal')},
                       'status': status, 'evidence': ev}
        cnt[status] += 1
        short = ev.get('title', '')[:60] if isinstance(ev, dict) else ''
        print(f"[{i:2d}/{len(todo)}] {status:15s} {anchor[:55]}")
        if short:
            print(f"           -> {ev.get('pmid', ev.get('doi', ''))} {short}")
    json.dump({'generated_at': __import__('datetime').datetime.now().isoformat(timespec='seconds'),
               'results': out}, open(os.path.join(root, 'reports', 'citation_round3.json'),
                                     'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('\n汇总:', dict(cnt))
    print('written reports/citation_round3.json')


if __name__ == '__main__':
    main()
