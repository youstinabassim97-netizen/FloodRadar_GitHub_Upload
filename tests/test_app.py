import asyncio
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np

APP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_ROOT))

# Disable live RSS/GDELT fetching during offline unit tests and use a temp DB
os.environ["ENABLE_LIVE_FETCH"] = "0"
os.environ["FLOODRADAR_DB"] = str(Path(tempfile.gettempdir()) / "floodradar_test_news.db")
if os.path.exists(os.environ["FLOODRADAR_DB"]):
    os.remove(os.environ["FLOODRADAR_DB"])

from app import main
from app.nlp_rules import extract


class TestFloodRadarApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        main.init_db()

    def test_health_and_pages(self):
        h = main.health()
        self.assertTrue(h["ok"])
        self.assertEqual(main.index().status_code, 200)
        self.assertEqual(main.acc_page().status_code, 200)
        ref = main.refresh_news()
        self.assertFalse(ref["live_fetch"])

    def test_risk_point_and_overlay(self):
        ov = main.overlay()
        self.assertEqual(ov["res"], 0.01)
        # Sharm El Sheikh inside study area
        pt = main.risk_point(27.865, 34.295)
        self.assertIn(pt["band"], ("high", "medium", "low"))
        self.assertTrue(0.0 <= pt["risk_percentile"] <= 100.0)
        self.assertTrue(0.0 <= pt["model_score"] <= 1.0)
        self.assertIsNotNone(pt.get("pop_2020_km2"))

    def test_events_and_news(self):
        ev = main.events()
        self.assertEqual(len(ev), 72)
        nw = main.news(kind="", egypt_only=1, limit=40)
        self.assertGreater(len(nw["items"]), 0)
        self.assertIn("event", nw["counts"])
        linked = [it for it in nw["items"] if it.get("lat") is not None and it.get("risk_percentile") is not None]
        self.assertGreater(len(linked), 0)

    def test_forecast_and_extract_endpoints(self):
        fc = main.risk_forecast(27.865, 34.295)
        self.assertTrue(fc["in_study_area"])
        self.assertIn("static_risk", fc)
        self.assertFalse(fc["live_weather_available"])
        ex = main.nlp_extract_endpoint("سيول تضرب شرم الشيخ اليوم وتقطع الطرق")
        self.assertEqual(ex["place"], "Sharm El Sheikh")
        self.assertIsNotNone(ex["lat"])
        self.assertIsNotNone(ex["risk"])

    def test_accuracy_payload(self):
        acc = main.accuracy()
        self.assertGreater(acc["ml"]["whole_grid_auc"], 0.83)
        self.assertEqual(acc["ml"]["n_events"], 72)
        self.assertGreater(acc["ml"]["whole_grid_pr_auc"], 0.17)
        self.assertGreater(len(acc["ml"]["feature_importance"]["group_permutation_auc_drop"]), 0)
        self.assertGreater(acc["nlp"]["test"][1]["test_acc"], 0.80)
        self.assertGreaterEqual(acc["nlp"]["human_check"]["cohens_kappa"], 0.60)
        self.assertEqual(len(acc["nlp"]["human_check"]["confusion_matrix"]), 4)
        self.assertGreater(acc["cv_bench"]["pixel_test_iou"][acc["cv_bench"]["best_pixel_model"]], 0.62)

    def test_nlp_rules_normalization(self):
        # Without hamza / with ya instead of alif maqsura
        r1 = extract("سيول تضرب الاسكندرية واسوان ومرسي علم")
        self.assertTrue(r1["in_egypt"])
        self.assertTrue(r1["place_is_local"])
        self.assertIsNotNone(r1["lat"])
        # Foreign flood condolences & dotted foreign country names
        r2 = extract("مصر تعزي السودان في ضحايا الفيضانات")
        self.assertFalse(r2["in_egypt"])
        self.assertEqual(r2["other_country"], "Sudan")
        r3 = extract("تحذيرات من سيول تضرب إســـ.رائيل وتل أبيب #مصر")
        self.assertFalse(r3["in_egypt"])

    def test_ml_and_nlp_models_load_and_predict(self):
        clf = joblib.load(APP_ROOT / "app" / "data" / "news_classifier.joblib")
        preds = list(clf.predict([
            "سيول تغرق شوارع الإسكندرية وتقطع الطرق",
            "الأرصاد تحذر من أمطار غزيرة محتملة على سيناء غدا",
            "كيف تحولت سيول البحر الأحمر إلى مخزون استراتيجي؟",
            "فيضانات عارمة تضرب ولاية الخرطوم في السودان",
        ]))
        self.assertEqual(preds[0], "E")
        self.assertEqual(preds[1], "W")
        self.assertEqual(preds[3], "O")

        bundle = joblib.load(APP_ROOT / "app" / "data" / "risk_model.joblib")
        n_t = len(bundle["terrain_features"])
        n_a = len(bundle["all_features"])
        x_t = np.zeros((2, n_t), dtype="float32")
        x_a = np.zeros((2, n_a), dtype="float32")
        w = bundle["weights"]
        p = (
            w[0] * bundle["hgb_terrain"].predict_proba(x_t)[:, 1]
            + w[1] * bundle["rf_terrain"].predict_proba(x_t)[:, 1]
            + w[2] * bundle["hgb_all"].predict_proba(x_a)[:, 1]
        )
        self.assertEqual(p.shape, (2,))
        self.assertTrue(np.all((p >= 0) & (p <= 1)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
