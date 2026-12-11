#!/usr/bin/env python3
"""Simplified, clean FloodRadar ML asset builder (prefers v3 dataset + 72-event inventory)."""
import time
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline

APP_DATA = Path(__file__).resolve().parents[1] / "app" / "data"
REPO_ROOT = Path(__file__).resolve().parents[1] / "data"


def load_and_prepare():
    p = REPO_ROOT / "floodradar_cells_v3_clean.csv.gz"
    if not p.exists():
        raise FileNotFoundError(f"{p} not found (expected in data/)")
    df = pd.read_csv(p)

    df["relief_m"] = df.elev_max_m - df.elev_min_m
    df["elev_rel_pos"] = (df.elev_mean_m - df.elev_min_m) / np.maximum(df.relief_m, 1.0)
    df["log_flow_acc_max"] = np.log1p(np.maximum(df.flow_acc_max_km2, 0.0))
    df["log_flow_acc_mean"] = np.log1p(np.maximum(df.flow_acc_mean_km2, 0.0))
    df["flow_concentration"] = df.flow_acc_max_km2 / (1.0 + np.maximum(df.flow_acc_mean_km2, 0.0))
    df["flat_near_channel"] = (1.0 / (1.0 + np.maximum(df.slope_mean_deg, 0.0))) * (1.0 / (1.0 + np.maximum(df.dist_channel_km, 0.0)))
    df["drainage_density"] = df.channel_frac / (1.0 + np.maximum(df.dist_channel_km, 0.0))
    df["channel_hand_ratio"] = df.channel_frac / (1.0 + np.maximum(df.hand_mean_m, 0.0))
    df["valley_bottom"] = 1.0 / (1.0 + np.maximum(df.hand_mean_m, 0.0))
    df["hand_spread"] = df.hand_mean_m - df.hand_min_m
    df["twi_range"] = df.twi_max - df.twi_mean
    df["twi_slope_ratio"] = df.twi_mean / (1.0 + np.maximum(df.slope_mean_deg, 0.0))
    df["elev_slope_interaction"] = df.elev_mean_m * df.slope_mean_deg
    df["infiltration"] = df.sand_pct / (1.0 + np.maximum(df.clay_pct, 0.0))
    df["impervious_frac"] = df.lc_built_frac + df.lc_bare_frac
    df["veg_frac"] = df.lc_crop_frac + df.lc_grass_frac + df.lc_shrub_frac + df.lc_tree_frac
    df["rain_on_slope"] = df.rx1day / (1.0 + np.maximum(df.slope_mean_deg, 0.0))
    df["storm_ratio"] = df.rx1day / df.p99_all.clip(lower=1.0)
    df["catchment_storm"] = df.log_flow_acc_max * df.rx1day
    df["bare_runoff"] = df.lc_bare_frac * df.rx1day
    df["urban_runoff"] = df.lc_built_frac * df.rx1day
    df["aridity_storm"] = df.rx1day / df.p_annual_mean.clip(lower=1.0)
    df["runoff_proxy"] = df.rx1day * (1.0 - df.sand_pct / 100.0) / (1.0 + np.maximum(df.slope_mean_deg, 0.0))
    if "p_annual_21_24" in df.columns:
        df["rain_trend_ratio"] = df.p_annual_21_24 / df.p_annual_mean.clip(lower=1.0)
    return df


def select_features(df):
    terrain = [
        c for c in [
            "elev_mean_m", "elev_std_m", "elev_min_m", "elev_max_m", "slope_mean_deg", "slope_max_deg",
            "flow_acc_max_km2", "flow_acc_mean_km2", "channel_frac", "hand_mean_m", "hand_min_m",
            "dist_channel_km", "twi_mean", "twi_max", "spi_mean", "clay_pct", "sand_pct", "silt_pct",
            "bdod_gcm3", "cfvo_pct", "lc_built_frac", "lc_bare_frac", "lc_crop_frac", "lc_shrub_frac",
            "lc_grass_frac", "lc_tree_frac", "lc_wetland_frac", "lc_mangrove_frac", "relief_m",
            "elev_rel_pos", "log_flow_acc_max", "log_flow_acc_mean", "flow_concentration",
            "flat_near_channel", "drainage_density", "channel_hand_ratio", "valley_bottom",
            "hand_spread", "twi_range", "twi_slope_ratio", "elev_slope_interaction", "infiltration",
            "impervious_frac", "veg_frac", "relief_5km_m", "slope_mean_5km", "flow_max_3km_log", "dist_boundary_km",
        ] if c in df.columns
    ]
    climate = [
        c for c in [
            "p_annual_mean", "rx1day", "rx5day", "r10_days", "r20_days", "r30_days", "wet_days", "sdii",
            "p95_wet", "p99_all", "extreme_50mm", "cdd_max", "rain_on_slope", "storm_ratio",
            "catchment_storm", "bare_runoff", "urban_runoff", "aridity_storm", "runoff_proxy",
            "p_annual_21_24", "rx1day_21_24", "rx5day_21_24", "r10_21_24", "rain_trend_ratio",
            "pop_2020", "log_pop_2020", "pop_mean_5km_log",
        ] if c in df.columns
    ]
    return terrain, terrain + climate


def make_pipes():
    return (
        Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", HistGradientBoostingClassifier(max_iter=350, learning_rate=0.04, max_leaf_nodes=63, min_samples_leaf=20, l2_regularization=3.0, class_weight="balanced", random_state=42))]),
        Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", RandomForestClassifier(300, min_samples_leaf=3, class_weight="balanced_subsample", n_jobs=-1, random_state=42))]),
        Pipeline([("imp", SimpleImputer(strategy="median")), ("clf", HistGradientBoostingClassifier(max_iter=400, learning_rate=0.04, max_leaf_nodes=127, min_samples_leaf=10, l2_regularization=2.0, class_weight="balanced", random_state=42))]),
    )


def blend_predict(hgb_t, rf_t, hgb_a, xt, xa):
    return 0.45 * hgb_t.predict_proba(xt)[:, 1] + 0.15 * rf_t.predict_proba(xt)[:, 1] + 0.40 * hgb_a.predict_proba(xa)[:, 1]


def main():
    t0 = time.time()
    df = load_and_prepare()
    terrain_feats, all_feats = select_features(df)
    y = df.label_flood_event.values.astype(int)
    rng = np.random.RandomState(42)
    idx = np.sort(np.concatenate([np.where(y == 1)[0], rng.choice(np.where(y == 0)[0], 20000, replace=False)]))
    blocks = np.floor(df.lat.values / 0.5).astype(int) * 1000 + np.floor(df.lon.values / 0.5).astype(int)
    folds = list(GroupKFold(5).split(idx, y[idx], groups=blocks[idx]))
    fold_of_block = {b: k for k, (_, te) in enumerate(folds) for b in np.unique(blocks[idx][te])}
    cell_fold = np.array([fold_of_block.get(b, abs(int(b)) % 5) for b in blocks])

    Xt, Xa = df[terrain_feats].astype("float32").values, df[all_feats].astype("float32").values
    oof_blend = np.zeros(len(df), dtype="float32")
    for k in range(5):
        tr, te_samp, te_all = idx[cell_fold[idx] != k], idx[cell_fold[idx] == k], np.where(cell_fold == k)[0]
        hgb_t, rf_t, hgb_a = make_pipes()
        hgb_t.fit(Xt[tr], y[tr]); rf_t.fit(Xt[tr], y[tr]); hgb_a.fit(Xa[tr], y[tr])
        oof_blend[te_all] = blend_predict(hgb_t, rf_t, hgb_a, Xt[te_all], Xa[te_all])
        p_s = blend_predict(hgb_t, rf_t, hgb_a, Xt[te_samp], Xa[te_samp])
        print(f"Fold {k}: AUC={roc_auc_score(y[te_samp], p_s):.4f} PR-AUC={average_precision_score(y[te_samp], p_s):.4f}", flush=True)

    print(f"Whole-grid OOF AUC={roc_auc_score(y, oof_blend):.4f}, PR-AUC={average_precision_score(y, oof_blend):.4f} ({time.time()-t0:.1f}s)")
    hgb_t, rf_t, hgb_a = make_pipes()
    hgb_t.fit(Xt[idx], y[idx]); rf_t.fit(Xt[idx], y[idx]); hgb_a.fit(Xa[idx], y[idx])
    joblib.dump({
        "model_type": "Sklearn Blend (0.45 HGB_terrain + 0.15 RF_terrain + 0.40 HGB_all)",
        "hgb_terrain": hgb_t, "rf_terrain": rf_t, "hgb_all": hgb_a,
        "weights": [0.45, 0.15, 0.40], "terrain_features": terrain_feats,
        "all_features": all_feats, "terrain_medians": {c: float(df[c].median()) for c in terrain_feats},
    }, APP_DATA / "risk_model.joblib", compress=3)

    lat0, lon0, res = 22.0, 31.5, 0.01
    ri, ci = np.round((df.lat.values - 22.005) / res).astype(int), np.round((df.lon.values - 31.505) / res).astype(int)
    H, W = int(ri.max() + 1), int(ci.max() + 1)
    mask, grid = np.zeros((H, W), dtype=bool), np.zeros((H, W), dtype="uint8")
    prob, hand, chan = np.zeros((H, W), dtype="float32"), np.zeros((H, W), dtype="float32"), np.zeros((H, W), dtype="float32")
    pop_g = np.zeros((H, W), dtype="float32")
    mask[ri, ci] = True
    grid[ri, ci] = np.clip(np.round(pd.Series(oof_blend).rank(pct=True).values * 255), 0, 255).astype("uint8")
    prob[ri, ci], hand[ri, ci], chan[ri, ci] = oof_blend, df.hand_mean_m.fillna(0).values, df.dist_channel_km.fillna(0).values
    if "pop_2020" in df.columns:
        pop_g[ri, ci] = df.pop_2020.fillna(0).values
    np.savez_compressed(APP_DATA / "risk_grid.npz", pct=grid, prob=prob, mask=mask, hand=hand, chan=chan, pop=pop_g, lat0=np.float32(lat0), lon0=np.float32(lon0), res=np.float32(res))

    v = grid.astype(float) / 255.0
    rgba = np.stack([np.interp(v, [0, .5, 1], [34, 250, 200]), np.interp(v, [0, .5, 1], [139, 204, 30]), np.interp(v, [0, .5, 1], [34, 21, 30]), np.where(mask, 190, 0)], axis=-1).astype("uint8")[::-1]
    Image.fromarray(rgba, "RGBA").save(APP_DATA / "risk_overlay.png", optimize=True)

    for inv_name in ("flood_inventory_v3_72events.csv",):
        if (REPO_ROOT / inv_name).exists():
            pd.read_csv(REPO_ROOT / inv_name).to_csv(APP_DATA / "flood_inventory.csv", index=False)
            break
    print("Assets updated cleanly in", APP_DATA)


if __name__ == "__main__":
    main()
