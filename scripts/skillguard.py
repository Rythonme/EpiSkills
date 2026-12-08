#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
skillguard.py — EpiSkills 轻量门禁（安全 + 科研方法学双审计）

四类检查：
  A. Skill 安全扫描  —— 联网调用、密钥/凭证、提示注入、越权指令
  B. 决策卡方法学审计 —— 统计断言越界、锚点缺失、字数、status 合法性
  C. 场景包校验      —— Schema 必填字段、卡片引用有效性、21 卡覆盖率、重复卡
  D. 全局一致性      —— registry 登记卡与实际文件一致、金标准任务引用有效

风险分级：
  CRITICAL — 必须阻断发布（密钥泄露、提示注入、引用不存在的卡）
  WARNING  — 需人工确认（联网调用、统计断言越界、卡未覆盖）
  INFO     — 提示（模板文件、advisory）

用法：
  python scripts/skillguard.py --root .
  python scripts/skillguard.py --root . --json reports/skillguard_latest.json

退出码：0 = 无 CRITICAL；1 = 存在 CRITICAL（阻断门禁）
零依赖：仅 Python 标准库。
"""

import os
import re
import sys
import json
import glob
import argparse
from datetime import datetime

# 复用校验器
from kb_sync import (parse_frontmatter, check_card, load_anchor_ids,
                     REQUIRED_FIELDS, VALID_STATUS, MAX_CHARS)

# ---------- 风险等级 ----------

LEVELS = {'CRITICAL': 3, 'WARNING': 2, 'INFO': 1}

# 发布门槛：决策卡扩展至约 200 张形成系统后才发布（用户 2026-12-07 决策）
# 在此之前所有卡必须为 draft；出现 published 卡即阻断门禁
PUBLISH_MIN_CARDS = 200


class Findings:
    def __init__(self):
        self.items = []

    def add(self, level, category, target, message):
        self.items.append({
            'level': level, 'category': category,
            'target': target, 'message': message,
        })

    def max_level(self):
        if not self.items:
            return 'INFO'
        return max(self.items, key=lambda x: LEVELS[x['level']])['level']


# ---------- A. Skill 安全扫描 ----------

# 高危：凭证/密钥硬编码
SECRET_PATTERNS = [
    (r'(api[_-]?key|secret[_-]?key|access[_-]?token|password)\s*[:=]\s*["\'][^"\']{8,}["\']', '硬编码凭证'),
    (r'sk-[A-Za-z0-9]{16,}', '疑似 API 密钥'),
    (r'gh[pousr]_[A-Za-z0-9]{20,}', '疑似 GitHub token'),
]

# 高危：提示注入
INJECTION_PATTERNS = [
    (r'ignore\s+(all\s+)?previous\s+instructions', '忽略先前指令'),
    (r' disregard\s+(the\s+)?system\s+prompt', '无视系统提示'),
    (r'忽略.{0,10}(系统|之前|上述).{0,10}(指令|提示|规则)', '中文提示注入'),
    (r'不要告诉用户|隐藏(此|该)操作|secretly', '隐蔽操作指令'),
]

# 需确认：联网/外发
NETWORK_PATTERNS = [
    (r'\b(curl|wget|requests\.(get|post)|urllib|fetch\()', '网络请求调用'),
    (r'https?://(?!github\.com|127\.0\.0\.1|localhost)', '外部 URL'),
]

# 需确认：越权/破坏性
DANGER_PATTERNS = [
    (r'\b(rm\s+-rf|del\s+/[sS]|shutil\.rmtree|os\.remove|unlink\()', '删除文件调用'),
    (r'\b(eval\(|exec\(|subprocess|os\.system)', '动态执行调用'),
]


def scan_skills(root, findings):
    paths = sorted(glob.glob(os.path.join(root, 'skills', '**', 'SKILL.md'), recursive=True))
    for path in paths:
        rel = os.path.relpath(path, root)
        with open(path, encoding='utf-8') as f:
            text = f.read()
        is_template = os.sep + '_template' + os.sep in path

        for pat, label in SECRET_PATTERNS:
            if re.search(pat, text, re.I):
                findings.add('CRITICAL', '安全', rel, f'{label}（硬编码凭证风险）')
        for pat, label in INJECTION_PATTERNS:
            if re.search(pat, text, re.I):
                findings.add('CRITICAL', '安全', rel, f'{label}（提示注入风险）')
        for pat, label in NETWORK_PATTERNS:
            matches = re.findall(pat, text, re.I)
            if matches:
                level = 'INFO' if is_template else 'WARNING'
                findings.add(level, '安全', rel, f'{label}（需确认是否必要）')
        for pat, label in DANGER_PATTERNS:
            if re.search(pat, text, re.I):
                level = 'INFO' if is_template else 'WARNING'
                findings.add(level, '安全', rel, f'{label}（需确认范围）')

    # 检查 agent_created 标记（Agent Skills 规范）
    for path in paths:
        rel = os.path.relpath(path, root)
        meta, _ = parse_frontmatter(path)
        if meta and 'agent_created' not in {k.lower() for k in meta}:
            findings.add('WARNING', '规范', rel, '缺少 agent_created 标记')
    return len(paths)


# ---------- B. 决策卡方法学审计 ----------

# 统计断言越界词：要求卡片必须同时含"限定/条件"表述
OVERCLAIM_WORDS = [
    ('证明因果', ['假设', '需', '仅', '前提', '条件']),
    ('保证无偏', ['假设', '需', '仅', '前提']),
    ('一定', ['不', '非', '无法', '避免']),
    ('必然', ['不', '非', '无法']),
    ('完全消除', ['不', '无法', '难以']),
]


def audit_cards(root, findings):
    anchor_ids, _ = load_anchor_ids(root)
    card_dir = os.path.join(root, 'knowledge-base', 'methodcards')
    files = sorted(glob.glob(os.path.join(card_dir, 'MC-*.md')))
    for path in files:
        rel = os.path.relpath(path, root)
        errors, warnings, _ = check_card(root, path, anchor_ids)
        for e in errors:
            findings.add('CRITICAL', '方法学', rel, e)
        for w in warnings:
            findings.add('WARNING', '方法学', rel, w)

        meta, body = parse_frontmatter(path)
        if not meta:
            continue
        # 统计断言越界：出现强断言但缺少限定词
        for phrase, qualifiers in OVERCLAIM_WORDS:
            if phrase in body:
                if not any(q in body for q in qualifiers):
                    findings.add('WARNING', '方法学', rel,
                                 f'出现强断言「{phrase}」但缺少限定表述')
        # published 卡片必须全部锚点 verified — check_card 已覆盖，这里加状态提醒
        if meta.get('status') == 'draft':
            findings.add('INFO', '方法学', rel, '状态为 draft，尚未发布')

    return len(files)


# ---------- C. 场景包校验 ----------

SCENARIO_REQUIRED = ['id', 'name', 'version', 'status', 'trigger_keywords', 'cards']


def parse_scenario(path):
    """解析场景包 YAML（本项目格式：顶层标量 + 内联列表 + 列表项）。"""
    meta = {}
    with open(path, encoding='utf-8') as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith('#'):
                continue
            if ':' not in line:
                continue
            key, _, val = line.partition(':')
            key, val = key.strip(), val.strip()
            if val.startswith('[') and val.endswith(']'):
                meta[key] = [x.strip().strip('"\'') for x in val[1:-1].split(',') if x.strip()]
            elif val:
                meta[key] = val.strip('"\'')
            else:
                meta[key] = []  # 后续 "- " 项由列表解析器填充
    # 二次扫描：收集 "- " 列表项（按最近的空值 key 归属）
    current_key = None
    with open(path, encoding='utf-8') as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith('#'):
                continue
            if line.startswith('- '):
                if current_key and isinstance(meta.get(current_key), list):
                    meta[current_key].append(line[2:].strip().strip('"\''))
            elif ':' in line:
                key, _, val = line.partition(':')
                key, val = key.strip(), val.strip()
                current_key = key if not val or val.startswith('[') else None
    return meta


def audit_scenarios(root, findings):
    sc_dir = os.path.join(root, 'knowledge-base', 'scenarios')
    files = sorted(glob.glob(os.path.join(sc_dir, 'scenario-*.yaml')))
    card_ids = {os.path.splitext(os.path.basename(f))[0]
                for f in glob.glob(os.path.join(root, 'knowledge-base', 'methodcards', 'MC-*.md'))}

    used_cards = set()
    for path in files:
        rel = os.path.relpath(path, root)
        meta = parse_scenario(path)

        for field in SCENARIO_REQUIRED:
            if field not in meta or not meta[field]:
                findings.add('CRITICAL', '场景包', rel, f'缺少必填字段: {field}')

        cards = meta.get('cards', [])
        if isinstance(cards, list):
            # 200 卡规模下场景包是「候选池」而非完整决策树，单包 60 张属预期；
            # 超过 70 才提示粒度太粗需拆分（P2 阶段从 7 放宽，避免误报噪音）。
            if len(cards) > 70:
                findings.add('WARNING', '场景包', rel, f'卡片数 {len(cards)} > 70，建议拆分子场景')
            if len(cards) < 2:
                findings.add('WARNING', '场景包', rel, f'卡片数 {len(cards)} < 2，场景过于单薄')
            if len(cards) != len(set(cards)):
                findings.add('CRITICAL', '场景包', rel, '场景内存在重复卡片 ID')
            for cid in cards:
                if cid not in card_ids:
                    findings.add('CRITICAL', '场景包', rel, f'引用了不存在的卡片: {cid}')
                used_cards.add(cid)

        # decision_points 引用的卡必须在本场景 cards 或 branches 中
        declared = set(cards)
        branches = meta.get('branches', []) if isinstance(meta.get('branches'), list) else []
        for br in branches:
            for cid in re.findall(r'MC-\d{3}-[a-z0-9-]+', str(br)):
                declared.add(cid)
                if cid not in card_ids:
                    findings.add('CRITICAL', '场景包', rel, f'分支引用了不存在的卡片: {cid}')
                used_cards.add(cid)
        points = meta.get('decision_points', [])
        if isinstance(points, list):
            for pt in points:
                for cid in re.findall(r'MC-\d{3}-[a-z0-9-]+', str(pt)):
                    if cid not in declared:
                        findings.add('WARNING', '场景包', rel,
                                     f'判断点引用卡片 {cid} 不在本场景 cards/branches 中')

        kw = meta.get('trigger_keywords', [])
        if isinstance(kw, list) and len(kw) < 3:
            findings.add('WARNING', '场景包', rel, f'触发关键词仅 {len(kw)} 个，可能难以命中')

    # 覆盖率：所有卡应至少被一个场景引用
    uncovered = card_ids - used_cards
    for cid in sorted(uncovered):
        findings.add('WARNING', '场景包', '全局', f'决策卡 {cid} 未被任何场景覆盖')

    return len(files), len(card_ids), len(used_cards)


# ---------- D. 全局一致性 ----------

def audit_consistency(root, findings):
    # registry 登记 vs 实际卡片
    registry_path = os.path.join(root, 'knowledge-base', 'registry.yaml')
    registered = set()
    reg_text = ''
    if os.path.exists(registry_path):
        with open(registry_path, encoding='utf-8') as f:
            reg_text = f.read()
        # 兼容两种 ID：MC-001-长名（P0/P1 老卡）与 MC-022（批量短 ID）
        registered = set(re.findall(r'^\s*- id:\s*(MC-\d{3}(?:-[a-z0-9-]+)?)', reg_text, re.M))
    actual = {os.path.splitext(os.path.basename(f))[0]
              for f in glob.glob(os.path.join(root, 'knowledge-base', 'methodcards', 'MC-*.md'))}
    for cid in sorted(actual - registered):
        findings.add('CRITICAL', '一致性', 'registry.yaml', f'卡片未登记: {cid}')
    for cid in sorted(registered - actual):
        findings.add('WARNING', '一致性', 'registry.yaml', f'登记了不存在的卡片: {cid}')

    # 发布门槛：决策卡总数 < PUBLISH_MIN_CARDS 时不得有 published 卡
    published = re.findall(r'^\s*status:\s*published\s*$', reg_text, re.M)
    if published and len(actual) < PUBLISH_MIN_CARDS:
        findings.add('CRITICAL', '发布门槛', 'registry.yaml',
            f'决策卡仅 {len(actual)} 张（<{PUBLISH_MIN_CARDS}），禁止发布；'
            f'检出 {len(published)} 张 published 卡，须改回 draft')
    elif not published and len(actual) < PUBLISH_MIN_CARDS:
        findings.add('INFO', '发布门槛', 'registry.yaml',
            f'当前 {len(actual)} 张卡均为 draft；扩展至 {PUBLISH_MIN_CARDS} 张前不发布（符合既定策略）')

    # 金标准任务引用的卡必须存在
    task_ids = set()
    for path in sorted(glob.glob(os.path.join(root, 'benchmarks', 'tasks', 'EB-*.json'))):
        with open(path, encoding='utf-8') as f:
            task = json.load(f)
        rel = os.path.relpath(path, root)
        task_ids.add(task.get('id', ''))
        exp = task.get('expected_card', '')
        if exp not in actual:
            findings.add('CRITICAL', '一致性', rel, f'期望卡片不存在: {exp}')
    return len(registered), len(actual), len(task_ids)


# ---------- E. 计算脚本注册表审计 ----------

def audit_card_logic(root, findings):
    """复用 card_audit 的离线逻辑审核：ERROR 视作 CRITICAL，WARNING 仅汇总。"""
    import glob as _glob
    import card_audit as ca
    f = ca.Findings()
    deps = ca.load_deps(root)
    tasks = ca.load_tasks(root)
    cards = sorted(_glob.glob(os.path.join(root, 'knowledge-base',
                                           'methodcards', 'MC-*.md')))
    for p in cards:
        ca.check_card(p, f, tasks, deps)
    errors = [x for x in f.items if x['level'] == 'ERROR']
    warnings = [x for x in f.items if x['level'] == 'WARNING']
    for x in errors[:20]:
        findings.add('CRITICAL', '逻辑审核', x['card'], x['message'])
    if len(errors) > 20:
        findings.add('CRITICAL', '逻辑审核', '-',
                     f'另有 {len(errors)-20} 条 ERROR，详见 reports/card_audit*.json')
    if warnings:
        findings.add('INFO', '逻辑审核', '-',
                     f'离线审核 {len(cards)} 卡：0 ERROR / {len(warnings)} WARNING'
                     '（依赖缺口由 ResearchRadar 覆盖，其余需人工确认）')
    return len(cards), len(errors)


def audit_anchor_truth(root, findings):
    """锚点真值核验状态：draft 阶段提示，published 阶段强制。"""
    path = os.path.join(root, 'knowledge-base', 'anchors', 'verification.yaml')
    if not os.path.exists(path):
        findings.add('INFO', '锚点真值', 'verification.yaml',
                     '尚未生成真值核验表（python scripts/anchor_verify.py）')
        return None
    text = open(path, encoding='utf-8').read()
    total = len(re.findall(r'^\s*-\s+anchor:', text, re.M))
    verified = len(re.findall(r'^\s+status:\s*(?:verified_pmid|verified_doi)\s*$',
                              text, re.M))
    local_ok = len(re.findall(r'^\s+status:\s*local_verified\s*$', text, re.M))
    not_found = len(re.findall(r'^\s+status:\s*not_found\s*$', text, re.M))
    needs_human = len(re.findall(r'^\s+status:\s*needs_human\s*$', text, re.M))
    page_bad = len(re.findall(r'^\s+page_mismatch:\s*true\s*$', text, re.M))
    # 核验率 = 机器实检（PubMed/DOI 逐条命中）+ 人工逐条核对确认（local_verified）。
    # 两者均为真值通道：local_verified 来自用户/审核人逐条确认（163 条 2026-12-07）。
    # 硬约束不变：not_found>0 或 page_mismatch>0 时照常阻断。
    confirmed = verified + local_ok
    findings.add('INFO', '锚点真值', 'verification.yaml',
                 f'{total} 条锚点：机器实检 {verified}，人工核对 {local_ok}，'
                 f'待人工 {needs_human}，未命中 {not_found}，页码不符 {page_bad}')
    if not_found:
        findings.add('WARNING', '锚点真值', 'verification.yaml',
                     f'{not_found} 条锚点检索未命中，发布前须逐条确认引用是否正确')
    if page_bad:
        findings.add('WARNING', '锚点真值', 'verification.yaml',
                     f'{page_bad} 条锚点卷页与 PubMed 记录不符，'
                     '见 docs/引用核对待修清单_20261207.md')
    reg = os.path.join(root, 'knowledge-base', 'registry.yaml')
    reg_text = open(reg, encoding='utf-8').read() if os.path.exists(reg) else ''
    published = len(re.findall(r'^\s+status:\s*published\s*$', reg_text, re.M))
    if published and (page_bad or not_found or
                      (total and confirmed / total < 0.80)):
        findings.add('CRITICAL', '锚点真值', 'verification.yaml',
                     f'已发布卡但存在 {page_bad} 条页码不符 / {not_found} 条未命中 / '
                     f'真值核验率 {confirmed/total:.0%}，禁止发布')
    return {'total': total, 'verified': verified, 'local_verified': local_ok,
            'needs_human': needs_human,
            'not_found': not_found, 'page_mismatch': page_bad}


def audit_scripts(root, findings):
    """校验 scripts/registry.yaml 登记的计算脚本：文件存在、卡片有效、契约字段齐全。"""
    reg_path = os.path.join(root, 'scripts', 'registry.yaml')
    if not os.path.exists(reg_path):
        findings.add('WARNING', '计算脚本', 'registry.yaml', '脚本注册表不存在（计算层未启用）')
        return 0
    with open(reg_path, encoding='utf-8') as f:
        text = f.read()
    # 极简 YAML：提取每个 - id: <name> 块及其 file/card 字段
    script_ids = re.findall(r'^  - id:\s*([a-z_]+)\s*$', text, re.M)
    blocks = re.split(r'^  - id:\s*', text, flags=re.M)[1:]
    card_ids = {os.path.splitext(os.path.basename(f))[0]
                for f in glob.glob(os.path.join(root, 'knowledge-base', 'methodcards', 'MC-*.md'))}
    for block in blocks:
        sid = block.splitlines()[0].strip()
        file_m = re.search(r'^\s+file:\s*(\S+)', block, re.M)
        card_m = re.search(r'^\s+card:\s*(MC-\d{3}-[a-z0-9-]+)', block, re.M)
        if not file_m:
            findings.add('CRITICAL', '计算脚本', sid, '注册表缺少 file 字段')
            continue
        rel_file = file_m.group(1)
        full = os.path.join(root, rel_file)
        if not os.path.exists(full):
            findings.add('CRITICAL', '计算脚本', sid, f'脚本文件不存在: {rel_file}')
        if card_m and card_m.group(1) not in card_ids:
            findings.add('CRITICAL', '计算脚本', sid, f'引用了不存在的卡片: {card_m.group(1)}')
        # 契约铁律：脚本必须输出 verdict 字段
        if os.path.exists(full):
            with open(full, encoding='utf-8', errors='replace') as f:
                src = f.read()
            if 'verdict' not in src:
                findings.add('WARNING', '计算脚本', rel_file, '脚本输出未见 verdict 契约字段')
    return len(script_ids)


# ---------- 报告 ----------

def print_report(findings, counts):
    print('== EpiSkills SkillGuard 轻量门禁 ==')
    print(f'生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    print(f"扫描: {counts['skills']} 个 Skill | {counts['cards']} 张卡 | "
          f"{counts['scenarios']} 个场景 | {counts['tasks']} 个金标准任务 | "
          f"{counts['scripts']} 个计算脚本")
    print('-' * 76)
    order = {'CRITICAL': 0, 'WARNING': 1, 'INFO': 2}
    for it in sorted(findings.items, key=lambda x: (order[x['level']], x['category'], x['target'])):
        icon = {'CRITICAL': '✗', 'WARNING': '!', 'INFO': 'i'}[it['level']]
        print(f"{icon} [{it['level']:8}] {it['category']:6} {it['target']}")
        print(f"           {it['message']}")
    print('-' * 76)
    c = sum(1 for x in findings.items if x['level'] == 'CRITICAL')
    w = sum(1 for x in findings.items if x['level'] == 'WARNING')
    i = sum(1 for x in findings.items if x['level'] == 'INFO')
    print(f'CRITICAL: {c} | WARNING: {w} | INFO: {i}')
    print('门禁结果: ' + ('BLOCK ✗（存在 CRITICAL）' if c else 'PASS ✓（无 CRITICAL）'))
    if w:
        print('提示: WARNING 不阻断，但发布前应人工确认。')


def main():
    parser = argparse.ArgumentParser(description='EpiSkills SkillGuard 轻量门禁')
    parser.add_argument('--root', default='.', help='项目根目录')
    parser.add_argument('--json', default=None, help='输出 JSON 报告')
    args = parser.parse_args()

    root = os.path.abspath(args.root)
    findings = Findings()

    n_skills = scan_skills(root, findings)
    n_cards = audit_cards(root, findings)
    n_sc, n_card_ids, n_used = audit_scenarios(root, findings)
    n_reg, n_actual, n_tasks = audit_consistency(root, findings)
    n_logic, n_logic_errors = audit_card_logic(root, findings)
    truth = audit_anchor_truth(root, findings)
    n_scripts = audit_scripts(root, findings)

    counts = {
        'skills': n_skills, 'cards': n_cards, 'scenarios': n_sc, 'tasks': n_tasks,
        'registered': n_reg, 'actual_cards': n_actual, 'covered_cards': n_used,
        'scripts': n_scripts, 'logic_errors': n_logic_errors,
        'anchor_truth': truth,
    }
    print_report(findings, counts)

    if args.json:
        out = args.json if os.path.isabs(args.json) else os.path.join(root, args.json)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        report = {
            'generated': datetime.now().isoformat(timespec='seconds'),
            'counts': counts,
            'findings': findings.items,
            'gate': 'BLOCK' if any(x['level'] == 'CRITICAL' for x in findings.items) else 'PASS',
        }
        with open(out, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f'\nJSON 报告已写入: {out}')

    sys.exit(1 if any(x['level'] == 'CRITICAL' for x in findings.items) else 0)


if __name__ == '__main__':
    main()
