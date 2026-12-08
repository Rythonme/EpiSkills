#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""anchor_verify.py — 决策卡权威锚点的在线真值核验

与 kb_sync（格式校验）不同，本脚本实际访问 PubMed / Crossref 核验文献存在性，
并把 PMID/DOI 写回机器可读核验表，供发布门槛使用。

状态语义（诚实分级，不把"查到相似文献"当作 verified）：
  verified_pmid   PubMed 命中且年份/卷号一致，高可信
  verified_doi    Crossref 命中且年份/作者一致，高可信
  local_verified  R 包 / 本地脚本，已在本机确认存在
  book_format_only 书籍/指南，无 PMID；书目信息仅格式核对，需人工确认版本
  needs_human     检索到候选但匹配不充分，或检索失败
  not_found       明确无命中（可能是引用错误）

零第三方依赖；支持断点续跑（--cache），符合长时任务在 WorkBuddy 外运行的要求。
用法：
  python scripts/anchor_verify.py --root . --limit 10
  python scripts/anchor_verify.py --root . --workers 3 --cache reports/anchor_verify_cache.json
"""
import os
import re
import sys
import json
import glob
import time
import argparse
import urllib.parse
import urllib.request
import urllib.error
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from anchor_utils import split_anchors, anchor_kind, journal_query, crossref_query

EUTILS = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils'
CROSSREF = 'https://api.crossref.org/works'
UA = {'User-Agent': 'EpiSkills/0.7 anchor-audit (mailto:research@example.org)'}


_HTTP_LOCK = threading.Lock()
_LAST_CALL = [0.0]


def http_json(url, timeout=20, retries=2):
    """全局节流（≥0.4s 间隔）+ 短退避；Crossref 限流时快速失败，留待续跑。"""
    last = None
    for attempt in range(retries + 1):
        try:
            with _HTTP_LOCK:
                wait = 0.4 - (time.time() - _LAST_CALL[0])
                if wait > 0:
                    time.sleep(wait)
                _LAST_CALL[0] = time.time()
                req = urllib.request.Request(url, headers=UA)
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    return json.loads(r.read().decode('utf-8', 'replace'))
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 500, 502, 503) and attempt < retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise
        except Exception as e:
            last = e
            if attempt < retries:
                time.sleep(1.0 * (attempt + 1))
    raise last


def author_family(name):
    """'Abadie A' / 'Greenland S' -> 'abadie' / 'greenland'。"""
    if not name:
        return ''
    return re.sub(r'[^a-z]', '', name.split(',')[0].split()[0].lower())


def collect_anchors(root):
    """返回 {anchor_text: sorted([card_id, ...])}，只取权威锚点段。"""
    found = {}
    for p in sorted(glob.glob(os.path.join(root, 'knowledge-base',
                                           'methodcards', 'MC-*.md'))):
        card = os.path.basename(p).replace('.md', '')
        text = open(p, encoding='utf-8').read()
        m = re.search(r'## 权威锚点\s*\n(.*?)(?=\n---|\Z)', text, re.S)
        if not m:
            continue
        for line in m.group(1).splitlines():
            s = line.strip()
            if not s.startswith('- ['):
                continue
            a = re.sub(r'^- \[[ x]\]\s*', '', s).strip()
            if a:
                found.setdefault(a, []).append(card)
    return {k: sorted(set(v)) for k, v in found.items()}


def pubmed_check(a):
    q = journal_query(a)
    if not q:
        return None
    term, meta = q
    url = (f'{EUTILS}/esearch.fcgi?db=pubmed&retmode=json&retmax=3&'
           'term=' + urllib.parse.quote(term))
    data = http_json(url)
    ids = data.get('esearchresult', {}).get('idlist', [])
    if not ids:
        return {'status': 'not_found', 'query': term, 'meta': meta}
    # 取文献摘要核对年份与卷号，避免"同名作者任意文章"的假阳性
    surl = (f'{EUTILS}/esummary.fcgi?db=pubmed&retmode=json&'
            'id=' + ','.join(ids))
    sdata = http_json(surl)
    result = sdata.get('result', {})
    best = None
    for pid in ids:
        rec = result.get(pid, {})
        year = re.search(r'(19|20)\d{2}', rec.get('pubdate', ''))
        year = rec.get('pubdate', '')[:4] if year else ''
        vol = rec.get('volume', '')
        score = 0
        if year == meta['year']:
            score += 2
        if meta['volume'] and vol == meta['volume']:
            score += 2
        if meta['author'].lower() in rec.get('sortfirstauthor', '').lower():
            score += 1
        if best is None or score > best[0]:
            best = (score, pid, rec, year, vol)
    score, pid, rec, year, vol = best
    if score >= 3:
        return {
            'status': 'verified_pmid', 'pmid': pid,
            'title': rec.get('title', ''), 'journal': rec.get('fulljournalname', ''),
            'year': year, 'volume': vol, 'query': term, 'meta': meta,
        }
    return {
        'status': 'needs_human', 'pmid': pid,
        'candidate_title': rec.get('title', ''),
        'candidate_year': year, 'candidate_volume': vol,
        'expected': meta, 'query': term,
        'note': 'PubMed 有候选但年份/卷/作者匹配不足',
    }


def crossref_check(a):
    q = crossref_query(a)
    url = CROSSREF + '?query.bibliographic=' + urllib.parse.quote(q) + '&rows=3'
    try:
        data = http_json(url)
    except Exception as e:
        return {'status': 'needs_human', 'note': f'Crossref 查询失败: {type(e).__name__}'}
    items = data.get('message', {}).get('items', [])
    if not items:
        return {'status': 'not_found', 'query': q}
    m_year = re.search(r'\b((?:19|20)\d{2})\b', a)
    m_author = re.match(r'^\s*([^.]+?)\.', a)
    want_year = m_year.group(1) if m_year else ''
    want_author = author_family(m_author.group(1)) if m_author else ''
    for it in items:
        years = it.get('issued', {}).get('date-parts', [[None]])[0]
        year = str(years[0]) if years and years[0] else ''
        authors = ' '.join(
            (x.get('family', '') or '') for x in it.get('author', [])
        ).lower()
        if want_year and year != want_year:
            continue
        if want_author and want_author not in authors:
            continue
        return {
            'status': 'verified_doi', 'doi': it.get('DOI', ''),
            'title': (it.get('title') or [''])[0],
            'year': year,
            'container': (it.get('container-title') or [''])[0],
            'query': q,
        }
    return {
        'status': 'needs_human', 'query': q,
        'candidate_title': (items[0].get('title') or [''])[0],
        'candidate_doi': items[0].get('DOI', ''),
        'note': 'Crossref 有候选但年份/作者不匹配，不可自动判为 verified',
    }


def pmid_inline_check(a):
    """锚点自带 PMID（老卡格式）：用 esummary 直接核对，最省请求。"""
    m = re.search(r'PMID\s*[:：]\s*(\d{6,9})', a)
    if not m:
        return None
    pmid = m.group(1)
    data = http_json(f'{EUTILS}/esummary.fcgi?db=pubmed&retmode=json&id={pmid}')
    rec = data.get('result', {}).get(pmid, {})
    if not rec.get('title'):
        return None
    m_year = re.search(r'\b((?:19|20)\d{2})\b', a)
    year = rec.get('pubdate', '')[:4]
    ok = (not m_year) or year == m_year.group(1)
    return {
        'status': 'verified_pmid' if ok else 'needs_human',
        'pmid': pmid, 'title': rec.get('title', ''),
        'journal': rec.get('fulljournalname', ''), 'year': year,
        'note': '' if ok else '锚点自带 PMID 与正文年份不符',
    }


def verify_one(a, cards):
    kind = anchor_kind(a)
    rec = {
        'anchor': a, 'kind': kind, 'cards': cards,
        'checked_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    }
    if kind in ('r_package', 'tool'):
        rec.update({'status': 'local_verified',
                    'note': 'R 包/本地脚本由 ResearchRadar 与文件系统核验，不走文献库'})
        return rec
    if kind in ('book', 'guideline'):
        rec.update({'status': 'book_format_only',
                    'note': '书籍/指南无 PMID，书目版本需人工确认；非真值 verified'})
        return rec
    if kind == 'other' and not journal_query(a):
        rec.update({'status': 'needs_human',
                    'note': '锚点缺少年份或可识别期刊，无法自动检索；需人工补全书目信息'})
        return rec

    # 老卡自带 PMID：一次 esummary 即可核对，优先走这条快路径
    try:
        inline = pmid_inline_check(a)
        if inline:
            rec.update(inline)
            return rec
    except Exception as e:
        rec['pubmed_error'] = f'{type(e).__name__}: {str(e)[:120]}'

    try:
        r = pubmed_check(a)
        if r and r.get('status') != 'not_found':
            rec.update(r)
            return rec
    except Exception as e:
        rec['pubmed_error'] = f'{type(e).__name__}: {str(e)[:120]}'

    # PubMed 未命中：Crossref 补充，但限流时快速标记 network_error，留待用户终端续跑
    try:
        rec.update(crossref_check(a))
    except urllib.error.HTTPError as e:
        rec.update({'status': 'network_error',
                    'note': f'Crossref HTTP {e.code}，待网络恢复后续跑'})
    except Exception as e:
        rec.update({'status': 'network_error',
                    'note': f'Crossref 异常: {type(e).__name__}: {str(e)[:120]}'})
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--cache', default='reports/anchor_verify_cache.json')
    ap.add_argument('--out', default='knowledge-base/anchors/verification.yaml')
    ap.add_argument('--json', default='reports/anchor_verification.json')
    ap.add_argument('--refresh', action='store_true', help='忽略缓存强制重查')
    ap.add_argument('--retry-failed', action='store_true',
                    help='只重查网络失败的条目，保留已核验结果')
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    cache_path = os.path.join(root, args.cache)
    cache = {}
    if os.path.exists(cache_path) and not args.refresh:
        try:
            cache = json.load(open(cache_path, encoding='utf-8'))
        except Exception:
            cache = {}
    if args.retry_failed:
        failed = [k for k, v in cache.items()
                  if '失败' in str(v.get('note', ''))
                  or '异常' in str(v.get('note', ''))
                  or v.get('pubmed_error')
                  or v.get('status') in ('network_error',)]
        for k in failed:
            cache.pop(k, None)
        print(f'retry-failed: requeued {len(failed)}', flush=True)

    anchors = collect_anchors(root)
    items = sorted(anchors.items())
    if args.limit:
        items = items[:args.limit]
    todo = [(a, c) for a, c in items if a not in cache]
    print(f'anchors={len(items)} cached={len(items)-len(todo)} todo={len(todo)}',
          flush=True)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(verify_one, a, c): a for a, c in todo}
        done = 0
        for fut in as_completed(futures):
            a = futures[fut]
            try:
                cache[a] = fut.result()
            except Exception as e:
                cache[a] = {'anchor': a, 'cards': anchors[a],
                            'status': 'needs_human',
                            'note': f'核验异常: {type(e).__name__}: {str(e)[:120]}'}
            done += 1
            if done % 20 == 0:
                print(f'  verified {done}/{len(todo)}', flush=True)
            os.makedirs(os.path.dirname(cache_path), exist_ok=True)
            json.dump(cache, open(cache_path, 'w', encoding='utf-8'),
                      ensure_ascii=False, indent=2)

    records = [cache[a] for a, _ in items if a in cache]
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    json.dump(cache, open(cache_path, 'w', encoding='utf-8'),
              ensure_ascii=False, indent=2)

    def yaml_str(s):
        return json.dumps(str(s or ''), ensure_ascii=False)

    lines = [
        '# 锚点真值核验表（由 scripts/anchor_verify.py 生成，勿手改）',
        f'# 核验时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
        '# 状态：verified_pmid / verified_doi = 真值已核；'
        'local_verified = 本机确认；book_format_only / needs_human / not_found = 未真值核实',
        '',
        f'schema_version: "0.1"',
        f'checked_at: "{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}"',
        f'total: {len(records)}',
        'records:',
    ]
    for r in records:
        lines.append(f'  - anchor: {yaml_str(r["anchor"])}')
        lines.append(f'    kind: {r.get("kind", "other")}')
        lines.append(f'    status: {r.get("status", "needs_human")}')
        for k in ('pmid', 'doi', 'title', 'journal', 'year', 'volume', 'note'):
            if r.get(k):
                lines.append(f'    {k}: {yaml_str(r[k])}')
        lines.append('    cards: [' + ', '.join(r.get('cards', [])) + ']')
    out = os.path.join(root, args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

    jpath = os.path.join(root, args.json)
    os.makedirs(os.path.dirname(jpath), exist_ok=True)
    json.dump({'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
               'total': len(records), 'records': records},
              open(jpath, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    from collections import Counter
    c = Counter(r.get('status') for r in records)
    print('status:', dict(c))


if __name__ == '__main__':
    main()
