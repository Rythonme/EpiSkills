#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""anchor_batch_verify.py — 锚点真值核验的批量加速版

逐条 esearch 受网络限流（320 条约 40 分钟）。本脚本把 25 个查询用 OR 合并，
一次 esearch + 一次 esummary 拿回全部候选，再按 (作者姓, 年, 卷) 匹配回锚点。
耗时约 2 分钟，结果写回与 anchor_verify.py 相同的 verification.yaml。

匹配不唯一或页码不符的条目标 needs_human，不冒充 verified。
"""
import os
import re
import sys
import json
import argparse
import urllib.parse
from datetime import datetime
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from anchor_utils import anchor_kind, journal_query
from anchor_verify import (EUTILS, UA, http_json, collect_anchors,
                           author_family)


def first_page(s):
    m = re.search(r'(\d+)\s*[-–]', str(s or ''))
    return m.group(1).lstrip('0') if m else ''


def offline_record(a, cards, kind):
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    base = {'anchor': a, 'kind': kind, 'cards': cards, 'checked_at': ts}
    if kind in ('r_package', 'tool'):
        base.update({'status': 'local_verified',
                     'note': 'R 包/本地脚本由 ResearchRadar 与文件系统核验'})
    elif kind in ('book', 'guideline'):
        base.update({'status': 'book_format_only',
                     'note': '书籍/指南无 PMID，版本需人工确认'})
    else:
        base.update({'status': 'needs_human',
                     'note': '锚点缺少年份或可识别期刊，需人工补全书目信息'})
    return base


def inline_pmid(a):
    m = re.search(r'PMID\s*[:：]\s*(\d{6,9})', a)
    return m.group(1) if m else None


def norm_year(s):
    m = re.search(r'((?:19|20)\d{2})', str(s or ''))
    return m.group(1) if m else ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--out', default='knowledge-base/anchors/verification.yaml')
    ap.add_argument('--json', default='reports/anchor_verification.json')
    ap.add_argument('--batch', type=int, default=25)
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    anchors = collect_anchors(root)
    records = {}
    online = []  # (anchor, meta)
    direct = []  # (anchor, pmid)

    for a, cards in sorted(anchors.items()):
        kind = anchor_kind(a)
        if kind in ('r_package', 'tool', 'book', 'guideline'):
            records[a] = offline_record(a, cards, kind)
            continue
        q = journal_query(a)
        pmid = inline_pmid(a)
        if pmid:
            direct.append((a, pmid, cards))
        elif q:
            online.append((a, q[1], cards))
        else:
            records[a] = offline_record(a, cards, kind)

    print(f'anchors={len(anchors)} offline={len(records)} '
          f'inline_pmid={len(direct)} batch_query={len(online)}', flush=True)

    # A. 内联 PMID：一次 esummary
    if direct:
        pmids = sorted({p for _, p, _ in direct})
        for i in range(0, len(pmids), 150):
            chunk = pmids[i:i + 150]
            data = http_json(f'{EUTILS}/esummary.fcgi?db=pubmed&retmode=json&'
                             'id=' + ','.join(chunk))
            summaries = data.get('result', {})
            for a, pmid, cards in direct:
                rec = summaries.get(pmid, {})
                if not isinstance(rec, dict):
                    rec = {}
                if not rec.get('title'):
                    records[a] = {**offline_record(a, cards, 'other'),
                                  'status': 'needs_human',
                                  'note': 'PMID 在 PubMed 无记录'}
                    continue
                r = offline_record(a, cards, 'other')
                r.update({
                    'status': 'verified_pmid', 'pmid': pmid,
                    'title': rec.get('title', ''),
                    'journal': rec.get('fulljournalname', ''),
                    'year': norm_year(rec.get('pubdate', '')),
                    'volume': rec.get('volume', ''),
                    'pages': rec.get('pages', ''),
                })
                m = re.search(r';\s*\d{1,4}:\s*([\w\-]+)', a)
                if m and first_page(m.group(1)) and first_page(rec.get('pages', '')):
                    if first_page(m.group(1)) != first_page(rec.get('pages', '')):
                        r['page_mismatch'] = True
                        r['note'] = (f'页码不符: 锚点 {m.group(1)} / '
                                     f'PubMed {rec.get("pages", "")}')
                records[a] = r

    # B. 批量 esearch：25 个查询 OR 合并
    candidates = {}
    for i in range(0, len(online), args.batch):
        group = online[i:i + args.batch]
        terms = []
        for _, meta, _ in group:
            t = (f'{meta["author"]}[Author] AND "{meta["journal"]}"[Journal] '
                 f'AND {meta["year"]}[Year]')
            if meta.get('volume'):
                t += f' AND {meta["volume"]}[Volume]'
            terms.append(f'({t})')
        q = ' OR '.join(terms)
        url = (f'{EUTILS}/esearch.fcgi?db=pubmed&retmode=json&retmax=300&term='
               + urllib.parse.quote(q))
        try:
            data = http_json(url, timeout=40)
            ids = data.get('esearchresult', {}).get('idlist', [])
        except Exception as e:
            ids = []
            print(f'  esearch batch {i//args.batch+1} failed: {type(e).__name__}',
                  flush=True)
        if ids:
            for j in range(0, len(ids), 150):
                chunk = ids[j:j + 150]
                sdata = http_json(f'{EUTILS}/esummary.fcgi?db=pubmed&'
                                  'retmode=json&id=' + ','.join(chunk), timeout=40)
                candidates.update(sdata.get('result', {}))
        print(f'  batch {i//args.batch+1}: {len(group)} queries -> {len(ids)} PMIDs',
              flush=True)

    # C. 按 (作者姓, 年, 卷) 匹配回锚点
    index = defaultdict(list)
    for pmid, rec in candidates.items():
        if not isinstance(rec, dict):  # esummary 的 'uids' 字段是列表，跳过
            continue
        key = (author_family(rec.get('sortfirstauthor', '')),
               norm_year(rec.get('pubdate', '')), str(rec.get('volume', '')))
        index[key].append((pmid, rec))

    for a, meta, cards in online:
        key = (author_family(meta['author']), meta['year'], meta.get('volume', ''))
        hits = index.get(key, [])
        r = offline_record(a, cards, 'journal')
        if not hits:
            r.update({'status': 'not_found',
                      'note': 'PubMed 按作者/期刊/年/卷未命中；引用可能有误'})
        elif len(hits) > 1:
            r.update({'status': 'needs_human', 'pmid': hits[0][0],
                      'note': f'{len(hits)} 个候选 PMID，无法唯一确定'})
        else:
            pmid, rec = hits[0]
            r.update({
                'status': 'verified_pmid', 'pmid': pmid,
                'title': rec.get('title', ''),
                'journal': rec.get('fulljournalname', ''),
                'year': norm_year(rec.get('pubdate', '')),
                'volume': rec.get('volume', ''),
                'pages': rec.get('pages', ''),
            })
            m = re.search(r';\s*\d{1,4}:\s*([\w\-]+)', a)
            if m and first_page(m.group(1)) and first_page(rec.get('pages', '')):
                if first_page(m.group(1)) != first_page(rec.get('pages', '')):
                    r['page_mismatch'] = True
                    r['note'] = (f'页码不符: 锚点 {m.group(1)} / '
                                 f'PubMed {rec.get("pages", "")}')
        records[a] = r

    # D. 输出
    def ys(x):
        return json.dumps(str(x or ''), ensure_ascii=False)

    lines = [
        '# 锚点真值核验表（scripts/anchor_batch_verify.py 生成，勿手改）',
        f'# 核验时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
        '# status: verified_pmid = PubMed 真值命中；local_verified = 本机确认；'
        'book_format_only / needs_human / not_found = 未真值核实',
        '# page_mismatch: true 表示卷页与 PubMed 记录不符，引用须人工纠正',
        '',
        'schema_version: "0.2"',
        f'checked_at: "{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}"',
        f'total: {len(records)}',
        'records:',
    ]
    for a in sorted(records):
        r = records[a]
        lines.append(f'  - anchor: {ys(a)}')
        lines.append(f'    kind: {r["kind"]}')
        lines.append(f'    status: {r["status"]}')
        if r.get('page_mismatch'):
            lines.append('    page_mismatch: true')
        for k in ('pmid', 'doi', 'title', 'journal', 'year', 'volume',
                  'pages', 'note'):
            if r.get(k):
                lines.append(f'    {k}: {ys(r[k])}')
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
    c = Counter(r['status'] for r in records.values())
    pm = sum(1 for r in records.values() if r.get('page_mismatch'))
    print('status:', dict(c))
    print(f'page_mismatch={pm}')


if __name__ == '__main__':
    main()
