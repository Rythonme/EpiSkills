#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""anchor_utils.py — 决策卡锚点解析公共模块

问题背景：紧凑规格用分号分隔锚点，但文献引用的"卷:页"也含分号
（如 Greenland S. Am J Epidemiol. 2000;151:29-36），导致一条文献
被拆成两条，第二条只剩下页码。本模块提供统一的智能合并解析。

所有解析函数零依赖，供 generate_cards.py / card_audit.py /
anchor_verify.py / kb_sync.py 共用，避免各脚本规则不一致。
"""
import re

# 孤立卷页片段：151:29-36 / 21:C1-C22 / 339:b2535
# 卷(期):页 形态的「被分号切断的残片」——卷号后可带 (期号)，后面跟冒号，
# 允许携带 " —— 说明" 尾注；用于 split_anchors 把残片合并回前一条文献。
PAGE_ONLY = re.compile(r'^\s*\d{1,4}(?:\(\d{1,3}\))?:')
# 完整卷页片段：Greenland S. Am J Epidemiol. 2000;151:29-36
WITH_VOLUME = re.compile(r';\s*\d{1,4}:[\w\-]+\s*$')

# PubMed 可检索的期刊名/标准缩写（含常见别名 → PubMed 标准名）
JOURNALS = {
    'Am J Epidemiol': 'Am J Epidemiol',
    'Ann Intern Med': 'Ann Intern Med',
    'BMJ': 'BMJ',
    'JAMA': 'JAMA',
    'Lancet': 'Lancet',
    'Epidemiology': 'Epidemiology',
    'Int J Epidemiol': 'Int J Epidemiol',
    'J Clin Epidemiol': 'J Clin Epidemiol',
    'Biometrics': 'Biometrics',
    'Biostatistics': 'Biostatistics',
    'Stat Med': 'Stat Med',
    'J Am Stat Assoc': 'J Am Stat Assoc',
    'Econometrics J': 'J Econom',
    'J Mach Learn Res': 'J Mach Learn Res',
    # 2026-12-07 扩展：原被误判 needs_human/book 的真实期刊
    'AER': 'Am Econ Rev',
    'QJE': 'Q J Econ',
    'Econometrica': 'Econometrica',
    'J R Stat Soc B': 'J R Stat Soc B',
    'PLoS Med': 'PLoS Med',
    'Multivar Behav Res': 'Multivariate Behav Res',
    'Am Stat': 'Am Stat',
    'MMWR': 'MMWR Recomm Rep',
    'Stat Sci': 'Stat Sci',
    'Ann Stat': 'Ann Stat',
    'Biometrika': 'Biometrika',
    'Eur J Epidemiol': 'Eur J Epidemiol',
    'Prev Med': 'Prev Med',
    'Soc Sci Med': 'Soc Sci Med',
    'Health Aff': 'Health Aff',
    'J Health Econ': 'J Health Econ',
}
JOURNAL_RE = re.compile(
    r'\b(' + '|'.join(re.escape(k) for k in sorted(JOURNALS, key=len, reverse=True)) + r')\b'
)
_YEAR_RE = re.compile(r'\b((?:19|20)\d{2})\b')
_VOLPAGE_RE = re.compile(r';\s*\d{1,4}\s*(?:\(\d+\))?\s*:\s*[\w\-]+')


def journal_hit(text):
    """返回锚点中出现的期刊标准名，未识别返回 None。"""
    m = JOURNAL_RE.search(text or '')
    return JOURNALS[m.group(1)] if m else None


def split_anchors(raw):
    """按分号切分锚点，并把被切断的卷页片段合并回前一条文献。

    >>> split_anchors('A. Am J Epidemiol. 2000;151:29-36;`survey` R 包')
    ['A. Am J Epidemiol. 2000;151:29-36', '`survey` R 包']
    """
    parts = [x.strip() for x in (raw or '').split(';') if x.strip()]
    merged = []
    for p in parts:
        if PAGE_ONLY.match(p) and merged:
            merged[-1] = merged[-1] + ';' + p
        else:
            merged.append(p)
    return merged


def anchor_kind(a):
    """返回锚点类型：r_package / tool / book / guideline / journal / other。"""
    s = a.strip()
    if '`' in s:
        inner = re.search(r'`([^`]+)`', s)
        if inner:
            tok = inner.group(1)
            if tok.upper() in ('NA', 'N/A', ''):
                return 'other'  # 占位符："无专用 R 包"
            if tok.endswith('.R') or tok.endswith('.py') or '/' in tok:
                return 'tool'
            return 'r_package'
    # 期刊优先：带年份+卷页且命中已知期刊时，不能被书名关键词（如
    # "econometrics"）误判为 book —— 2026-12-07 修复 9 条类型误判
    if _YEAR_RE.search(s) and _VOLPAGE_RE.search(s) and journal_hit(s):
        return 'journal'
    low = s.lower()
    if any(k in low for k in (
            'handbook', 'introduction', 'statistical analysis',
            'elements of statistical', 'linear models with r',
            'causal inference: what if', 'methodology',
            'textbook', 'monograph', 'multiple regression',
            'spatial econometrics', 'model selection and',
            'statistical models based', 'regression analysis',
            'counting processes', 'bootstrap methods',
            'meta-analysis', 'practical meta', 'design and analysis',
            'econometrics', 'an introduction to', 'analysis of',
            'methods for', 'principles of', 'statistical methods')):
        return 'book'
    if any(k in s for k in ('PRISMA', 'GRADE', 'ICH E9', 'CONSORT', 'STROBE',
                           'Cochrane', 'NICE TSD', 'AMSTAR', 'ROBINS')):
        return 'guideline'
    if _YEAR_RE.search(s) and journal_hit(s):
        return 'journal'
    return 'other'


def journal_query(a):
    """从期刊文献锚点构造 PubMed 检索式。返回 (term, meta) 或 None。"""
    if anchor_kind(a) != 'journal':
        return None
    m_author = re.match(r'^\s*([^.]+?)\.', a)
    m_year = _YEAR_RE.search(a)
    journal = journal_hit(a)
    if not (m_author and m_year and journal):
        return None
    author = m_author.group(1).split(',')[0].strip().rstrip(' et al')
    if not author:
        return None
    term = (f'{author}[Author] AND "{journal}"[Journal] '
            f'AND {m_year.group(1)}[Year]')
    m_vol = re.search(r';\s*(\d{1,4}):', a)
    if m_vol:
        term += f' AND {m_vol.group(1)}[Volume]'
    return term, {
        'author': author,
        'journal': journal,
        'year': m_year.group(1),
        'volume': m_vol.group(1) if m_vol else '',
    }


def crossref_query(a):
    """从任意文献锚点构造 Crossref 书目检索串。"""
    return re.sub(r'\s+', ' ', a.replace('`', '')).strip()
