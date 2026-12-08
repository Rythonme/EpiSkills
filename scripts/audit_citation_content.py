#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""audit_citation_content.py — 引用内容核对（不只是存在性）

anchor_verify 只回答"这篇文献存不存在"。本脚本回答"引得对不对"：
  1. 收集核验表中所有 PMID，一次 esummary 批量取标题/页码/期刊
  2. 比对锚点写的卷页与实际页码的首页
  3. 比对文献标题与卡片主题关键词，弱相关标 needs_topic_review

用法：python scripts/audit_citation_content.py --root .
"""
import os
import re
import sys
import json
import argparse
import urllib.parse
import urllib.request
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from anchor_verify import EUTILS, UA, http_json, author_family

CACHE = os.path.join(HERE, '..', 'reports', 'anchor_verify_cache.json')


def first_page(s):
    m = re.search(r'(\d+)\s*[-–]', str(s or ''))
    if m:
        return m.group(1).lstrip('0')
    m = re.search(r'\d+:\s*(\d+)', str(s or ''))
    return m.group(1).lstrip('0') if m else ''


def title_tokens(title):
    stop = {'the', 'a', 'an', 'of', 'and', 'or', 'in', 'for', 'to',
            'on', 'with', 'study', 'analysis', 'effect', 'effects'}
    return {w for w in re.findall(r'[a-z]{4,}', (title or '').lower())
            if w not in stop}


def topic_tokens(card_text):
    # 取卡片全文英文词（含 scenarios 标签、诊断表英文术语、锚点书名）
    return set(re.findall(r'[a-z]{4,}', card_text.lower()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--cache', default='')
    ap.add_argument('--json', default='reports/citation_content_audit.json')
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    cache_path = args.cache or os.path.join(root, 'reports', 'anchor_verify_cache.json')
    if not os.path.exists(cache_path):
        print('no cache:', cache_path)
        return
    cache = json.load(open(cache_path, encoding='utf-8'))
    pmids = sorted({v['pmid'] for v in cache.values() if v.get('pmid')})
    print(f'cached records={len(cache)} unique_pmids={len(pmids)}')
    if not pmids:
        return

    summary = {}
    for i in range(0, len(pmids), 150):
        chunk = pmids[i:i + 150]
        url = (f'{EUTILS}/esummary.fcgi?db=pubmed&retmode=json&id='
               + ','.join(chunk))
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
        summary.update(data.get('result', {}))

    results = []
    for anchor, rec in sorted(cache.items()):
        pmid = rec.get('pmid')
        if not pmid:
            continue
        meta = summary.get(pmid, {})
        actual_pages = meta.get('pages', '')
        m = re.search(r';\s*\d{1,4}:\s*([\w\-]+)', anchor)
        expected_pages = m.group(1) if m else ''
        exp_first = first_page(expected_pages)
        act_first = first_page(actual_pages)
        page_ok = (not exp_first) or (not act_first) or (exp_first == act_first)

        card_text = ''
        for cid in rec.get('cards', []):
            p = os.path.join(root, 'knowledge-base', 'methodcards', cid + '.md')
            if os.path.exists(p):
                card_text = open(p, encoding='utf-8').read()
                break
        t_tokens = title_tokens(meta.get('title', ''))
        c_tokens = topic_tokens(card_text)
        overlap = (len(t_tokens & c_tokens) / len(t_tokens)) if t_tokens else 0

        flags = []
        if not page_ok:
            flags.append(f'页码不符: 锚点 {expected_pages} / PubMed {actual_pages}')
        if overlap < 0.05:
            flags.append(f'标题主题弱相关(overlap={overlap:.0%}): {meta.get("title","")[:80]}')
        if flags:
            results.append({
                'anchor': anchor, 'cards': rec.get('cards', []),
                'pmid': pmid, 'title': meta.get('title', ''),
                'expected_pages': expected_pages, 'actual_pages': actual_pages,
                'topic_overlap': round(overlap, 3),
                'flags': flags,
            })

    out = os.path.join(root, args.json)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump({'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
               'pmids_checked': len(pmids), 'flagged': len(results),
               'results': results},
              open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(f'pmids_checked={len(pmids)} flagged={len(results)}')
    for r in results[:15]:
        print(f"  {r['cards'][0] if r['cards'] else '-'}: {r['flags'][0][:110]}")


if __name__ == '__main__':
    main()
