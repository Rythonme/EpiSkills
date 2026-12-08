#!/usr/bin/env python3
"""对 40 条高风险引用做 PubMed 检索核对，输出候选证据表。

输入：reports/anchor_verification.json 中
  - status=verified_pmid 且 page_mismatch=true（7 条页码不符）
  - status=not_found 且属 PubMed 收录期刊（33 条医学期刊未命中）
输出：
  - reports/citation_research.json  每条的候选 PMID/标题/卷期页
  - docs/引用检索核对报告_20261207.md 人读证据表（供决定改/删）

策略：
  - 页码不符：已有 PMID，直接 esummary 取标题，看是否同一篇。
  - 未命中：放宽掉「卷」限制，按 author+journal+year 重查；再退一步只按
    author+year 查；候选按标题相似度排序，但**不自动改写**，只给证据。
"""
import argparse
import html
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

EUTILS = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
UA = {'User-Agent': 'EpiSkills/0.8 (citation audit; mailto:research@example.org)'}
_lock = __import__('threading').Lock()
_last = [0.0]

JOURNAL_MAP = {
    'Am J Epidemiol': 'Am J Epidemiol',
    'Int J Epidemiol': 'Int J Epidemiol',
    'BMJ': 'BMJ',
    'Ann Intern Med': 'Ann Intern Med',
    'Stat Med': 'Stat Med',
    'Biometrics': 'Biometrics',
    'JAMA': 'JAMA',
    'Lancet': 'Lancet',
    'Epidemiology': 'Epidemiology',
    'J Clin Epidemiol': 'J Clin Epidemiol',
    'Biostatistics': 'Biostatistics',
}
STOP = set('the a an of for and or in on with to by from is are as at be '
           'this that we our their its using use study studies method methods '
           'analysis approach based model models'.split())


def http_json(url, timeout=25, retries=4):
    last = None
    for i in range(retries + 1):
        try:
            with _lock:
                wait = 0.45 - (time.time() - _last[0])
                if wait > 0:
                    time.sleep(wait)
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    data = json.loads(r.read().decode('utf-8', 'replace'))
                _last[0] = time.time()
            return data
        except Exception as e:
            last = e
            if i < retries:
                time.sleep(1.5 * (2 ** i))
    raise last


def esearch(term, retmax=8):
    url = EUTILS + 'esearch.fcgi?db=pubmed&retmode=json&retmax=' + str(retmax) \
        + '&term=' + urllib.parse.quote(term)
    d = http_json(url)
    return d.get('esearchresult', {}).get('idlist', [])


def esummary(pmids):
    if not pmids:
        return {}
    url = EUTILS + 'esummary.fcgi?db=pubmed&retmode=json&id=' + ','.join(pmids)
    d = http_json(url)
    res = d.get('result', {})
    out = {}
    for pmid in pmids:
        x = res.get(pmid, {})
        if not isinstance(x, dict):
            continue
        out[pmid] = {
            'pmid': pmid,
            'title': html.unescape(x.get('title', '')),
            'journal': x.get('fulljournalname', x.get('source', '')),
            'volume': x.get('volume', ''),
            'issue': x.get('issue', ''),
            'pages': x.get('pages', ''),
            'year': x.get('pubdate', '')[:4],
            'authors': ', '.join(a.get('name', '') for a in x.get('authors', [])
                                 if isinstance(a, dict) and a.get('name')),
        }
    return out


def parse_anchor(a):
    m_author = re.match(r'^\s*([^.]+?)\.', a)
    m_year = re.search(r'\b((?:19|20)\d{2})\b', a)
    journal = None
    for j in JOURNAL_MAP:
        if re.search(r'\b' + re.escape(j) + r'\b', a):
            journal = j
            break
    m_vol = re.search(r';\s*(\d{1,4})\s*(?:\(\d+\))?\s*:', a)
    return {
        'author': (m_author.group(1).split(',')[0].strip().rstrip(' et al')
                   if m_author else ''),
        'year': m_year.group(1) if m_year else '',
        'journal': journal,
        'volume': m_vol.group(1) if m_vol else '',
        'clean': re.sub(r'[*`]', '', re.sub(r'——.*$', '', a)).strip(),
    }


def topic_tokens(text):
    return set(w for w in re.findall(r'[a-z]{4,}', text.lower())
               if w not in STOP)


def score(title, meta):
    """标题与锚点主题词重合度（粗信号，仅供人工排序，不作自动判定）。"""
    t = topic_tokens(title)
    s = topic_tokens(meta['clean'])
    if not t or not s:
        return 0.0
    return round(len(t & s) / len(s), 3)


def research_page_mismatch(anchor, rec, summaries_cache):
    pmid = rec.get('pmid')
    if not pmid:
        return {'anchor': anchor, 'mode': 'page_mismatch', 'error': 'no pmid'}
    if pmid not in summaries_cache:
        summaries_cache[pmid] = esummary([pmid]).get(pmid, {})
    cand = summaries_cache[pmid]
    return {
        'anchor': anchor, 'mode': 'page_mismatch', 'cards': rec.get('cards', []),
        'claimed_pmid': pmid, 'candidate': cand,
        'score': score(cand.get('title', ''), parse_anchor(anchor)),
        'verdict_hint': ('需看标题：若主题不符则是错误引用；'
                         '若主题相符仅页码写错'),
    }


def research_not_found(anchor, rec):
    meta = parse_anchor(anchor)
    if not meta['author'] or not meta['journal'] or not meta['year']:
        return {'anchor': anchor, 'mode': 'not_found',
                'error': 'extract failed', 'meta': meta,
                'cards': rec.get('cards', [])}
    term = (f'{meta["author"]}[Author] AND "{meta["journal"]}"[Journal] '
            f'AND {meta["year"]}[Year]')
    ids = esearch(term)
    relaxed = False
    if not ids:
        relaxed = True
        term2 = f'{meta["author"]}[Author] AND {meta["year"]}[Year]'
        ids = esearch(term2)
    cands = esummary(ids[:8])
    ranked = sorted(cands.values(),
                    key=lambda c: -score(c.get('title', ''), meta))
    return {
        'anchor': anchor, 'mode': 'not_found', 'cards': rec.get('cards', []),
        'meta': meta, 'query': term, 'relaxed': relaxed,
        'candidates': ranked,
        'verdict_hint': ('候选标题主题吻合且卷期页可补 → 修正；'
                         '全无候选或主题不符 → 判定为编造引用，删除'),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--json', default='reports/anchor_verification.json')
    ap.add_argument('--out', default='reports/citation_research.json')
    ap.add_argument('--md', default='docs/引用检索核对报告_20261207.md')
    ap.add_argument('--workers', type=int, default=2)
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    data = json.load(open(os.path.join(root, args.json), encoding='utf-8'))
    recs = data['records']
    if isinstance(recs, list):
        recs = {r['anchor']: r for r in recs}

    pm = [(a, r) for a, r in recs.items() if r.get('page_mismatch')]
    nf = [(a, r) for a, r in recs.items()
          if r.get('status') == 'not_found'
          and parse_anchor(a)['journal'] in JOURNAL_MAP]
    print(f'page_mismatch={len(pm)} not_found_medical={len(nf)}', flush=True)

    summaries = {}
    results = []
    for a, r in pm:
        results.append(research_page_mismatch(a, r, summaries))
        print('  pm done', a[:45], flush=True)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(research_not_found, a, r): a for a, r in nf}
        for fut in as_completed(futs):
            a = futs[fut]
            try:
                results.append(fut.result())
            except Exception as e:
                results.append({'anchor': a, 'mode': 'not_found',
                                'error': f'{type(e).__name__}: {str(e)[:120]}',
                                'cards': dict(nf)[a].get('cards', [])})
            print('  nf done', a[:45], flush=True)

    out = {'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
           'total': len(results), 'results': results}
    json.dump(out, open(os.path.join(root, args.out), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)

    lines = [
        '# 引用检索核对报告（2026-12-07）',
        '',
        f'> 生成时间：{out["generated_at"]}；共 {len(results)} 条（页码不符 7 + 医学期刊未命中 33）。',
        '> 数据来源：PubMed E-utilities（esearch + esummary）。',
        '> **本报告只提供候选证据，不自动改写引用。**',
        '',
        '## 一、页码不符（已有 PMID，看标题判断）',
        '',
        '| 卡片 | 原锚点 | PMID | PubMed 标题 | 卷:页 | 判断 |',
        '|---|---|---|---|---|---|',
    ]
    for r in results:
        if r.get('mode') != 'page_mismatch':
            continue
        c = r.get('candidate', {})
        t = c.get('title', '').replace('|', '\\|')
        lines.append('| ' + ', '.join(r.get('cards', [])) + ' | `'
                     + r['anchor'].replace('|', '\\|') + '` | '
                     + str(r.get('claimed_pmid', '')) + ' | ' + t[:90]
                     + ' | ' + c.get('volume', '') + ':' + c.get('pages', '')
                     + ' | 主题吻合→改页码；不吻合→换文献 |')
    lines += ['', '## 二、医学期刊未命中（放宽检索后的候选）', '',
              '| 卡片 | 原锚点 | 放宽条件 | 候选 PMID | 候选标题 | 卷:页 | 建议 |',
              '|---|---|---|---|---|---|---|']
    for r in results:
        if r.get('mode') != 'not_found':
            continue
        cands = r.get('candidates', [])
        if not cands:
            lines.append('| ' + ', '.join(r.get('cards', [])) + ' | `'
                         + r['anchor'].replace('|', '\\|') + '` | '
                         + ('是' if r.get('relaxed') else '否')
                         + ' | — | **无候选** | — | **判为编造引用，删除或替换** |')
            continue
        for c in cands[:3]:
            lines.append('| ' + ', '.join(r.get('cards', [])) + ' | `'
                         + r['anchor'].replace('|', '\\|') + '` | '
                         + ('是' if r.get('relaxed') else '否')
                         + ' | ' + c.get('pmid', '') + ' | '
                         + c.get('title', '').replace('|', '\\|')[:80]
                         + ' | ' + c.get('volume', '') + ':'
                         + c.get('pages', '') + ' | 主题吻合→修正 |')
    lines += ['', '## 三、下一步', '',
              '1. 逐行判断「主题是否吻合」；吻合的把卷期页改真实值，',
              '   不吻合或无候选的从卡片与 `card_specs/` 中删除该锚点。',
              '2. 修正后同步重跑 `generate_confirm_list.py`、',
              '   `anchor_batch_verify.py` 与 `skillguard.py`。',
              '3. 全部处理完成前，200 张卡保持 draft。', '']
    md_path = os.path.join(root, args.md)
    os.makedirs(os.path.dirname(md_path), exist_ok=True)
    open(md_path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('written:', args.out, args.md)


if __name__ == '__main__':
    main()
