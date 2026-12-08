#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""update_dependencies.py — 从决策卡锚点补全 registry 依赖矩阵

解决发布差距 #4：179 张新卡 dependencies 为空，ResearchRadar 只覆盖 15 个老包。
本脚本：
  1. 从每张卡"权威锚点"段提取反引号 token
  2. 把函数名规范化为包名（svydesign -> survey, coxph -> survival ...）
  3. 过滤本地工具与占位符（repropack / ResearchRadar / NA）
  4. 按卡 ID 写回 registry.yaml（保留已有人工依赖，不覆盖）
  5. 统计包的本机安装状态，未安装的输出到 reports/deps_gap.json

零第三方依赖，幂等可重复运行。
"""
import os
import re
import sys
import json
import glob
import subprocess
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, 'knowledge-base', 'registry.yaml')
CARD_DIR = os.path.join(ROOT, 'knowledge-base', 'methodcards')

# 锚点中出现的是函数名 -> 规范包名
FUNC_TO_PKG = {
    'svydesign': 'survey', 'svyglm': 'survey', 'deff': 'survey',
    'coxph': 'survival', 'survival::cox.zph': 'survival',
    'rms::rcs': 'rms', 'mgcv::gam': 'mgcv',
}
# 非 R 包依赖（本地工具/占位符）
EXCLUDE = {'repropack', 'ResearchRadar', 'NA', 'scripts/tte_audit.R',
           'scripts/repropack.py', 'scripts/researchradar.py'}


def card_packages(path):
    text = open(path, encoding='utf-8').read()
    m = re.search(r'## 权威锚点\s*\n(.*?)(?=\n---|\Z)', text, re.S)
    if not m:
        return []
    pkgs = []
    for tok in re.findall(r'`([^`]+)`', m.group(1)):
        tok = tok.strip()
        if tok in EXCLUDE:
            continue
        if '/' in tok or tok.endswith(('.R', '.py')):
            continue
        pkg = FUNC_TO_PKG.get(tok, tok)
        if re.fullmatch(r'[A-Za-z][A-Za-z0-9.]{1,40}', pkg):
            pkgs.append(pkg)
    return sorted(set(pkgs))


def installed_versions(pkgs):
    if not pkgs:
        return {}
    rscript = 'D:/R/bin/x64/Rscript.exe'
    if not os.path.exists(rscript):
        return {}
    codes = ';'.join(
        f'cat("{p}",if(requireNamespace("{p}",quietly=TRUE))'
        f'as.character(packageVersion("{p}")) else "MISSING","\\n")'
        for p in sorted(pkgs))
    try:
        out = subprocess.run([rscript, '-e', codes], capture_output=True,
                             text=True, timeout=90, encoding='utf-8',
                             errors='replace')
        result = {}
        for line in (out.stdout or '').splitlines():
            parts = line.strip().split()
            if len(parts) == 2:
                result[parts[0]] = parts[1]
        return result
    except Exception:
        return {}


def split_blocks(text):
    """按 registry cards 的 '  - id:' 切成块，保留原文本。"""
    positions = [m.start() for m in re.finditer(r'^  - id:\s*\S+', text, re.M)]
    if not positions:
        return text, []
    head = text[:positions[0]]
    blocks = []
    for i, start in enumerate(positions):
        end = positions[i + 1] if i + 1 < len(positions) else len(text)
        blocks.append(text[start:end])
    return head, blocks


def update_block(block, pkgs, versions):
    m = re.match(r'^  - id:\s*(\S+)', block)
    if not m:
        return block, False
    cid = m.group(1)
    short = re.match(r'(MC-\d+)', cid).group(1)
    if not pkgs:
        return block, False
    existing = set(re.findall(r'^\s+- package:\s*(\S+)', block, re.M))
    new = [p for p in pkgs if p not in existing]
    if not new:
        return block, False
    dep_lines = []
    for p in new:
        v = versions.get(p, '')
        if not v or v == 'MISSING':
            dep_lines.append(f'      - package: {p}')
            dep_lines.append('        min_version: "UNKNOWN"')
        else:
            dep_lines.append(f'      - package: {p}')
            dep_lines.append(f'        min_version: "{v}"')
        dep_lines.append('        functions: []')
    addition = '    dependencies:\n' + '\n'.join(dep_lines) + '\n'

    # 有 dependencies 段（多行或 []）-> 追加；没有 -> 插到块末
    dm = re.search(r'^    dependencies:\s*(?:\[\s*\])?\s*(?:\n(?:^\s{6,}.+\n?)*)?',
                   block, re.M)
    if dm:
        seg = dm.group(0)
        if '[]' in seg.split('\n', 1)[0]:
            replacement = addition
        else:
            replacement = seg.rstrip('\n') + '\n' + '\n'.join(dep_lines) + '\n'
        return block[:dm.start()] + replacement + block[dm.end():], True
    return block.rstrip('\n') + '\n' + addition, True


def main():
    cards = {}
    for p in sorted(glob.glob(os.path.join(CARD_DIR, 'MC-*.md'))):
        cid = re.match(r'(MC-\d+)', os.path.basename(p)).group(1)
        cards[cid] = card_packages(p)

    all_pkgs = sorted({p for ps in cards.values() for p in ps})
    versions = installed_versions(all_pkgs)

    text = open(REG, encoding='utf-8').read()
    head, blocks = split_blocks(text)
    changed = 0
    new_blocks = []
    for b in blocks:
        m = re.match(r'^  - id:\s*(MC-\d+)', b)
        pkgs = cards.get(m.group(1), []) if m else []
        b2, did = update_block(b, pkgs, versions)
        changed += did
        new_blocks.append(b2)
    open(REG, 'w', encoding='utf-8').write(head + ''.join(new_blocks))

    missing = sorted(p for p in all_pkgs
                     if not versions.get(p) or versions[p] == 'MISSING')
    report = {
        'cards_with_declared_deps': sum(1 for v in cards.values() if v),
        'cards_modified': changed,
        'packages_referenced': all_pkgs,
        'installed': versions,
        'missing_packages': missing,
    }
    os.makedirs(os.path.join(ROOT, 'reports'), exist_ok=True)
    json.dump(report, open(os.path.join(ROOT, 'reports', 'deps_gap.json'), 'w',
                           encoding='utf-8'), ensure_ascii=False, indent=2)
    print(f'cards_with_declared_deps={report["cards_with_declared_deps"]} '
          f'cards_modified={changed} packages={len(all_pkgs)} '
          f'missing={len(missing)}')
    if missing:
        print('MISSING:', ', '.join(missing))


if __name__ == '__main__':
    main()
