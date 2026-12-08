#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""update_scenarios.py — 把 200 张卡按域映射到场景包

原则：场景包只存卡片 ID 与判断顺序，不复制卡片内容。
映射依据：卡片的 scenarios 关键词 + domain，追加到最相关的场景包。
"""
import os, re, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SC_DIR = os.path.join(ROOT, "knowledge-base", "scenarios")
CARD_DIR = os.path.join(ROOT, "knowledge-base", "methodcards")

# 场景关键词 → 场景包文件（按优先级匹配卡片的 scenarios 字段）
KEYWORD_MAP = {
    "scenario-observational-causal.yaml": [
        "observational-causal", "target-trial", "cohort", "case-control", "dag",
        "iv", "ps", "iptw", "msm", "tmle", "doubly-robust", "sensitivity",
        "subgroup", "heterogeneity", "causal-ml", "mechanism", "transportability",
        "partial-identification", "principal-stratification", "did", "rd",
        "synthetic-control", "cross-sectional", "ecological", "case-crossover",
        "vaccine-safety", "pharmacovigilance", "case-control", "protocol",
    ],
    "scenario-survival-cohort.yaml": [
        "survival", "competing-risks", "rmst", "ph-violation", "multistate",
        "cox", "aft", "landmark", "time-to-event",
    ],
    "scenario-survey-description.yaml": [
        "survey", "complex-sampling", "weighting", "small-area", "disease-mapping",
        "cross-sectional", "health-policy", "record-linkage", "data-cleaning",
        "missing-data", "multiple-imputation", "measurement", "misclassification",
        "exposure-window", "reliability", "agreement", "biomarker", "lab-data",
        "data-sharing",
    ],
    "scenario-spatial-mapping.yaml": [
        "spatial-epi", "spatial-regression", "disease-mapping", "small-area",
        "surveillance", "spatio-temporal", "outbreak", "environmental-epi",
        "infectious-disease", "nowcasting", "age-period-cohort",
    ],
    "scenario-meta-evidence.yaml": [
        "meta-analysis", "systematic-review", "network-meta", "evidence-synthesis",
        "risk-of-bias", "publication-bias", "meta-regression", "dose-response",
        "diagnostic-accuracy", "umbrella-review", "living-review", "ipd-meta",
        "grade", "evidence-profile", "guideline", "prisma", "rapid-review",
        "qualitative-synthesis", "mixed-methods", "evidence-map", "protocol",
        "scoping-review", "summary", "reporting", "interpretation",
    ],
    "scenario-submission-selfcheck.yaml": [
        "reporting", "reproducibility", "clinical-trial", "rct", "noninferiority",
        "cluster-rct", "crossover-trial", "factorial-trial", "adaptive-design",
        "interim-analysis", "prediction", "validation", "calibration",
        "discrimination", "model-building", "machine-learning", "bayesian",
        "mcmc", "power", "sample-size", "statistics", "regression", "model-choice",
        "model-diagnostics", "reporting-guideline", "post-publication", "ethics",
        "submission", "multiple-testing", "interaction", "effect-modification",
        "nonlinear", "spline", "count-data", "binary-outcome", "linear-regression",
        "outlier", "data-cleaning", "code", "environment", "dependency",
        "simulation", "team",
    ],
}


def read_card_scenarios(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.search(r'^id:\s*(\S+)', text, re.M)
    cid = m.group(1) if m else os.path.splitext(os.path.basename(path))[0]
    m = re.search(r'^scenarios:\s*\[([^\]]*)\]', text, re.M)
    sc = [x.strip() for x in m.group(1).split(",") if x.strip()] if m else []
    return cid, sc


def main():
    scenarios = [read_card_scenarios(p) for p in sorted(glob.glob(os.path.join(CARD_DIR, "MC-*.md")))]
    assignment = {}
    for cid, sc in scenarios:
        best, best_hits = None, 0
        for fname, kws in KEYWORD_MAP.items():
            hits = len(set(sc) & set(kws))
            if hits > best_hits:
                best, best_hits = fname, hits
        if best is None:
            best = "scenario-submission-selfcheck.yaml"
        assignment.setdefault(best, []).append(cid)

    for fname, cards in assignment.items():
        path = os.path.join(SC_DIR, fname)
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8").read()
        # 找到 cards 块末尾（下一个顶层字段前）
        m = re.search(r'^cards:\n((?:  - .+\n)+)', text, re.M)
        if not m:
            continue
        existing = set(re.findall(r'^  - (MC-\S+)', m.group(1), re.M))
        new_cards = [c for c in cards if c not in existing]
        if new_cards:
            addition = "".join(f"  - {c}\n" for c in new_cards)
            text = text[:m.end(1)] + addition + text[m.end(1):]
            open(path, "w", encoding="utf-8").write(text)
        print(f"{fname}: +{len(new_cards)} cards (total {len(existing)+len(new_cards)})")


if __name__ == "__main__":
    main()
