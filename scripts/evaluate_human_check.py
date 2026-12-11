#!/usr/bin/env python3
"""Evaluate human annotations in human_check_sample.csv against AI gold labels using Cohen's kappa."""
import sys
from pathlib import Path
import pandas as pd
from sklearn.metrics import cohen_kappa_score, accuracy_score, classification_report, confusion_matrix

ROOT = Path(__file__).resolve().parent


def main(sample_path=None):
    sample = Path(sample_path) if sample_path else (ROOT / "human_check_sample.csv")
    gold = pd.read_csv(ROOT / "nlp_gold_420.csv")
    h = pd.read_csv(sample)
    if "human_label" not in h.columns:
        raise SystemExit("human_label column missing in CSV.")
    h["human_label"] = h["human_label"].fillna("").astype(str).str.strip().str.upper()
    filled = h[h["human_label"].isin(["E", "W", "A", "O"])].copy()
    if filled.empty:
        print(f"No filled human_label rows yet in {sample.name} (0/{len(h)} completed).")
        print("Valid labels: E (Event), W (Warning), A (Analysis), O (Other).")
        return
    m = filled.merge(gold[["title", "label"]], on="title", how="inner")
    kappa = cohen_kappa_score(m["label"], m["human_label"])
    acc = accuracy_score(m["label"], m["human_label"])
    print(f"Evaluated {len(m)}/{len(h)} rows from {sample.name}")
    print(f"Raw agreement: {acc:.3f} | Cohen's kappa: {kappa:.3f}")
    print(classification_report(m["label"], m["human_label"], labels=list("EWAO"), zero_division=0))
    print("Confusion matrix (rows=gold AI, cols=human):")
    print(pd.DataFrame(confusion_matrix(m["label"], m["human_label"], labels=list("EWAO")),
                       index=list("EWAO"), columns=list("EWAO")))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
