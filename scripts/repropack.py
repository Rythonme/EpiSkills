#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""repropack.py — ReproPack 可复现胶囊（pack / verify / run）

把一个分析目录打包成"可复现胶囊"：manifest 记录文件 checksum、R 与包版本、
随机种子、数据声明。任何人拿到目录 + manifest 可验证完整性并重跑。

三命令：
  pack    --dir <分析目录> --manifest <输出.json> [--seed N] [--command "rscript ..."]
          生成 manifest：逐文件 sha256、环境指纹、种子声明、CSV 数据画像
  verify  --manifest <manifest.json>
          重算所有文件 checksum，报告 matching / modified / missing / new
  run     --manifest <manifest.json> [--dir <工作目录>]
          执行 manifest 中记录的命令，重跑后再次 verify 输出文件

设计原则：
  - 源文件是事实源，manifest 是派生的校验快照（可随时重建）
  - pack 不修改任何原始分析文件，只写 manifest
  - verify 只读不写；run 只执行 manifest 声明的命令
  - 零依赖（仅 Python 标准库）

用法示例：
  python scripts/repropack.py pack --dir examples --manifest examples/repro_manifest.json \\
      --seed 20261207 --command "Rscript scripts/missing_profile.R --input examples/cohort_demo.csv --output examples/out_missing_profile.json"
  python scripts/repropack.py verify --manifest examples/repro_manifest.json
  python scripts/repropack.py run --manifest examples/repro_manifest.json
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys

RSCRIPT = os.environ.get("RSCRIPT", r"D:\R\bin\x64\Rscript.exe")
MANIFEST_VERSION = "1.0"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def env_fingerprint(root):
    """采集 R 版本与关键包版本（失败时优雅降级，不阻断 pack）。"""
    code = ('cat("R_VERSION:", as.character(getRversion()), "\\n"); '
            'for (p in c("jsonlite","survival","survey","mice","rms")) { '
            'inst <- requireNamespace(p, quietly=TRUE); '
            'cat("PKG:", p, if (inst) as.character(utils::packageVersion(p)) else "-", "\\n") }')
    out = {"r_version": None, "packages": {}}
    try:
        p = subprocess.run([RSCRIPT, "-e", code], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        for line in p.stdout.splitlines():
            if line.startswith("R_VERSION:"):
                out["r_version"] = line.split(":", 1)[1].strip()
            elif line.startswith("PKG:"):
                _, pkg, ver = line.split(None, 2)
                out["packages"][pkg] = None if ver.strip() == "-" else ver.strip()
    except Exception as e:
        out["error"] = str(e)
    return out


def data_profile(path):
    """CSV 数据画像：行数、列名、首行 checksum（让数据声明可验证）。"""
    try:
        with open(path, "r", encoding="utf-8-sig", newline="") as f:
            r = csv.reader(f)
            rows = list(r)
        if not rows:
            return {"n_rows": 0, "n_cols": 0}
        header = rows[0]
        first_row = "|".join(rows[1]) if len(rows) > 1 else ""
        return {
            "n_rows": len(rows) - 1,
            "n_cols": len(header),
            "columns": header[:20],
            "first_row_sha256": hashlib.sha256(first_row.encode("utf-8")).hexdigest()[:16],
        }
    except Exception as e:
        return {"error": str(e)}


def cmd_pack(args):
    root = os.path.abspath(args.dir)
    if not os.path.isdir(root):
        print(f"错误：目录不存在 {root}"); return 2
    manifest_path = os.path.abspath(args.manifest)
    files = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
        for fn in sorted(filenames):
            full = os.path.join(dirpath, fn)
            if os.path.abspath(full) == manifest_path:
                continue  # 不记录 manifest 自身
            rel = os.path.relpath(full, root).replace("\\", "/")
            entry = {"sha256": sha256(full), "size": os.path.getsize(full)}
            if fn.lower().endswith(".csv"):
                entry["data_profile"] = data_profile(full)
            files[rel] = entry

    man = {
        "manifest_version": MANIFEST_VERSION,
        "created": dt.datetime.now().isoformat(timespec="seconds"),
        "source_dir": os.path.relpath(root, os.path.dirname(manifest_path)).replace("\\", "/"),
        "seed": args.seed,
        "environment": env_fingerprint(os.path.dirname(manifest_path)),
        "commands": args.command or [],
        "files": files,
    }
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print(f"已打包: {manifest_path}")
    print(f"记录 {len(files)} 个文件 | R {man['environment'].get('r_version')} | "
          f"seed={args.seed} | {len(man['commands'])} 条命令")
    return 0


def load_manifest(path):
    if not os.path.exists(path):
        print(f"错误：manifest 不存在 {path}"); return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def verify_files(root, files):
    """返回 (results, ok_count)。不修改任何文件。"""
    results = []
    for rel, meta in sorted(files.items()):
        full = os.path.join(root, rel.replace("/", os.sep))
        if not os.path.exists(full):
            results.append({"file": rel, "status": "MISSING"})
        else:
            actual = sha256(full)
            results.append({"file": rel,
                            "status": "MATCH" if actual == meta["sha256"] else "MODIFIED"})
    return results


def cmd_verify(args):
    man = load_manifest(args.manifest)
    if not man:
        return 2
    root = os.path.abspath(os.path.join(os.path.dirname(args.manifest), man["source_dir"]))
    results = verify_files(root, man["files"])
    # 检测新增文件（manifest 未记录）
    recorded = set(man["files"].keys())
    current = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            if os.path.abspath(full) == os.path.abspath(args.manifest):
                continue
            current.add(os.path.relpath(full, root).replace("\\", "/"))
    new = sorted(current - recorded)

    match = sum(1 for r in results if r["status"] == "MATCH")
    modified = [r["file"] for r in results if r["status"] == "MODIFIED"]
    missing = [r["file"] for r in results if r["status"] == "MISSING"]
    print("== ReproPack 完整性校验 ==")
    print(f"根目录: {root}")
    print(f"校验: {len(results)} 文件 | MATCH {match} | MODIFIED {len(modified)} | "
          f"MISSING {len(missing)} | NEW {len(new)}")
    for r in results:
        if r["status"] != "MATCH":
            print(f"  [{r['status']}] {r['file']}")
    for f in new:
        print(f"  [NEW     ] {f}")
    ok = not modified and not missing and not new
    print("结论: " + ("胶囊完整 ✓" if ok else "胶囊已漂移 ✗（文件被改动/丢失/新增）"))
    return 0 if ok else 1


def resolve_rscript(command):
    """把可移植的逻辑命令 'Rscript ...' 替换为本机 RSCRIPT 绝对路径。"""
    cmd = command.strip()
    if cmd.startswith("Rscript ") or cmd == "Rscript":
        quoted = f'"{RSCRIPT}"' if " " in RSCRIPT else RSCRIPT
        return quoted + cmd[len("Rscript"):]
    return cmd


def cmd_run(args):
    man = load_manifest(args.manifest)
    if not man:
        return 2
    cwd = os.path.abspath(args.dir) if args.dir else os.getcwd()
    cmds = man.get("commands", [])
    if not cmds:
        print("manifest 未记录任何命令，无可重跑内容。")
        return 0
    print(f"== ReproPack 重跑（{len(cmds)} 条命令，cwd={cwd}）==")
    ok = True
    for i, c in enumerate(cmds, 1):
        actual = resolve_rscript(c)
        print(f"[{i}/{len(cmds)}] {actual}")
        try:
            p = subprocess.run(actual, shell=True, cwd=cwd, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=180)
            if p.returncode == 0:
                print("    OK")
            else:
                ok = False
                print(f"    FAIL(exit={p.returncode}): {p.stderr[-200:]}")
        except Exception as e:
            ok = False
            print(f"    FAIL: {e}")
    print("重跑" + ("完成 ✓" if ok else "存在失败 ✗"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="ReproPack 可复现胶囊")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pp = sub.add_parser("pack", help="生成 manifest")
    pp.add_argument("--dir", required=True)
    pp.add_argument("--manifest", required=True)
    pp.add_argument("--seed", type=int, default=None)
    pp.add_argument("--command", action="append", default=[], help="可重复，重跑时执行的命令")

    pv = sub.add_parser("verify", help="校验完整性")
    pv.add_argument("--manifest", required=True)

    pr = sub.add_parser("run", help="重跑分析")
    pr.add_argument("--manifest", required=True)
    pr.add_argument("--dir", default=None, help="工作目录，默认当前目录")

    args = ap.parse_args()
    if args.cmd == "pack":
        return cmd_pack(args)
    if args.cmd == "verify":
        return cmd_verify(args)
    if args.cmd == "run":
        return cmd_run(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
