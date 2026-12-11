# FloodRadar — التقرير النهائي للنتائج (11 ديسمبر 2026)

> كل النوتبوكات الثلاثة اترنّت **كاملة محليًا** على نفس الجهاز (Windows + `FloodRadar\.venv`)،
> والنتايج اللي تحت مأخوذة من **آخر خلية في كل نوتبوك** (خلية `FINAL ACCURACY`).

---

## 1) الملخص السريع

| النوتبوك | الحالة | وقت الرن | الخلايا | الدقة النهائية |
|---|---|---|---|---|
| `FloodRadar_1_ML_risk_map.ipynb` | ✅ كامل | 23.2 دقيقة | 27/27 | **AUC 0.7309** (CV AUC 0.735 ± 0.096) — Blend محدّث **0.8201** |
| `FloodRadar_2_NLP_news.ipynb` | ✅ كامل | 3.3 دقيقة | 22/22 | **Accuracy 0.733** — Macro-F1 0.646 (Ensemble 0.819) |
| `FloodRadar_3_CV_sentinel1.ipynb` | ✅ كامل | 6.2 دقيقة | 18/18 | **CNN+aug Acc 0.875** — LightUNet vs rule IoU 0.022 |

---

## 2) ML — التنبؤ بمخاطر الفيضان (شبكة 1 كم)

**النموذج المختار في النوتبوك الأصلية:** Logistic regression / raw

| المقياس | القيمة |
|---|---|
| CV AUC (5 folds مكانية) | **0.735 ± 0.096** |
| WHOLE-GRID AUC (out-of-fold) | **0.7309** |
| WHOLE-GRID PR-AUC | **0.1067** (random = 0.0233) |
| Blend المحدّث (HGB + RF) | AUC **0.8201** / PR-AUC **0.1365** |
| أفضل CV AUC في إضافات الكورس | **0.800** |
| أفضل إعدادات HGB | l2=5.0, lr=0.08, max_iter=300, leaves=127, min_samples_leaf=20 |

**إضافات الكورس (10 تقنيات):**

| # | التقنية | النتيجة |
|---|---|---|
| 1 | RandomizedSearchCV | best CV AUC **0.800** |
| 3 | Confusion matrix + report | best-F1 threshold |
| 4 | Permutation + SHAP | أهم فيتشر: `elev_min_m` |
| 5 | SMOTE vs class_weight | فرق **+0.0004** (مفيش فايدة) |
| 6 | Pipelines (imputer → scaler → model) | RF **0.791** / LR **0.747** |
| 7 | Learning / validation curves | مرسومة |
| 8 | PCA + RFE | PCA(10)+HGB **0.758** / RFE(20)+LR **0.672** |
| 9 | Calibration + Brier | Brier **0.1954** (baseline 0.1891) |
| 10 | cross_val_score | HGB **0.792** |
| + | Feature Map | `feature_map.png`, `feature_map_labels_risk.png` |

---

## 3) NLP — تصنيف أخبار الفيضان (عربي)

**النموذج المختار:** TF-IDF + Logistic Regression (test = 105 سطر)

| المقياس | القيمة |
|---|---|
| TEST accuracy | **0.733** |
| TEST macro-F1 | **0.646** |

**إضافات الكورس (5 تقنيات):**

| # | التقنية | النتيجة |
|---|---|---|
| 1 | GridSearchCV + TF-IDF | CV macro-F1 **0.740** → Test Acc **0.724** / F1 **0.628** (C=1, char min_df=1, word min_df=2, ngram (1,2)) |
| 2 | Word2Vec / FastText | F1 **0.604** / **0.552** |
| 3 | LSTM / GRU / CNN | TextCNN **0.613** / BiLSTM **0.564** / BiGRU **0.532** |
| 4 | Data augmentation | F1 0.646 → **0.613** |
| 5 | NER (CAMeL-BERT) | **187** كيان، LOC في **90%** من العناوين، 58 مطابقة للقواميس (31%) |
| + | Soft ensemble | Acc **0.819** / F1 **0.741** |

> النصوص العربية قصيرة (315 عنوان) — عشان كده الموديلات العميقة بتعمل overfit والـ TF-IDF بيكسب.

---

## 4) CV — فيضان Sentinel-1 (شرم الشيخ 2023)

**مفيش ground-truth masks في المشروع** → الأرقام دي **اتفاق مع القاعدة/weak labels**، مش دقة حقيقية.

| التقنية | النتيجة |
|---|---|
| Rule baseline | **3.34%** من الأرض مصنّفة فيضان |
| K-means (3 clusters) | IoU **0.141** / Dice 0.248 |
| GLCM + HOG + RF | Acc **0.815** / F1 0.759 / IoU 0.475 |
| GLCM + HOG + LinearSVC | Acc **0.858** / F1 0.839 / IoU 0.646 |
| CNN بدون augmentation | Acc **0.868** / F1 0.860 |
| CNN + augmentation | Acc **0.875** / F1 0.850 |
| LightUNet vs rule | IoU **0.022** (domain shift من Sen1Floods11 لمصر) |

**الخمس إضافات:** (1) CLAHE + Sobel + Canny، (2) K-means، (3) GLCM/HOG + RF/SVM،
(4) CNN صغير + augmentation، (5) LightUNet inference + feature maps + rule-agreement.

---

## 5) طريقة التشغيل محليًا

### مرة واحدة (تثبيت المكتبات)

```powershell
cd "C:\Users\LAPTOP\OneDrive\المستندات\Default Project\FloodRadar"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-notebooks.txt
```

### تشغيل كل النوتبوكات

```powershell
cd FloodRadar
run_notebooks.bat
```

أو واحد واحد:

```powershell
cd FloodRadar\notebooks
..\.venv\Scripts\python.exe -m jupyter lab
```

وافتحي النوتبوك → `Run All`.

### ملاحظات تشغيل

- **CV** محتاج إنترنت (Sentinel-1 من STAC/AWS)، وأول رن بينزّل البيانات.
- **NER** بينزّل موديل `CAMeL-Lab/bert-base-arabic-camelbert-msa-ner` أول مرة (~450 MB).
- **ML** أطول نوتبوك (~23 دقيقة) بسبب البحث العشوائي والـ permutation importance.
- النوتبوكات بتكتب مخرجاتها في `notebooks/` فقط — **مش** في `app/data/`.

---

## 6) صفحة `/accuracy` في التطبيق — ما اتغيرتش

`app/data/` زي ما هو (ملفات 9 ديسمبر 2026):

| الملف | القيمة |
|---|---|
| `model_metrics.json` → `whole_grid_auc` | **0.8381** |
| `risk_metrics_fullgrid.json` → PR-AUC | 0.1807 |
| `cv_metrics.json` → LightUNet test IoU | 0.6357 |

السبب: النوتبوكات بتحفظ في `notebooks/`، والتطبيق بيقرأ من `app/data/` فقط.

---

## 7) الملفات الجاهزة للرفع

شوفي `UPLOAD_LIST_AR.txt` — فيه قائمة الملفات بالمسارات، والملفات المستثناة.
