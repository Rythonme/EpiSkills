#!/usr/bin/env python3
"""等待外部终端的逐条核验跑完，然后安全合并回权威文件。

watch_and_merge.py --root . --timeout-min 15
  - 轮询 reports/anchor_verify_cache.json 是否到 320 条
  - 再等 verification.yaml 与 anchor_verification.json 的 mtime 变化
  - 调用 verification_merge.py --merge（current = 逐条脚本刚写出的 anchor_verification.json）
"""
import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime

CACHE = "reports/anchor_verify_cache.json"
YAML = "knowledge-base/anchors/verification.yaml"
JSON = "reports/anchor_verification.json"
LOG = "reports/finalize_merge.log"


def log(f, msg):
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    f.write(line + "\n")
    f.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--timeout-min", type=int, default=15)
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    os.makedirs(os.path.join(root, "reports"), exist_ok=True)
    logf = open(os.path.join(root, LOG), "w", encoding="utf-8")

    ypath, jpath = os.path.join(root, YAML), os.path.join(root, JSON)
    cpath = os.path.join(root, CACHE)
    y0 = os.path.getmtime(ypath) if os.path.exists(ypath) else 0
    j0 = os.path.getmtime(jpath) if os.path.exists(jpath) else 0
    deadline = time.time() + args.timeout_min * 60
    log(logf, f"watching; yaml_mtime={y0:.0f} json_mtime={j0:.0f}")

    done = False
    while time.time() < deadline:
        time.sleep(5)
        cache = {}
        try:
            cache = json.load(open(cpath, encoding="utf-8"))
        except Exception:
            pass
        y1 = os.path.getmtime(ypath) if os.path.exists(ypath) else 0
        j1 = os.path.getmtime(jpath) if os.path.exists(jpath) else 0
        if len(cache) >= 320 and y1 != y0 and j1 != j0:
            log(logf, f"external verifier finished: cache={len(cache)}")
            time.sleep(2)
            done = True
            break

    if not done:
        log(logf, "timeout: external verifier did not finish; merge manually")
        logf.close()
        sys.exit(2)

    cmd = [sys.executable, os.path.join(root, "scripts", "verification_merge.py"),
           "--root", root, "--merge", "--current", JSON]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    log(logf, "merge stdout: " + p.stdout.strip().replace("\n", " | "))
    if p.stderr.strip():
        log(logf, "merge stderr: " + p.stderr.strip()[:400])
    log(logf, f"merge exit={p.returncode}")
    logf.close()
    sys.exit(p.returncode)


if __name__ == "__main__":
    main()
