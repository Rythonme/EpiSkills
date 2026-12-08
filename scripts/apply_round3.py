#!/usr/bin/env python3
"""把第三轮双源核验结果落库。

用法：
  python scripts/apply_round3.py --dry-run   # 只看将做什么
  python scripts/apply_round3.py             # 实际写入
规则：
  - verified_pmid / verified_doi → 升级真值状态，写入 pmid/doi/title 证据；
  - mismatch（卷年作者符、页码不符）→ 不自动改，输出修正建议清单；
  - non_pubmed / unresolved / error → 保持 not_found，进入残差清单；
  - 上轮误报（eLocator 松匹配的 SPIRIT/Riley/Checkoway）以本轮 --resume 复查结果为准。
"""
import argparse
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verification_merge import write_outputs  # noqa: E402

TRUE_STATUS = ('verified_pmid', 'verified_doi')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default='.')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    root = os.path.abspath(args.root)

    r3 = json.load(open(os.path.join(root, 'reports', 'citation_round3.json'),
                        encoding='utf-8'))['results']
    jpath = os.path.join(root, 'reports', 'anchor_verification.json')
    obj = json.load(open(jpath, encoding='utf-8'))
    recs = obj['records']

    upgraded, suggestions, residual = [], [], []
    for anchor, r in sorted(r3.items()):
        st = r.get('status')
        ev = r.get('evidence', {})
        if st in TRUE_STATUS:
            rec = recs.get(anchor)
            if rec is None:
                continue
            rec['status'] = st
            if st == 'verified_pmid':
                rec['pmid'] = ev.get('pmid', '')
            else:
                rec['doi'] = ev.get('doi', '')
            rec['title'] = ev.get('title', '')
            rec['journal'] = ev.get('journal', '')
            rec['year'] = ev.get('year', '')
            rec['pages'] = ev.get('pages', '')
            rec['note'] = 'round3 双源核验(2026-12-07)'
            upgraded.append(anchor)
        elif st == 'mismatch':
            suggestions.append({'anchor': anchor, 'cards': r.get('cards', []),
                                'cited': r.get('cited', {}), 'evidence': ev})
        else:
            residual.append({'anchor': anchor, 'status': st, 'cards': r.get('cards', []),
                             'cited': r.get('cited', {}), 'error': ev.get('error', '')})

    print(f'upgraded={len(upgraded)} mismatch建议={len(suggestions)} 残差={len(residual)}')
    for s in suggestions:
        print(f"  [页码不符] {s['anchor'][:70]}")
        print(f"      证据: {s['evidence'].get('doi', s['evidence'].get('pmid', ''))} "
              f"{s['evidence'].get('title', '')[:70]} | 卷{s['evidence'].get('volume', '')}"
              f":{s['evidence'].get('pages', '')}")
    for x in residual:
        print(f"  [{x['status']}] {x['anchor'][:70]}" + (f" ERR:{x['error'][:50]}" if x['error'] else ''))

    if args.dry_run:
        print('dry-run，未写入。')
        return

    # residual 中非 PubMed 收录的经典引用按用户已核对口径标注（不改状态，加说明）
    import datetime
    obj['generated_at'] = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    obj['total'] = len(recs)
    write_outputs(root, recs, 'knowledge-base/anchors/verification.yaml',
                  'reports/anchor_verification.json')
    c = Counter(r.get('status') for r in recs.values())
    print('status:', dict(c))
    json.dump({'suggestions': suggestions, 'residual': residual},
              open(os.path.join(root, 'reports', 'round3_pending.json'), 'w',
                   encoding='utf-8'), ensure_ascii=False, indent=2)
    print('wrote verification.yaml / anchor_verification.json / round3_pending.json')


if __name__ == '__main__':
    main()
