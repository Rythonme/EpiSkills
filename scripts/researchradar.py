#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""researchradar.py — ResearchRadar 变更预警

三类预警（离线优先，联网可选）：
  A. 依赖版本漂移：registry.yaml 声明的 R 包 vs 本地实际安装版本
     - 未安装        -> HIGH（方法在当前环境不可用，Block/Fallback）
     - 低于最低版本  -> HIGH（Fallback）
     - 高于记录版本  -> LOW（Preview，方法可能已演进）
     - 满足          -> OK
  B. 锚点时效：anchors.yaml snapshot_date 距今超过阈值 -> MEDIUM（知识可能过期）
  C. 卡片复核到期：effective_from 距今超过阈值 -> LOW（需方法学复核）

设计原则：
  - 事实源是本地文件与本地 R 环境，不联网也能给出可用预警
  - --online 时查询 CRAN 版本（可选增强，失败优雅降级，不影响离线结果）
  - 不修改任何知识库文件，只读 + 报告
  - 不改判方法学正确性，只提示"环境/时效"风险

用法：
  python scripts/researchradar.py --root .
  python scripts/researchradar.py --root . --online --json reports/radar_latest.json
  python scripts/researchradar.py --root . --stale-days 90 --card-age-days 180

退出码：0 = 无 HIGH 预警；1 = 存在 HIGH（环境不满足，阻断）
零依赖：仅 Python 标准库。
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

RSCRIPT = os.environ.get("RSCRIPT", r"D:\R\bin\x64\Rscript.exe")


def warn_items(level, category, target, message):
    return {"level": level, "category": category, "target": target, "message": message}


def read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def parse_registry(root):
    """解析 registry.yaml 的 cards 块，提取 id/dependencies/effective_from。"""
    path = os.path.join(root, "knowledge-base", "registry.yaml")
    if not os.path.exists(path):
        return []
    text = read_text(path)
    blocks = re.split(r'^  - id:\s*', text, flags=re.M)[1:]
    cards = []
    for b in blocks:
        lines = b.splitlines()
        cid = lines[0].strip().split()[0]
        deps = []
        # 每个 "- package:" 块
        for m in re.finditer(r'^\s+- package:\s*(\S+)\s*$', b, re.M):
            pkg = m.group(1)
            tail = b[m.end():m.end() + 300]
            vm = re.search(r'^\s+min_version:\s*["\']?([\w.\-]+)', tail, re.M)
            fm = re.search(r'^\s+functions:\s*\[([^\]]*)\]', tail, re.M)
            deps.append({
                "package": pkg,
                "min_version": vm.group(1) if vm else None,
                "functions": [x.strip() for x in fm.group(1).split(",") if x.strip()] if fm else [],
            })
        em = re.search(r'^\s+effective_from:\s*["\']?([\d-]+)', b, re.M)
        cards.append({
            "id": cid,
            "effective_from": em.group(1) if em else None,
            "dependencies": deps,
        })
    return cards


def query_local_versions(pkgs):
    """用 Rscript 查询包版本，返回 {pkg: version or None}。"""
    if not pkgs:
        return {}
    # 安全转义包名（只允许字母数字点下划线）
    safe = [p for p in pkgs if re.fullmatch(r'[A-Za-z0-9._]+', p)]
    if not safe:
        return {}
    code = "pkgs <- c(" + ",".join('"' + p + '"' for p in safe) + ")\n" \
           "for (p in pkgs) { inst <- requireNamespace(p, quietly=TRUE); " \
           "v <- if (inst) as.character(utils::packageVersion(p)) else '-'; " \
           "cat(p, '\\t', v, '\\n', sep='') }\n"
    try:
        p = subprocess.run([RSCRIPT, "-e", code], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=90)
    except Exception as e:
        return {"__error__": str(e)}
    result = {}
    for line in p.stdout.splitlines():
        if "\t" in line:
            pkg, ver = line.split("\t", 1)
            result[pkg.strip()] = None if ver.strip() == "-" else ver.strip()
    if p.returncode != 0:
        result["__stderr__"] = p.stderr[-300:]
    return result


def version_tuple(v):
    """把 '3.5-0' / '1.2.3' 转成可比较元组。"""
    parts = re.split(r'[.\-]', v)
    out = []
    for x in parts:
        m = re.match(r'(\d+)', x)
        out.append(int(m.group(1)) if m else 0)
    return tuple(out)


def parse_iso(d):
    try:
        return dt.date.fromisoformat(d)
    except Exception:
        return None


def audit(root, stale_days=90, card_age_days=180, online=False):
    items = []
    today = dt.date.today()
    cards = parse_registry(root)
    all_pkgs = sorted({d["package"] for c in cards for d in c["dependencies"]
                       if not d["package"].startswith("scripts/")})
    local = query_local_versions(all_pkgs)

    # A. 依赖版本漂移
    for c in cards:
        for d in c["dependencies"]:
            pkg = d["package"]
            if pkg.startswith("scripts/"):
                continue  # 本地脚本依赖由 skillguard 校验
            if pkg not in local:
                items.append(warn_items("HIGH", "依赖", c["id"], f"依赖包 {pkg} 查询失败"))
                continue
            actual = local[pkg]
            if actual is None:
                items.append(warn_items("HIGH", "依赖", c["id"],
                    f"依赖包 {pkg} 未安装，卡片方法在当前环境不可用（min={d['min_version']}）"))
                continue
            if d["min_version"] and version_tuple(actual) < version_tuple(d["min_version"]):
                items.append(warn_items("HIGH", "依赖", c["id"],
                    f"{pkg} 版本 {actual} 低于最低要求 {d['min_version']}（Fallback）"))
            elif d["min_version"] and version_tuple(actual) > version_tuple(d["min_version"]):
                items.append(warn_items("LOW", "依赖", c["id"],
                    f"{pkg} 版本 {actual} 高于记录 {d['min_version']}（Preview，方法可能已演进）"))

    # 汇总未安装包（去重，避免每张卡重复报）
    missing = [p for p in all_pkgs if p in local and local[p] is None]
    if missing:
        items.append(warn_items("HIGH", "依赖", "全局",
            f"本地缺失依赖包 {len(missing)}/{len(all_pkgs)}: {', '.join(missing)}"))

    # B. 锚点时效
    anchors_path = os.path.join(root, "knowledge-base", "anchors", "anchors.yaml")
    if os.path.exists(anchors_path):
        m = re.search(r'^snapshot_date:\s*["\']?([\d-]+)', read_text(anchors_path), re.M)
        if m:
            d = parse_iso(m.group(1))
            if d:
                age = (today - d).days
                if age > stale_days:
                    items.append(warn_items("MEDIUM", "时效", "anchors.yaml",
                        f"锚点快照距今 {age} 天（>{stale_days}），stars/许可/版本可能过期，建议刷新"))
                else:
                    items.append(warn_items("OK", "时效", "anchors.yaml",
                        f"锚点快照距今 {age} 天，新鲜度可接受"))

    # C. 卡片复核到期
    for c in cards:
        if c["effective_from"]:
            d = parse_iso(c["effective_from"])
            if d and (today - d).days > card_age_days:
                items.append(warn_items("LOW", "时效", c["id"],
                    f"方法卡生效距今 {(today-d).days} 天（>{card_age_days}），建议方法学复核"))

    # D. 可选联网：CRAN 版本对比 + 包归档检测（逐包优雅降级）
    # 注意：404 不再让整个联网检查跳过；需区分"包被归档"与"网络不可用"。
    if online:
        import urllib.request
        import urllib.error
        for pkg in all_pkgs:
            # CRAN retired the plain-text INDEX endpoint; use index.html instead.
            url = f"https://cran.r-project.org/web/packages/{pkg}/index.html"
            try:
                with urllib.request.urlopen(url, timeout=8) as r:
                    html = r.read().decode("utf-8", errors="replace")
                # Archived packages still return HTTP 200 with a removal notice.
                if "was removed from the CRAN repository" in html:
                    items.append(warn_items("MEDIUM", "上游", pkg,
                        "包已从 CRAN 移除/归档，需从 GitHub 或 CRAN Archive 安装"))
                    continue
                vm = re.search(r'Version:\s*</td>\s*<td[^>]*>\s*([\d.\-]+)', html)
                actual = local.get(pkg)
                if vm and actual and version_tuple(vm.group(1)) > version_tuple(actual):
                    items.append(warn_items("LOW", "上游", pkg,
                        f"CRAN 有新版本 {vm.group(1)}，本地 {actual}"))
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    arc = f"https://cran.r-project.org/src/contrib/Archive/{pkg}/"
                    try:
                        with urllib.request.urlopen(arc, timeout=8) as r:
                            r.read(1)
                        items.append(warn_items("MEDIUM", "上游", pkg,
                            "包已从 CRAN 移除/归档，需从 GitHub 或 CRAN Archive 安装"))
                    except Exception:
                        items.append(warn_items("MEDIUM", "上游", pkg,
                            "CRAN 无此包页面（404），来源需人工确认"))
                else:
                    items.append(warn_items("OK", "上游", pkg,
                        f"CRAN 查询失败（HTTP {e.code}），已跳过"))
            except Exception as e:
                items.append(warn_items("OK", "上游", pkg,
                    f"CRAN 查询不可用（{type(e).__name__}），已跳过"))

    level_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "OK": 3}
    items.sort(key=lambda x: (level_order[x["level"]], x["category"], x["target"]))
    return {
        "generated": dt.datetime.now().isoformat(timespec="seconds"),
        "cards_scanned": len(cards),
        "packages_checked": len(all_pkgs),
        "local_versions": {k: v for k, v in local.items() if not k.startswith("__")},
        "findings": items,
    }


def print_report(rep):
    print("== ResearchRadar 变更预警 ==")
    print(f"生成: {rep['generated']}")
    print(f"扫描: {rep['cards_scanned']} 张卡 | {rep['packages_checked']} 个依赖包")
    print("-" * 78)
    for it in rep["findings"]:
        icon = {"HIGH": "✗", "MEDIUM": "!", "LOW": "i", "OK": "+"}[it["level"]]
        print(f"{icon} [{it['level']:6}] {it['category']:4} {it['target']}")
        print(f"         {it['message']}")
    print("-" * 78)
    n_high = sum(1 for x in rep["findings"] if x["level"] == "HIGH")
    print(f"HIGH: {n_high} | 结论: " + ("环境不满足，建议升级或标注 Fallback" if n_high else "环境满足"))


def main():
    ap = argparse.ArgumentParser(description="ResearchRadar 变更预警")
    ap.add_argument("--root", default=".")
    ap.add_argument("--stale-days", type=int, default=90)
    ap.add_argument("--card-age-days", type=int, default=180)
    ap.add_argument("--online", action="store_true", help="查询 CRAN 最新版本（可选）")
    ap.add_argument("--strict", action="store_true", help="存在 HIGH 预警时返回退出码 1（默认预警不影响退出码）")
    ap.add_argument("--json", default=None)
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    rep = audit(root, args.stale_days, args.card_age_days, args.online)
    print_report(rep)
    if args.json:
        out = args.json if os.path.isabs(args.json) else os.path.join(root, args.json)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2)
        print(f"\nJSON 报告已写入: {out}")
    n_high = sum(1 for x in rep["findings"] if x["level"] == "HIGH")
    sys.exit(1 if (args.strict and n_high) else 0)


if __name__ == "__main__":
    main()
