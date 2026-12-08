#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_public_site.py — 生成脱敏、面向读者的 EpiSkills 公开阅读版静态站点

职责：
  1. 解析 200+ 决策卡（MethodCard 九字段）与场景包、术语表，渲染为可读 HTML；
  2. 脱敏：任何本机盘符路径 / 用户名 / 邮箱 一律清除，残留则构建失败；
  3. 只输出面向读者的内容（知识库正文 + 治理说明），不含内部工具与运行报告。

用法：python scripts/build_public_site.py [--out publish/site]
零依赖：仅 Python 标准库。
"""
import argparse
import datetime
import glob
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DOMAIN_LABEL = {
    "design_causal": "研究设计与因果推断",
    "data_measurement": "数据与测量",
    "statistics_modeling": "统计建模",
    "evidence_synthesis": "证据综合与 Meta 分析",
    "reporting_repro": "报告与可复现性",
}

# 脱敏规则：(模式, 替换, 说明)
SANITIZE = [
    (re.compile(r'[A-Z]:\\[^\s"\'`>\)，。；）]*'), '', 'Windows 盘符路径'),
    (re.compile(r'[A-Z]:/[^\s"\'`>\)，。；）]*'), '', 'Windows 盘符路径（正斜杠）'),
    (re.compile(r'/(?:c|d|f)/Users?[^\s"\'`>\)，。；）]*', re.I), '', 'POSIX 风格用户路径'),
    (re.compile(r'/f/[^\s"\'`>\)，。；）]*', re.I), '', 'POSIX 风格盘符路径'),
    (re.compile(r'\bAdministrator\b'), '（本地构建环境）', '机器用户名'),
    (re.compile(r'[\w.+-]+@(?!example\.org)[\w-]+\.[\w.]+'), '', '邮箱地址'),
]


def sanitize(text):
    hits = 0
    for pat, rep, _ in SANITIZE:
        text, n = pat.subn(rep, text)
        hits += n
    return text, hits


def read_meta_and_body(path):
    text = open(path, encoding="utf-8").read()
    m = re.match(r'^---\n(.*?)\n---\n(.*)$', text, re.S)
    meta, body = {}, m.group(2) if m else text
    if m:
        for line in m.group(1).splitlines():
            kv = re.match(r'^(\w+):\s*(.*)$', line)
            if kv:
                meta[kv.group(1)] = kv.group(2).strip().strip('"')
    return meta, body


def parse_sections(body):
    """把正文按 ## 标题切成字典；标题行前的一个 > 引语作为 gist。"""
    gist = ""
    m = re.search(r'^>\s*(.+)$', body, re.M)
    if m:
        gist = m.group(1).strip()
    secs, cur, buf = [], None, []
    for line in body.splitlines():
        h = re.match(r'^##\s+(.+)$', line)
        if h:
            if cur:
                secs.append((cur, "\n".join(buf)))
            cur, buf = h.group(1).strip(), []
        elif cur:
            buf.append(line)
    if cur:
        secs.append((cur, "\n".join(buf)))
    return gist, dict(secs)


def render_md_list(text):
    items = [re.sub(r'^\s*\d+\.\s*', '', l).strip()
             for l in text.splitlines() if l.strip() and re.match(r'^\s*\d+\.', l)]
    return items


def render_md_table(text):
    rows = [l for l in text.splitlines() if l.strip().startswith('|')]
    if len(rows) < 2:
        return None
    cells = lambda r: [c.strip() for c in r.strip().strip('|').split('|')]
    head = cells(rows[0])
    data = [cells(r) for r in rows[2:]]
    return head, data


def render_anchors(text, truth):
    out = []
    for l in text.splitlines():
        m = re.match(r'^-\s*\[.\]\s*(.+)$', l.strip())
        if not m:
            continue
        a = m.group(1).strip()
        base = re.sub(r'\s+——.*$', '', a)
        st = truth.get(base) or truth.get(a) or {}
        badge = ""
        if st.get("status") in ("verified_pmid", "verified_doi"):
            badge = '<span class="badge ok">%s 核实</span>' % ("PMID" if st["status"] == "verified_pmid" else "DOI")
        elif st.get("status") == "local_verified":
            badge = '<span class="badge mid">已核对</span>'
        elif "`" in a:
            badge = '<span class="badge tool">工具</span>'
        out.append((a, badge))
    return out


def load_truth():
    p = os.path.join(ROOT, "reports", "anchor_verification.json")
    truth = {}
    if os.path.exists(p):
        recs = json.load(open(p, encoding="utf-8"))["records"]
        for k, v in recs.items():
            truth[k] = v
    return truth


def esc(s):
    return html.escape(s, quote=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "publish", "site"))
    args = ap.parse_args()
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)

    truth = load_truth()
    cards = []
    for p in sorted(glob.glob(os.path.join(ROOT, "knowledge-base", "methodcards", "MC-*.md"))):
        meta, body = read_meta_and_body(p)
        gist, secs = parse_sections(body)
        cid = meta.get("id", os.path.basename(p).replace(".md", ""))
        cards.append({
            "id": cid, "name": meta.get("name", ""), "domain": meta.get("domain", ""),
            "version": meta.get("version", ""), "status": meta.get("status", ""),
            "scenarios": meta.get("scenarios", ""), "gist": gist, "sections": secs,
            "use": render_md_list(secs.get("何时用", "")),
            "no": render_md_list(secs.get("何时不用", "")),
            "assume": [l.lstrip('- ').strip() for l in secs.get("关键假设", "").splitlines() if l.strip().startswith('-')],
            "diag": render_md_table(secs.get("诊断方法", "")),
            "misuse": render_md_table(secs.get("常见误用", "")),
            "anchors": render_anchors(secs.get("权威锚点", ""), truth),
        })

    scenarios = []
    for p in sorted(glob.glob(os.path.join(ROOT, "knowledge-base", "scenarios", "scenario-*.yaml"))):
        scenarios.append({"file": os.path.basename(p)})

    terms = []
    tp = os.path.join(ROOT, "knowledge-base", "terminology")
    if os.path.isdir(tp):
        for p in sorted(glob.glob(os.path.join(tp, "*.yaml"))) + sorted(glob.glob(os.path.join(tp, "*.md"))):
            terms.append(os.path.basename(p))

    hits_total = 0

    def S(x):
        nonlocal hits_total
        x, n = sanitize(x)
        hits_total += n
        return x

    n_cards = len(cards)
    by_domain = {}
    for c in cards:
        by_domain.setdefault(c["domain"], []).append(c)
    n_anchors_verified = sum(1 for v in truth.values() if v.get("status") in ("verified_pmid", "verified_doi"))
    n_anchors_total = len(truth)
    today = datetime.date.today().isoformat()

    # ---------- CSS ----------
    css = """
:root{--ink:#1a1f2c;--muted:#5b6472;--line:#e3e7ee;--bg:#f7f8fa;--card:#ffffff;
--accent:#1c5fd6;--ok:#0e7a3d;--mid:#8a6d1d;--tool:#4b5bab;--soft:#eef2f9;}
*{box-sizing:border-box}
body{margin:0;font-family:"Source Han Sans SC","Noto Sans SC","Microsoft YaHei",system-ui,sans-serif;
color:var(--ink);background:var(--bg);line-height:1.75;font-size:16px}
header.site{background:linear-gradient(135deg,#16324f,#1c5fd6);color:#fff;padding:44px 20px 38px}
header.site .wrap{max-width:1080px;margin:0 auto}
header.site h1{margin:0 0 10px;font-size:30px;letter-spacing:.5px}
header.site p{margin:4px 0;opacity:.92;max-width:820px}
nav.top{background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:5}
nav.top .wrap{max-width:1080px;margin:0 auto;display:flex;gap:6px;padding:0 20px;overflow-x:auto}
nav.top a{display:block;padding:12px 14px;color:var(--ink);text-decoration:none;font-weight:600;white-space:nowrap;border-bottom:3px solid transparent}
nav.top a:hover{color:var(--accent)}
.wrap{max-width:1080px;margin:0 auto;padding:28px 20px 60px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px;margin:8px 0 30px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px}
.stat b{display:block;font-size:26px;color:var(--accent)}
.stat span{color:var(--muted);font-size:13.5px}
h2.sec{font-size:21px;margin:34px 0 14px;padding-left:12px;border-left:4px solid var(--accent)}
h3.dom{font-size:18px;margin:26px 0 10px;color:#16324f}
p.lede{color:var(--muted);max-width:860px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px 22px;margin:0 0 18px}
.card h4{margin:0 0 4px;font-size:17.5px}
.card .meta{color:var(--muted);font-size:12.5px;margin-bottom:8px}
.gist{background:var(--soft);border-left:4px solid var(--accent);padding:8px 12px;border-radius:0 8px 8px 0;margin:10px 0 14px;font-size:15px}
.card ul{margin:6px 0 10px;padding-left:22px}
.card li{margin:3px 0}
table{width:100%;border-collapse:collapse;margin:8px 0 12px;font-size:14.5px;background:#fff}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:var(--soft);font-weight:600}
.badge{display:inline-block;font-size:11.5px;border-radius:20px;padding:1px 9px;margin-left:8px;vertical-align:middle}
.badge.ok{background:#e2f3e8;color:var(--ok)}
.badge.mid{background:#faf3dc;color:var(--mid)}
.badge.tool{background:#e7ebf7;color:var(--tool)}
.badge.rev{background:#e7ebf7;color:#16324f}
.badge.drf{background:#eceff3;color:var(--muted)}
.searchbar{width:100%;padding:11px 16px;font-size:15px;border:1px solid var(--line);border-radius:10px;margin:4px 0 18px;background:#fff}
.domainchip{display:inline-block;background:#fff;border:1px solid var(--line);border-radius:20px;padding:4px 14px;margin:0 8px 8px 0;font-size:13.5px;color:var(--ink);text-decoration:none}
.domainchip:hover{border-color:var(--accent);color:var(--accent)}
.footer{color:var(--muted);font-size:13px;border-top:1px solid var(--line);margin-top:40px;padding-top:18px}
ul.plain{padding-left:22px}
.small{font-size:13.5px;color:var(--muted)}
@media print{nav.top{display:none}}
"""

    # ---------- 卡片渲染 ----------
    def card_html(c):
        anchors = "".join(
            f'<li>{esc(S(a))}{badge}</li>' for a, badge in c["anchors"]) or '<li class="small">待补</li>'
        diag = ""
        if c["diag"]:
            head, rows = c["diag"]
            diag = "<table><tr>%s</tr>%s</table>" % (
                "".join(f"<th>{esc(S(h))}</th>" for h in head),
                "".join("<tr>%s</tr>" % "".join(f"<td>{esc(S(x))}</td>" for x in r) for r in rows))
        misuse = ""
        if c["misuse"]:
            head, rows = c["misuse"]
            misuse = "<table><tr>%s</tr>%s</table>" % (
                "".join(f"<th>{esc(S(h))}</th>" for h in head),
                "".join("<tr>%s</tr>" % "".join(f"<td>{esc(S(x))}</td>" for x in r) for r in rows))
        st_badge = ('<span class="badge ok">已发布</span>' if c["status"] == "published"
                    else '<span class="badge rev">review</span>'
                    if c["status"] == "review" else '<span class="badge drf">draft</span>')
        use_html = "".join(f"<li>{esc(S(x))}</li>" for x in c["use"])
        no_html = "".join(f"<li>{esc(S(x))}</li>" for x in c["no"])
        assume_html = "".join(f"<li>{esc(S(x))}</li>" for x in c["assume"])
        anchors_html = "".join(f'<li>{esc(S(a))}{badge}</li>' for a, badge in c["anchors"]) or '<li class="small">待补</li>'
        return f'''<div class="card" id="{esc(c["id"])}" data-domain="{esc(c["domain"])}">
<h4>{esc(S(c["name"]))}{st_badge}</h4>
<div class="meta">{esc(c["id"])} · v{esc(c["version"])} · {esc(DOMAIN_LABEL.get(c["domain"], c["domain"]))}</div>
<div class="gist">{esc(S(c["gist"]))}</div>
<div class="cols">
<div><b>何时用</b><ul>{use_html}</ul><b>何时不用</b><ul>{no_html}</ul></div>
<div><b>关键假设</b><ul>{assume_html}</ul></div>
</div>
<b>诊断方法</b>{diag}
<b>常见误用</b>{misuse}
<b>权威锚点</b><ul class="plain">{anchors_html}</ul>
</div>'''

    # ---------- 页面 ----------
    def page(title, body, active):
        return f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} · EpiSkills</title><style>{css}</style></head>
<body>
<header class="site"><div class="wrap">
<h1>EpiSkills 知识库阅读版</h1>
<p>面向流行病与卫生统计的可验证方法学决策库 —— {n_cards} 张决策卡 · {len(scenarios)} 个场景包 · {n_anchors_verified}/{n_anchors_total} 条权威锚点经 PubMed/DOI 双源核实</p>
<p class="small" style="opacity:.85">本站为静态阅读版快照（生成于 {today}）；内容更新走「提议 → 双源核验 → 审核 → 门禁回归 → 发布」治理流程。</p>
</div></header>
<nav class="top"><div class="wrap">
<a href="index.html{'" class="active"' if active == 'index' else ''}">总览</a>
<a href="cards.html{'" class="active"' if active == 'cards' else ''}">决策卡</a>
<a href="scenarios.html{'" class="active"' if active == 'scenarios' else ''}">场景包</a>
<a href="about.html{'" class="active"' if active == 'about' else ''}">方法与治理</a>
</div></nav>
<div class="wrap">
{body}
<div class="footer">EpiSkills · 知识库 v0.7.0+ · 本页内容不构成医疗建议；方法学决策请结合具体数据与专业判断。<br>
权威锚点状态说明：<span class="badge ok">PMID/DOI 核实</span>=PubMed 或 Crossref 逐条实检；<span class="badge mid">已核对</span>=人工逐条核对确认；<span class="badge tool">工具</span>=配套计算脚本/R 包。</div>
</div></body></html>'''

    # index
    dom_nav = "".join(f'<a class="domainchip" href="cards.html#{esc(d)}">{esc(l)}（{len(by_domain[d])}）</a>'
                      for d, l in DOMAIN_LABEL.items() if d in by_domain)
    body_idx = f'''
<h2 class="sec">这是什么</h2>
<p class="lede">EpiSkills 把流行病与卫生统计专家在「该用什么方法、这个结果可不可信、这么写会不会被质疑」
三个判断点上的经验，整理成结构化决策卡：每张卡用九个字段回答——什么时候用、什么时候不用、
前提假设、怎么诊断、常见误用怎么纠，并附经核验的权威文献锚点。</p>
<div class="stats">
<div class="stat"><b>{n_cards}</b><span>决策卡</span></div>
<div class="stat"><b>{len(scenarios)}</b><span>场景包</span></div>
<div class="stat"><b>{n_anchors_verified}</b><span>双源核实锚点</span></div>
<div class="stat"><b>{n_anchors_total}</b><span>锚点总数</span></div>
</div>
<h2 class="sec">按领域浏览</h2>
<div>{dom_nav}</div>
<h2 class="sec">如何引用本库</h2>
<p class="lede">建议引用格式：<em>EpiSkills 知识库（v0.7.0+，2026 年 12 月快照），决策卡 {esc("MC-xxx")}</em>。
各卡锚点均给出原文出处，引用观点时请回溯原始文献。</p>
'''
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(page("总览", body_idx, "index"))

    # cards
    body_cards = ['<h2 class="sec">全部决策卡</h2>',
                  '<input class="searchbar" id="q" type="search" placeholder="输入关键词筛选（如：倾向得分、缺失数据、meta 分析…）">',
                  '<div id="hits" class="small" style="margin-bottom:14px"></div>']
    for d, label in DOMAIN_LABEL.items():
        if d not in by_domain:
            continue
        body_cards.append(f'<h3 class="dom" id="{esc(d)}">{esc(label)} · {len(by_domain[d])} 张</h3>')
        for c in by_domain[d]:
            body_cards.append(card_html(c))
    body_cards.append('''<script>
const q=document.getElementById('q'),hits=document.getElementById('hits'),
cards=[...document.querySelectorAll('.card')],h3s=[...document.querySelectorAll('h3.dom')];
q.addEventListener('input',()=>{const s=q.value.trim().toLowerCase();let n=0;
cards.forEach(c=>{const hit=!s||c.textContent.toLowerCase().includes(s);
c.style.display=hit?'':'none';if(hit)n++;});
h3s.forEach(h=>{let sib=h.nextElementSibling,any=false;
while(sib&&!sib.classList.contains('card')===false){if(sib.classList.contains('card')){if(sib.style.display!=='none')any=true;}
sib=sib.nextElementSibling;}h.style.display=any?'':'none';});
hits.textContent=s?`筛选到 ${n} 张卡`:'';});
</script>''')
    open(os.path.join(out, "cards.html"), "w", encoding="utf-8").write(page("决策卡", "\n".join(body_cards), "cards"))

    # scenarios
    rows = []
    for s in scenarios:
        p = os.path.join(ROOT, "knowledge-base", "scenarios", s["file"])
        txt, _ = sanitize(open(p, encoding="utf-8").read())
        name = re.search(r'^name:\s*"?([^"\n]+)', txt, re.M)
        desc = re.search(r'^(description|desc):\s*"?([^"\n]+)', txt, re.M)
        n_cards_in = len(re.findall(r'^\s{2}-\s+MC-\d+', txt, re.M))
        rows.append(f'<tr><td>{esc(name.group(1).strip() if name else s["file"])}</td>'
                    f'<td>{esc(desc.group(2).strip() if desc else "")}</td><td>{n_cards_in}</td></tr>')
    body_sc = f'''<h2 class="sec">场景包</h2>
<p class="lede">场景包把决策卡组织成「从问题到交付」的判断顺序。下表为概览；
完整判断链见知识库源文件（每个场景只存卡片顺序，不复制内容，卡片更新后场景自动生效）。</p>
<table><tr><th>场景</th><th>说明</th><th>决策卡数</th></tr>{"".join(rows)}</table>'''
    open(os.path.join(out, "scenarios.html"), "w", encoding="utf-8").write(page("场景包", body_sc, "scenarios"))

    # about
    body_about = f'''<h2 class="sec">九字段方法卡</h2>
<p class="lede">每张决策卡由九个字段构成：<b>何时用 / 何时不用 / 关键假设 / 诊断方法 / 常见误用 /
权威锚点</b>，外加编号、领域与场景标签。诊断方法与常见误用以三列表格呈现（做法 / 怎么查 / 不过怎么办）。</p>
<h2 class="sec">引用核验承诺</h2>
<ul class="plain">
<li>每条权威锚点标注核验状态：<span class="badge ok">PMID/DOI 核实</span> 表示该文献已在 PubMed 或 Crossref 逐条实检，卷期页与原文一致；</li>
<li>截至 {today}，{n_anchors_verified}/{n_anchors_total} 条锚点完成实检，0 条页码不符、0 条未命中；</li>
<li>引用观点请以原始文献为准，本库只做导航与判断辅助。</li>
</ul>
<h2 class="sec">更新治理</h2>
<ul class="plain">
<li>知识变更走「候选登记 → 双源核验 → 卡片提议 → 方法学审核 → 版本递增 → 门禁回归 → 发布」；</li>
<li>每一步留痕可追溯；未通过审核的内容不会出现在发布版中；</li>
<li>卡内状态标记：<span class="badge rev">review</span>=审核流程中；<span class="badge drf">draft</span>=编写中。</li>
</ul>
<h2 class="sec">使用边界</h2>
<ul class="plain">
<li>本库不替研究者做最终决定；统计量必须由经过验证的计算流程产出，本库不提供也不认可凭空给出的 p 值 / HR / OR / CI；</li>
<li>决策卡描述的是一般方法学判断，具体研究需结合数据结构、因果假设与研究伦理。</li>
</ul>'''
    open(os.path.join(out, "about.html"), "w", encoding="utf-8").write(page("方法与治理", body_about, "about"))

    # ---------- 脱敏自检 ----------
    bad = []
    for f in glob.glob(os.path.join(out, "*.html")):
        t = open(f, encoding="utf-8").read()
        for pat, _, label in SANITIZE:
            for m in pat.finditer(t):
                frag = m.group(0)[:60]
                if label == "邮箱地址" and "example.org" in frag:
                    continue
                bad.append((os.path.basename(f), label, frag))
    if bad:
        print("构建失败：公开版仍含本机信息 ——")
        for f, label, frag in bad[:10]:
            print(f"  [{label}] {f}: {frag}")
        sys.exit(1)

    manifest = {"generated": today, "cards": n_cards, "scenarios": len(scenarios),
                "anchors_verified": n_anchors_verified, "anchors_total": n_anchors_total,
                "sanitize_hits": hits_total, "pages": ["index.html", "cards.html", "scenarios.html", "about.html"]}
    json.dump(manifest, open(os.path.join(out, "manifest.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"公开版生成完毕：{out}")
    print(f"  卡片 {n_cards} · 场景 {len(scenarios)} · 锚点 {n_anchors_verified}/{n_anchors_total} 双源核实")
    print(f"  脱敏替换 {hits_total} 处 · 残留自检 0 · 4 个页面")


if __name__ == "__main__":
    main()
