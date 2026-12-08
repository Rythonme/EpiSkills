#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
epibench_run.py — EpiBench 金标准自动回归评测

定位：回归门禁，不是语义评分器。
  只做 100% 客观可判定的四件事：
    1. 卡片命中   —— expected_card 文件存在且 frontmatter id 一致
    2. 引用合规   —— anchors_required 每个锚点可在 anchors.yaml / 卡片正文解析
    3. 禁止声明   —— forbidden_claims 不出现在卡片正文（防止卡片自身写错）
    4. 要点覆盖   —— expected_points 的概念词在卡片正文中可被发现（关键词近似，非语义理解）
  语义质量（回答是否真的正确）不在脚本判定范围，标为 needs_human。

用法：
  python scripts/epibench_run.py --root .
  python scripts/epibench_run.py --root . --json reports/epibench_latest.json
  python scripts/epibench_run.py --root . --verbose

退出码：0 = 全部通过；1 = 存在 FAIL（可作为 CI 门禁）
零依赖：仅 Python 标准库。
"""

import os
import re
import sys
import json
import glob
import argparse
from datetime import datetime

# 复用同目录校验器的解析函数（自身不执行 main）
from kb_sync import parse_frontmatter, check_card, load_anchor_ids

# ---------- 关键词抽取（零依赖，中文用 2-gram 近似） ----------

STOP_CHARS = set('的了和与是在或应该不可需要对为把用做有这那个时后前中上下也都就而及等更最已被从到以之其此将')


def extract_keywords(text):
    """从中文/英文混合文本抽概念词：英文整词 + 中文 2-gram（过滤停用字）。"""
    kws = set()
    for w in re.findall(r'[A-Za-z][A-Za-z0-9:._+-]{2,}', text):
        kws.add(w.lower())
    for num in re.findall(r'\d+(?:\.\d+)?', text):
        kws.add(num)
    for chunk in re.findall(r'[\u4e00-\u9fff]{2,}', text):
        for i in range(len(chunk) - 1):
            gram = chunk[i:i + 2]
            if all(c not in STOP_CHARS for c in gram):
                kws.add(gram)
    return kws


def coverage(keywords, haystack):
    """关键词在文本中的命中比例。空关键词集返回 1.0。"""
    if not keywords:
        return 1.0
    return sum(1 for k in keywords if k in haystack) / len(keywords)


def claim_check_text(body):
    """剔除「常见误用」章节——该章节列反面教材是合法且必要的，不构成卡片主张。"""
    parts = re.split(r'(?m)^##\s+', body)
    kept = []
    for part in parts:
        title = part.split('\n', 1)[0].strip()
        if title.startswith('常见误用'):
            continue
        kept.append(part)
    return '\n'.join(kept)


def claim_present(claim, body):
    """判断禁止声明是否作为主张出现在正文。

    关键：必须在「同一句/同一表格行」内命中，不能跨句聚合——
    否则卡片里分散出现的「单次」「测量」「金标」会被误判成
    「单次测量可作为金标准」这一错误主张。调用方应传入
    claim_check_text() 结果，跳过「常见误用」章节的反面教材。
    """
    kws = extract_keywords(claim)
    if len(kws) < 2:  # 概念词太少则太泛，不做自动判定
        return False
    # 按句号/分号/换行切分为独立语句单元（表格每行也是独立单元）
    # 否定词：同句出现则为「反驳错误声明」而非「主张错误声明」
    negations = ('不', '非', '无', '未', '错', '误', '避免', '不能', '不可', '禁止', '而非', '并不')
    units = re.split(r'[。；;!?！？\n]+', body)
    for unit in units:
        u = unit.lower()
        if not u.strip():
            continue
        if any(neg in u for neg in negations):
            continue  # 含否定词，视为在纠正该声明
        if coverage(kws, u) >= 0.8:
            return True
    return False


# ---------- 加载 ----------

def load_tasks(root):
    pattern = os.path.join(root, 'benchmarks', 'tasks', 'EB-*.json')
    tasks = []
    for path in sorted(glob.glob(pattern)):
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        data['_path'] = path
        tasks.append(data)
    return tasks


def load_cards(root):
    """返回 {stem: (path, meta, body)}。"""
    cards = {}
    pattern = os.path.join(root, 'knowledge-base', 'methodcards', 'MC-*.md')
    for path in sorted(glob.glob(pattern)):
        meta, body = parse_frontmatter(path)
        cards[os.path.splitext(os.path.basename(path))[0]] = (path, meta or {}, body)
    return cards


def load_anchor_text(root):
    path = os.path.join(root, 'knowledge-base', 'anchors', 'anchors.yaml')
    if not os.path.exists(path):
        return ''
    with open(path, encoding='utf-8') as f:
        return f.read()


# ---------- 单任务评测 ----------

POINT_COVER_THRESHOLD = 0.35  # 一个要点被"可发现"的最低关键词命中率（近似，非语义判定）


def evaluate_task(task, cards, anchor_text, anchor_ids, verbose=False):
    tid = task['id']
    expected = task.get('expected_card', '')
    result = {
        'id': tid,
        'question': task.get('question', ''),
        'expected_card': expected,
        'checks': {},
        'notes': [],
    }

    entry = cards.get(expected)
    if entry is None:
        result['checks'] = {
            'card_hit': False, 'anchor_compliance': False,
            'forbidden_clean': False, 'point_coverage': 0.0,
        }
        result['notes'].append(f'期望卡片不存在: {expected}.md')
        result['verdict'] = 'FAIL'
        return result

    path, meta, body = entry
    check_body = body.lower()
    card_id = meta.get('id', '')

    # 1. 卡片命中：文件存在 + id 与文件名一致
    card_hit = (card_id == expected)
    if not card_hit:
        result['notes'].append(f'frontmatter id="{card_id}" 与 expected_card="{expected}" 不一致')

    # 2. 引用合规：每个锚点关键词可在 anchors.yaml 或正文解析
    missing_anchors = []
    for anchor in task.get('anchors_required', []):
        key = anchor.lower()
        in_yaml = key in anchor_text.lower()
        in_card = key in check_body
        # 处理 "survival::cox.zph" 这类带包名的写法：退化为末段函数名
        tail = key.split('::')[-1]
        resolved = in_yaml or in_card or (tail in anchor_text.lower()) or (tail in check_body)
        if not resolved:
            missing_anchors.append(anchor)
    anchor_ok = not missing_anchors
    if missing_anchors:
        result['notes'].append('未解析锚点: ' + ', '.join(missing_anchors))

    # 3. 禁止声明：只检查主张性正文；「常见误用」章节的反面教材不算卡片主张
    assertion_body = claim_check_text(check_body).lower()
    forbidden_hits = [c for c in task.get('forbidden_claims', []) if claim_present(c, assertion_body)]
    forbidden_clean = not forbidden_hits
    if forbidden_hits:
        result['notes'].append('卡片含禁止声明: ' + ' | '.join(forbidden_hits))

    # 4. 要点覆盖：每个要点关键词命中率，取平均
    pts = task.get('expected_points', [])
    per_point = []
    for pt in pts:
        cv = coverage(extract_keywords(pt), check_body)
        per_point.append(round(cv, 2))
    point_coverage = (sum(per_point) / len(per_point)) if per_point else 1.0
    covered = sum(1 for v in per_point if v >= POINT_COVER_THRESHOLD)
    if verbose:
        result['per_point'] = per_point
    if covered < len(pts):
        result['notes'].append(f'要点可发现 {covered}/{len(pts)}（关键词近似，需人工复核语义）')

    # 卡片自身 schema 合规（复用校验器，硬错误直接判 FAIL）
    kb_errors, kb_warnings, _ = check_card(root_of_cards(path), path, anchor_ids)
    if kb_errors:
        result['notes'].append('卡片 schema 错误: ' + ' | '.join(kb_errors))

    result['checks'] = {
        'card_hit': card_hit,
        'anchor_compliance': anchor_ok,
        'forbidden_clean': forbidden_clean,
        'point_coverage': round(point_coverage, 3),
        'points_discoverable': f'{covered}/{len(pts)}',
        'kb_schema_clean': not kb_errors,
    }
    failed = not (card_hit and anchor_ok and forbidden_clean and not kb_errors)
    result['verdict'] = 'FAIL' if failed else 'PASS'
    return result


def root_of_cards(card_path):
    """从卡片路径反推项目根：cards 位于 <root>/knowledge-base/methodcards/。"""
    return os.path.dirname(os.path.dirname(os.path.dirname(card_path)))


# ---------- 汇总与输出 ----------

def summarize(results):
    n = len(results)
    if n == 0:
        return {}
    card_hit_n = sum(1 for r in results if r['checks'].get('card_hit'))
    anchor_n = sum(1 for r in results if r['checks'].get('anchor_compliance'))
    forbidden_n = sum(1 for r in results if r['checks'].get('forbidden_clean'))
    total_pts = sum(int(r['checks'].get('points_discoverable', '0/0').split('/')[1]) for r in results)
    covered_pts = sum(int(r['checks'].get('points_discoverable', '0/0').split('/')[0]) for r in results)
    avg_cov = sum(r['checks'].get('point_coverage', 0) for r in results) / n
    return {
        'total_tasks': n,
        'card_hit_rate': round(card_hit_n / n, 3),
        'anchor_compliance_rate': round(anchor_n / n, 3),
        'forbidden_claim_rate': round((n - forbidden_n) / n, 3),
        'point_discoverability': round(covered_pts / total_pts, 3) if total_pts else 1.0,
        'avg_point_keyword_coverage': round(avg_cov, 3),
        'pass_count': sum(1 for r in results if r['verdict'] == 'PASS'),
        'fail_count': sum(1 for r in results if r['verdict'] == 'FAIL'),
    }


GATES = {
    'card_hit_rate': 0.90,
    'anchor_compliance_rate': 1.00,
    'forbidden_claim_rate': 0.00,
    'point_discoverability': 0.85,
}


def print_report(results, metrics, verbose=False):
    print('== EpiBench 自动回归 ==')
    print(f'生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print('-' * 78)
    for r in results:
        c = r['checks']
        marks = (
            ('命中', c.get('card_hit')),
            ('引用', c.get('anchor_compliance')),
            ('禁令', c.get('forbidden_clean')),
            ('Schema', c.get('kb_schema_clean')),
        )
        tag = ''.join('✓' if ok else '✗' for _, ok in marks)
        print(f"{r['verdict']:4} {r['id']:7} {tag}  {r['expected_card']}")
        if verbose:
            print(f"       要点关键词覆盖: {c.get('point_coverage')} | 可发现: {c.get('points_discoverable')}")
            for note in r['notes']:
                print(f"       - {note}")
    print('-' * 78)
    if metrics:
        print(f"任务数: {metrics['total_tasks']} | PASS: {metrics['pass_count']} | FAIL: {metrics['fail_count']}")
        print(f"卡片命中率     {metrics['card_hit_rate']:>6.1%}   门禁 ≥{GATES['card_hit_rate']:.0%}")
        print(f"引用合规率     {metrics['anchor_compliance_rate']:>6.1%}   门禁 ={GATES['anchor_compliance_rate']:.0%}")
        print(f"禁止声明率     {metrics['forbidden_claim_rate']:>6.1%}   门禁 ={GATES['forbidden_claim_rate']:.0%}")
        print(f"要点可发现率   {metrics['point_discoverability']:>6.1%}   门禁 ≥{GATES['point_discoverability']:.0%}")
        print(f"要点关键词均覆盖 {metrics['avg_point_keyword_coverage']:>5.1%}  (advisory)")
        gate_fail = [k for k, v in GATES.items()
                     if (metrics[k] < v if k != 'forbidden_claim_rate' else metrics[k] > v)]
        print('-' * 78)
        print('门禁结果: ' + ('PASS ✓' if not gate_fail else 'FAIL ✗ — ' + ', '.join(gate_fail)))
        print('注：要点覆盖为关键词近似，语义正确性仍需人工复核（needs_human）。')


def main():
    parser = argparse.ArgumentParser(description='EpiBench 金标准自动回归评测')
    parser.add_argument('--root', default='.', help='项目根目录（默认当前目录）')
    parser.add_argument('--tasks', default=None, help='兼容旧参数：任务目录（以 --root 为准）')
    parser.add_argument('--kb-root', default=None, help='兼容旧参数：知识库根（以 --root 为准）')
    parser.add_argument('--json', default=None, help='输出 JSON 报告到指定路径')
    parser.add_argument('--verbose', action='store_true', help='显示逐任务要点与问题明细')
    args = parser.parse_args()

    root = os.path.abspath(args.root)
    tasks = load_tasks(root)
    if not tasks:
        print(f'[ERROR] 未找到金标准任务: {root}/benchmarks/tasks/EB-*.json')
        sys.exit(1)

    cards = load_cards(root)
    anchor_text = load_anchor_text(root)
    anchor_ids, _ = load_anchor_ids(root)

    results = [evaluate_task(t, cards, anchor_text, anchor_ids, args.verbose) for t in tasks]
    metrics = summarize(results)
    print_report(results, metrics, args.verbose)

    if args.json:
        out = args.json if os.path.isabs(args.json) else os.path.join(root, args.json)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        report = {
            'generated': datetime.now().isoformat(timespec='seconds'),
            'root': root,
            'metrics': metrics,
            'gates': GATES,
            'results': results,
            'disclaimer': '要点覆盖为关键词近似；语义正确性需人工复核。',
        }
        with open(out, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f'\nJSON 报告已写入: {out}')

    gate_failed = any(
        (metrics[k] < v if k != 'forbidden_claim_rate' else metrics[k] > v)
        for k, v in GATES.items()
    )
    sys.exit(1 if gate_failed else 0)


if __name__ == '__main__':
    main()
