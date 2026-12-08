#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kb_sync.py — EpiSkills 知识库校验与索引工具

职责：
  1. 校验所有决策卡的 Schema 合规性（九字段、字数上限、状态合法）
  2. 校验决策卡锚点能否在 anchors.yaml 中解析
  3. 计算每张卡的 checksum（源文件事实源）
  4. 输出版本清单（--manifest）或仅校验（--check）

零依赖：仅用 Python 标准库。yaml 用极简解析，避免引入 PyYAML。
用法：
  python scripts/kb_sync.py --root . --check
  python scripts/kb_sync.py --root . --manifest
"""

import os
import re
import sys
import json
import hashlib
import argparse
from datetime import datetime

# ---------- 极简 YAML 解析（够用即可，避免外部依赖） ----------

def parse_simple_yaml(text):
    """解析本项目中出现的简单 YAML：标量、列表、简单嵌套映射。"""
    result = {}
    stack = [(-1, result)]
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith('#'):
            continue
        indent = len(raw) - len(raw.lstrip(' '))
        line = raw.strip()
        if ':' not in line:
            continue
        key, _, val = line.partition(':')
        key = key.strip()
        val = val.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1] if stack else result
        if val == '':
            child = {}
            parent[key] = child
            stack.append((indent, child))
        elif val.startswith('- '):
            parent.setdefault(key, [])
            parent[key].append(val[2:].strip().strip('"\''))
        else:
            parent[key] = val.strip('"\'')
    return result


def parse_frontmatter(path):
    """读取 Markdown 的 YAML frontmatter 与正文。"""
    with open(path, encoding='utf-8') as f:
        content = f.read()
    if not content.startswith('---'):
        return None, content
    parts = content.split('---', 2)
    if len(parts) < 3:
        return None, content
    meta = parse_simple_yaml(parts[1])
    body = parts[2]
    return meta, body


# ---------- 校验逻辑 ----------

REQUIRED_FIELDS = [
    'id', 'name', 'domain', 'version', 'effective_from', 'status'
]
VALID_STATUS = {'draft', 'review', 'published', 'deprecated'}
VALID_DOMAINS = {
    'design_causal', 'data_measurement', 'statistics_modeling',
    'evidence_synthesis', 'reporting_repro'
}
MAX_CHARS = 800
MIN_CHARS = 150


def strip_markdown(body):
    """粗略去除 Markdown 标记，用于字数统计。"""
    text = re.sub(r'[#|>`*_\[\]()]', '', body)
    text = re.sub(r'\s+', '', text)
    return text


def extract_anchor_ids(body):
    """从决策卡正文提取锚点 identifier（反引号中的 owner/repo 或 PMID/DOI）。"""
    ids = set()
    for m in re.finditer(r'`([^`]+)`', body):
        token = m.group(1)
        is_path = re.search(r'\.(md|yaml|yml|py|R|json|html|csv)$', token, re.I)
        if '/' in token and not token.startswith('http') and not is_path:
            ids.add(token)
    return ids


def load_anchor_ids(root):
    """读取 anchors.yaml 中所有锚点 id。"""
    path = os.path.join(root, 'knowledge-base', 'anchors', 'anchors.yaml')
    if not os.path.exists(path):
        return set(), False
    with open(path, encoding='utf-8') as f:
        text = f.read()
    ids = set(re.findall(r'^\s*- id:\s*([^\s#]+)', text, re.M))
    return ids, True


def checksum(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def check_card(root, path, anchor_ids):
    """校验单张决策卡，返回 (errors, warnings, summary)。"""
    errors, warnings = [], []
    meta, body = parse_frontmatter(path)
    if meta is None:
        return ['缺少 YAML frontmatter'], [], None

    for field in REQUIRED_FIELDS:
        if field not in meta:
            errors.append(f'缺少必填字段: {field}')

    status = meta.get('status', '')
    if status and status not in VALID_STATUS:
        errors.append(f'非法 status: {status}')

    domain = meta.get('domain', '')
    if domain and domain not in VALID_DOMAINS:
        warnings.append(f'未知 domain: {domain}')

    chars = len(strip_markdown(body))
    if chars > MAX_CHARS:
        errors.append(f'字数超限: {chars} > {MAX_CHARS}')
    elif chars < MIN_CHARS:
        warnings.append(f'字数偏少: {chars} < {MIN_CHARS}')

    card_anchors = extract_anchor_ids(body)
    unresolved = [a for a in card_anchors if a not in anchor_ids and not a.startswith(('PMID', 'DOI'))]
    for a in unresolved:
        warnings.append(f'锚点未在 anchors.yaml 中解析: {a}')

    # 检查 unverified 标记
    unverified = len(re.findall(r'verified:\s*false', body))
    if unverified and status == 'published':
        errors.append(f'published 卡片含 {unverified} 个 unverified 锚点')

    summary = {
        'id': meta.get('id', os.path.basename(path)),
        'version': meta.get('version', '?'),
        'status': status,
        'chars': chars,
        'checksum': checksum(path),
        'anchors': sorted(card_anchors),
        'unresolved': unresolved,
    }
    return errors, warnings, summary


# ---------- 主流程 ----------

def main():
    parser = argparse.ArgumentParser(description='EpiSkills 知识库校验与索引')
    parser.add_argument('--root', default='.', help='项目根目录')
    parser.add_argument('--check', action='store_true', help='仅校验，输出问题清单')
    parser.add_argument('--manifest', action='store_true', help='输出版本清单 JSON')
    args = parser.parse_args()

    root = os.path.abspath(args.root)
    card_dir = os.path.join(root, 'knowledge-base', 'methodcards')
    if not os.path.isdir(card_dir):
        print(f'[ERROR] 决策卡目录不存在: {card_dir}')
        sys.exit(1)

    anchor_ids, anchors_ok = load_anchor_ids(root)
    if not anchors_ok:
        print('[WARN] anchors.yaml 不存在，锚点校验跳过')

    cards = sorted(
        f for f in os.listdir(card_dir)
        if f.endswith('.md') and not f.startswith('_')
    )
    print(f'== EpiSkills KB 校验 ==')
    print(f'根目录: {root}')
    print(f'决策卡数: {len(cards)}')
    print(f'锚点数: {len(anchor_ids)}')
    print('-' * 50)

    all_errors, all_warnings, summaries = [], [], []
    for name in cards:
        path = os.path.join(card_dir, name)
        errors, warnings, summary = check_card(root, path, anchor_ids)
        all_errors.extend([f'[{name}] {e}' for e in errors])
        all_warnings.extend([f'[{name}] {w}' for w in warnings])
        if summary:
            summaries.append(summary)
            flag = 'OK' if not errors else 'FAIL'
            print(f'{flag:4} {summary["id"]:45} v{summary["version"]:8} '
                  f'{summary["status"]:10} {summary["chars"]:4}字 '
                  f'sha:{summary["checksum"]}')

    print('-' * 50)
    print(f'错误: {len(all_errors)} | 警告: {len(all_warnings)}')
    for e in all_errors:
        print(f'  [ERROR] {e}')
    for w in all_warnings:
        print(f'  [WARN]  {w}')

    if args.manifest:
        manifest = {
            'generated': datetime.now().isoformat(timespec='seconds'),
            'snapshot': '2026-11-30',
            'card_count': len(summaries),
            'cards': summaries,
        }
        print('\n== MANIFEST ==')
        print(json.dumps(manifest, ensure_ascii=False, indent=2))

    sys.exit(1 if all_errors else 0)


if __name__ == '__main__':
    main()
