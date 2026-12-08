#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_compute.py — 计算脚本层契约测试（含负向测试）

对 4 个 R 脚本做确定性验证：
  1. --demo 能正常运行且输出合法 JSON
  2. 输出含 verdict / risk_flags / summary / recommendation 契约字段
  3. 负向数据能被正确识别（PH 违反 / 极端权重 / 高缺失）
  4. 干净数据不被误报

零额外依赖（仅标准库）。退出码 0 = 全通过，1 = 有失败。
用法：python scripts/test_compute.py
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RSCRIPT = os.environ.get("RSCRIPT", r"D:\R\bin\x64\Rscript.exe")
SCRIPTS = os.path.join(ROOT, "scripts")

CONTRACT = ["verdict", "risk_flags", "summary", "details", "recommendation"]
REQUIRED_FIELDS = {"verdict": None, "risk_flags": list, "summary": dict,
                   "details": dict, "recommendation": str}
results = []


def run(script, args):
    cmd = [RSCRIPT, os.path.join(SCRIPTS, script)] + args
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"{script} 运行失败: {p.stderr[-400:]}")
    out = p.stdout
    start = out.find("{")
    if start < 0:
        raise RuntimeError(f"{script} 未输出 JSON: {out[-200:]}")
    return json.loads(out[start:])


def check(name, script, args, expect_verdict=None, expect_flags=None, forbid_flags=None):
    try:
        d = run(script, args)
        for f, t in REQUIRED_FIELDS.items():
            assert f in d, f"缺少契约字段 {f}"
            if t is not None:
                assert isinstance(d[f], t), f"{f} 类型应为 {t.__name__}"
        if expect_verdict is not None:
            assert d["verdict"] == expect_verdict, f"期望 verdict={expect_verdict}, 实际 {d['verdict']}"
        flags = d["risk_flags"]
        if expect_flags:
            for ef in expect_flags:
                assert any(ef in str(x) for x in flags), f"期望标志含 {ef}, 实际 {flags}"
        if forbid_flags:
            for bf in forbid_flags:
                assert not any(bf in str(x) for x in flags), f"不应出现标志 {bf}, 实际 {flags}"
        results.append((True, name, f"verdict={d['verdict']}"))
    except Exception as e:
        results.append((False, name, str(e)))


def write_csv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(",".join(header) + "\n")
        for r in rows:
            f.write(",".join(str(x) for x in r) + "\n")


tmp = tempfile.mkdtemp(prefix="episkills_test_")

# --- PH 诊断 ---
check("PH demo 正常运行", "ph_diagnose.R", ["--demo"], expect_verdict="PASS")

# 真时变效应数据：早期 x=1 高风险、晚期 x=0 高风险，HR 随时间反转
import random
random.seed(20261207)
ph_rows = []
idx = 1
for _ in range(200):  # 早期事件：x=1 占 85%
    t = random.expovariate(0.2) + 1
    x = 1 if random.random() < 0.85 else 0
    ph_rows.append([idx, round(t, 3), 1, x, idx % 2]); idx += 1
for _ in range(300):  # 晚期事件：x=1 占 15%
    t = random.expovariate(0.02) + 30
    x = 1 if random.random() < 0.15 else 0
    ph_rows.append([idx, round(t, 3), 1, x, idx % 2]); idx += 1
ph_bad = os.path.join(tmp, "ph_bad.csv")
write_csv(ph_bad, ["id", "time", "event", "x1", "x2"], ph_rows)
check("PH 违反数据被检出", "ph_diagnose.R", ["--input", ph_bad],
      expect_verdict="FAIL", expect_flags=["PH_GLOBAL_VIOLATION", "PH_VARIABLE_VIOLATION"])

# --- 加权描述 ---
check("加权描述 demo 正常运行", "survey_describe.R", ["--demo"], expect_verdict="PASS")

survey_bad = os.path.join(tmp, "survey_bad.csv")
# 多数权重极小、少数极大 -> Kish 有效样本量骤降、设计效应 >2
write_csv(survey_bad,
          ["id", "strata", "psu", "weight", "value"],
          [[i, "s1", "p1", 100.0 if i % 50 == 0 else 0.1, i % 30] for i in range(1, 301)])
check("极端权重被检出", "survey_describe.R", ["--input", survey_bad],
      expect_flags=["HIGH_DESIGN_EFFECT", "EXTREME_WEIGHT_RATIO"])

survey_invalid = os.path.join(tmp, "survey_invalid.csv")
write_csv(survey_invalid,
          ["id", "weight", "value"],
          [[i, 0 if i % 20 == 0 else 1.0, i % 10] for i in range(1, 201)])
check("非正权重被阻断", "survey_describe.R", ["--input", survey_invalid],
      expect_verdict="FAIL", expect_flags=["INVALID_WEIGHT"])

# --- 缺失画像 ---
check("缺失画像 demo 检出高缺失", "missing_profile.R", ["--demo"],
      expect_verdict="FAIL", expect_flags=["HIGH_MISSING", "LOW_COMPLETE_CASE_RATE"])

clean = os.path.join(tmp, "clean.csv")
write_csv(clean, ["id", "a", "b"],
          [[i, i % 5, (i * 3) % 7] for i in range(1, 201)])
check("干净数据不误报", "missing_profile.R", ["--input", clean],
      expect_verdict="PASS", forbid_flags=["HIGH_MISSING", "MODERATE_MISSING"])

# --- 输出汇总 ---
print("=" * 62)
print("计算脚本层契约测试")
print("=" * 62)
for ok, name, detail in results:
    print(f"[{'PASS' if ok else 'FAIL'}] {name:26} {detail}")
passed = sum(1 for r in results if r[0])
print("=" * 62)
print(f"结果: {passed}/{len(results)} 通过")
sys.exit(0 if passed == len(results) else 1)
