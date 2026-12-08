#!/usr/bin/env python3
"""第二轮精准检索：按 作者+期刊+年+卷（正确解析卷期括号）重查 33 条未命中。

第一轮 journal_query 的卷正则 `;\\s*(\\d{1,4}):` 遇到 `172(4):459` 会失败，
导致只按 author+journal+year 检索，候选过多而被判 not_found。
本轮修正卷提取，并额外支持「卷:页」直接定位。
"""
import argparse
import json
import os
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

EUTILS = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
UA = {'User-Agent': 'EpiSkills/0.8 (citation audit round2; mailto:research@example.org)'}
import threading
_lock = threading.Lock()
_last = [0.0]

JOURNALS = {
    'Am J Epidemiol': 'Am J Epidemiol', 'Int J Epidemiol': 'Int J Epidemiol',
    'BMJ': 'BMJ', 'Ann Intern Med': 'Ann Intern Med', 'Stat Med': 'Stat Med',
    'Biometrics': 'Biometrics',
}


def http_json(url, timeout=25, retries=3):
    last = None
    for i in range(retries + 1):
        try:
            with _lock:
                w = 0.45 - (time.time() - _last[0])
                if w > 0:
                    time.sleep(w)
                with urllib.request.urlopen(
                        urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                    d = json.loads(r.read().decode('utf-8', 'replace'))
                _last[0] = time.time()
            return d
        except Exception as e:
            last = e
            if i < retries:
                time.sleep(1.5 * (2 ** i))
    raise last


def esearch(term, retmax=10):
    u = EUTILS + 'esearch.fcgi?db=pubmed&retmode=json&retmax=%d&term=%s' % (
        retmax, urllib.parse.quote(term))
    return http_json(u).get('esearchresult', {}).get('idlist', [])


def esummary(ids):
    if not ids:
        return []
    u = EUTILS + 'esummary.fcgi?db=pubmed&retmode=json&id=' + ','.join(ids)
    r = http_json(u).get('result', {})
    out = []
    for i in ids:
        x = r.get(i, {})
        if isinstance(x, dict) and x.get('title'):
            out.append({'pmid': i, 'title': x.get('title', ''),
                        'volume': x.get('volume', ''), 'pages': x.get('pages', ''),
                        'year': x.get('pubdate', '')[:4],
                        'authors': ', '.join(a.get('name', '') for a in x.get('authors', [])
                                             if isinstance(a, dict) and a.get('name'))})
    return out


def parse(a):
    m = re.match(r'^\s*([^.]+?)\.', a)
    y = re.search(r'\b((?:19|20)\d{2})\b', a)
    j = next((j for j in JOURNALS if re.search(r'\b' + re.escape(j) + r'\b', a)), None)
    vp = re.search(r';\s*(\d{1,4})\s*(?:\(\d+\))?\s*:\s*([\w\-]+)', a)
    return {
        'author': (m.group(1).split(',')[0].strip().rstrip(' et al') if m else ''),
        'year': y.group(1) if y else '', 'journal': j,
        'volume': vp.group(1) if vp else '', 'pages': vp.group(2) if vp else '',
    }


def research(item):
    a = item['anchor']
    m = parse(a)
    if not (m['author'] and m['journal'] and m['year']):
        return dict(item, error='parse failed')
    queries = [
        f'{m["author"]}[Author] AND "{m["journal"]}"[Journal] '
        f'AND {m["year"]}[Year]' + (f' AND {m["volume"]}[Volume]' if m['volume'] else ''),
    ]
    if m['volume'] and m['pages']:
        first = re.match(r'(\d+)', m['pages'])
        if first:
            queries.append(f'{m["author"]}[Author] AND "{m["journal"]}"[Journal] '
                           f'AND {m["year"]}[Year] AND {first.group(1)}[Page]')
    all_ids, seen = [], set()
    for q in queries:
        try:
            for i in esearch(q):
                if i not in seen:
                    seen.add(i)
                    all_ids.append(i)
        except Exception as e:
            return dict(item, error=f'{type(e).__name__}: {str(e)[:90]}')
        if all_ids:
            break
    cands = esummary(all_ids[:10])
    return dict(item, meta=m, query=queries[0], candidates=cands)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--research', default='reports/citation_research.json')
    ap.add_argument('--out', default='reports/citation_research_round2.json')
    ap.add_argument('--workers', type=int, default=2)
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    data = json.load(open(os.path.join(root, args.research), encoding='utf-8'))
    items = [r for r in data['results'] if r.get('mode') == 'not_found'
             and parse(r['anchor'])['journal']]
    print('round2 targets:', len(items), flush=True)
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(research, it): it['anchor'] for it in items}
        for fut in as_completed(futs):
            a = futs[fut]
            try:
                results.append(fut.result())
            except Exception as e:
                results.append({'anchor': a, 'error': f'{type(e).__name__}: {str(e)[:90]}'})
            print('  done', a[:45], flush=True)
    out = {'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
           'total': len(results), 'results': results}
    json.dump(out, open(os.path.join(root, args.out), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)
    print('written:', args.out)


if __name__ == '__main__':
    main()
