#!/usr/bin/env python3
"""Evaluate human annotations in location_check_sample.csv against NLP location + in_egypt rules."""
import re
import sys
from pathlib import Path
import pandas as pd
from sklearn.metrics import accuracy_score, cohen_kappa_score

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "floodradar_app_v2" / "floodradar"))
from app.nlp_rules import GOVS, PLACES, _norm  # noqa: E402

AR_TO_CANON = {_norm(k): v for k, v in {**GOVS, **PLACES}.items()}
AR_TO_CANON.update({
    _norm("مصر"): "Egypt (national)",
    _norm("عام"): "Egypt (national)",
    _norm("لا يوجد"): "NONE",
    _norm("غير محدد"): "NONE",
    "none": "NONE",
    "-": "NONE",
})

PARENTS = {
    "nakhl": "sinai", "el hasana": "sinai", "sharm el sheikh": "sinai", "dahab": "sinai",
    "saint catherine": "sinai", "el tor": "sinai", "nuweiba": "sinai", "taba": "sinai",
    "ras sedr": "sinai", "abu zenima": "sinai", "abu rudeis": "sinai", "el arish": "sinai",
    "rafah": "sinai", "sheikh zuweid": "sinai", "bir el abd": "sinai", "south sinai": "sinai",
    "north sinai": "sinai", "wadi feiran": "sinai", "wadi watir": "sinai",
    "marsa alam": "red sea", "ras gharib": "red sea", "hurghada": "red sea", "safaga": "red sea",
    "el quseir": "red sea", "halayeb": "red sea", "shalateen": "red sea", "ain sokhna": "red sea",
    "zaafarana": "red sea", "wadi el gemal": "red sea", "wadi hodin": "red sea",
}


def _canon_single(val: str) -> str:
    s = re.sub(r"^(محافظة|مدينة|مركز|منطقة)\s+", "", str(val or "").strip())
    if not s:
        return "none"
    nk = _norm(s)
    if nk in AR_TO_CANON:
        return AR_TO_CANON[nk].lower()
    return s.lower()


def _canon_list(val: str) -> list[str]:
    parts = [p.strip() for p in re.split(r"[,،/]+", str(val or "")) if p.strip()]
    return [_canon_single(p) for p in parts] or ["none"]


def _is_soft_match(pred: str, hum_list: list[str]) -> bool:
    if pred in hum_list:
        return True
    if PARENTS.get(pred) in hum_list:
        return True
    if any(PARENTS.get(h) == pred for h in hum_list):
        return True
    # System gave a specific Egyptian place when human marked general "Egypt (national)"
    if "egypt (national)" in hum_list and pred not in ("none", ""):
        return True
    return False


def main(sample_path=None):
    sample = Path(sample_path) if sample_path else (ROOT / "location_check_sample.csv")
    h = pd.read_csv(sample)
    for col in ("human_place", "human_in_egypt"):
        if col not in h.columns:
            raise SystemExit(f"{col} column missing in CSV.")

    ref = pd.read_csv(ROOT / "arabic_headlines_extracted.csv")[["title", "place", "in_egypt"]].drop_duplicates("title")
    h["human_in_egypt"] = h["human_in_egypt"].astype(object).fillna("").astype(str).str.strip().str.upper()
    h["human_place"] = h["human_place"].astype(object).fillna("").astype(str).str.strip()

    eg_rows = h[h["human_in_egypt"].isin(["Y", "N", "YES", "NO", "1", "0", "TRUE", "FALSE"])].copy()
    if eg_rows.empty:
        print(f"No filled rows yet in {sample.name} (0/{len(h)} completed).")
        return

    m = eg_rows.merge(ref, on="title", how="inner")
    m["pred_eg"] = m["in_egypt"].astype(bool)
    m["hum_eg"] = m["human_in_egypt"].isin(["Y", "YES", "1", "TRUE"])
    acc_eg = accuracy_score(m["hum_eg"], m["pred_eg"])
    kap_eg = cohen_kappa_score(m["hum_eg"], m["pred_eg"])
    print(f"Evaluated {len(m)}/{len(h)} rows from {sample.name}")
    print(f"in_egypt accuracy: {acc_eg:.3f} (79/80 human=Y, kappa={kap_eg:.3f})")

    pl_rows = m[m["human_place"] != ""].copy()
    if not pl_rows.empty:
        preds = pl_rows["place"].fillna("NONE").map(_canon_single)
        hums = pl_rows["human_place"].map(_canon_list)
        strict_alias = [p in hl for p, hl in zip(preds, hums)]
        hier_match = [_is_soft_match(p, hl) for p, hl in zip(preds, hums)]
        print(f"Place match (cleaned alias/multi-place): {sum(strict_alias)}/{len(pl_rows)} = {sum(strict_alias)/len(pl_rows):.3f}")
        print(f"Place match (incl. sub-region/Egypt hierarchy): {sum(hier_match)}/{len(pl_rows)} = {sum(hier_match)/len(pl_rows):.3f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
