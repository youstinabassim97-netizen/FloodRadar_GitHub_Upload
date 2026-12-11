# تشغيل نوتبوكات FloodRadar (ML / CV / NLP) على الجهاز

## أسهل طريقة
1. افتح فولدر المشروع:
   `C:\Users\LAPTOP\OneDrive\المستندات\Default Project\FloodRadar`
2. دبل كليك على **`run_notebooks.bat`**
   - أول مرة بس: بيثبّت المكتبات الناقصة (JupyterLab, torch, gensim, transformers, shap...).
   - بعد كده بيفتح JupyterLab على: **http://127.0.0.1:8888/lab**
3. من الشمال هتلاقي الملفات الثلاثة:
   - `FloodRadar_1_ML_risk_map.ipynb`
   - `FloodRadar_2_NLP_news.ipynb`
   - `FloodRadar_3_CV_sentinel1.ipynb`
4. افتح أي نوتبوك → من قائمة **Run** اختار **Run All Cells**.
5. للخلايا اللي بتاخد وقت طويل هتلاقي `[*]` جنبها — استنى لحد ما تتحول لرقم.

## إيه الجديد في النوتبوكات؟
### ML — `FloodRadar_1_ML_risk_map.ipynb`
الخلايا الأصلية 16 زي ما هي، وفي آخرها **11 خلية كود إضافية**:
- Pipeline كامل + `cross_val_score` سريع
- `RandomizedSearchCV` لضبط الهايبرباراميترز
- Calibration curve + Brier + مقارنة `CalibratedClassifierCV`
- Confusion matrix + classification report + أفضل threshold لـ F1
- Permutation importance + SHAP
- SMOTE مقابل `class_weight`
- Learning curve + Validation curve
- PCA + RFE
- 🗺️ **Feature Map**: خرائط مكانية للميزات + خريطة أحداث الفيضان ودرجة الخطورة
  (بتتحفظ `feature_map.png` و `feature_map_labels_risk.png`)

### NLP — `FloodRadar_2_NLP_news.ipynb`
الخلايا الأصلية 15 زي ما هي، وفي آخرها **7 خلايا كود إضافية**:
- `GridSearchCV` على TF-IDF + Logistic Regression
- Word2Vec / FastText (متوسط متجهات الكلمات)
- LSTM / GRU / CNN بالـ PyTorch
- Data augmentation (EDA) + back-translation اختياري
- NER عربي بموديل **CAMeL-BERT** لاستخراج الأماكن (LOC)

> ملاحظة: اتعدّل سطر واحد في خلية قديمة (رقم 4) لإضافة `encoding="utf-8"`
> لأن ويندوز كان بيرفض كتابة `text_norm.py` بالعربي. مفيش أي حذف.

### CV — `FloodRadar_3_CV_sentinel1.ipynb`
الخلايا الأصلية 11 زي ما هي، وفي آخرها **7 خلايا كود إضافية**:
- تحسين التباين **CLAHE** + **Sobel** + **Canny** edges
- تجزئة غير supervised بـ **K-means** ومقارنتها بالقاعدة (IoU / Dice)
- خصائص **GLCM + HOG** + مصنّف كلاسيكي (RandomForest / LinearSVC)
- **CNN صغيرة + Data augmentation** (flip / rotate / noise / brightness)
- **Transfer learning**: تشغيل LightUNet المدرّب + Feature maps + مقارنة مع القاعدة
  (بتتحفظ صور: `cv_edges_clahe.png`, `cv_kmeans.png`, `cv_patch_classifiers.png`,
  `cv_augmentation.png`, `cv_unet_vs_rule.png`, `cv_unet_feature_maps.png`)

> ⚠️ مفيش ground-truth masks للأحداث المصرية، فأرقام CV هي **اتفاق مع القاعدة**
> أو **تعلّم من weak labels** — مش دقة حقيقية. الدقة الحقيقية محتاجة Sen1Floods11 (القسم 8).
> خلية LightUNet محتاجة إنترنت (لقراءة VH) + ملف `unet_s1_flood.pt`؛ لو مش متاحين بتتخطى بأمان.

## مهم قبل التشغيل
- **شغّل من فولدر `notebooks`** (الـ bat بيعمل ده تلقائيًا). كده الملفات الناتجة تتكتب جوه `notebooks`
  ومش هتلمس ملفات التطبيق الأصلية.
- **متعمليش نسخ لملفات CV لمجلد `app/data/cv/`** إلا لو عايزة تحدّث أرقام صفحة الـ accuracy.
  النوتبوكات كلها بتكتب في `notebooks` بس، وصفحة الـ accuracy بتقرأ من `app/data` — فبتفضل زي ما هي.
- النوتبوكات بتدوّر على الداتا تلقائيًا في فولدر `data` (عن طريق دالة `find`)، فمش محتاجة تعديل مسارات.
- اختار الـ Kernel: **Python 3 (ipykernel)** — هو بيئة `.venv` نفسها.
- أول تشغيل لخلية **NER** بينزّل موديل CAMeL-BERT (~450MB) من Hugging Face — محتاج إنترنت مرة واحدة.

## وقت التشغيل المتوقع (على لابتوب عادي)
| النوتبوك | الوقت التقريبي | ملاحظات |
|---|---|---|
| `FloodRadar_2_NLP_news` | 5–15 دقيقة | الأخف والأسرع (+الشبكات العصبية دقايق) |
| `FloodRadar_3_CV_sentinel1` | 5–20 دقيقة | **محتاج إنترنت**: بينزّل صور Sentinel-1 من AWS |
| `FloodRadar_1_ML_risk_map` | 25–70 دقيقة | الأثقل (تدريب + بحث + منحنيات + SHAP) |

> أول تشغيل لـ CV بيحمّل بيانات من الإنترنت. لو النت فصل، الخلية هتطلع خطأ ووقف — شغّلها تاني.

## ملاحظات فنية
- خلية `RUN_UNET = False` في نوتبوك CV: تدريب LightUNet كامل كان على Colab ببيانات Sen1Floods11.
  الخلية اللي بعدها بتحمّل الأوزان الجاهزة `unet_s1_flood.pt` (منسوخة جنب النوتبوكات) — محتاجة torch.
- خلية `RUN_BERT = False` في نوتبوك NLP: تجربة AraBERT اختيارية.
- خلية `RUN_BT = False` في إضافات NLP: back-translation اختياري (محتاج `deep-translator` وإنترنت).
- الملفات الناتجة (موديلات/صور/JSON) بتتحفظ جوه فولدر `notebooks`.
- عايزة توقف Jupyter؟ اقفلي نافذة الأوامر أو اضغطي Ctrl+C.

## تشغيل يدوي (بدون bat)
```bat
cd /d "C:\Users\LAPTOP\OneDrive\المستندات\Default Project\FloodRadar\notebooks"
"..\.venv\Scripts\jupyter-lab.exe"
```
> مهم: شغّلي Jupyter من **جوه فولدر `notebooks`** بالظبط (زي ما فوق)، مش بـ `--notebook-dir`،
> لأن اسم المسار فيه مسافة وده بيلخبط Jupyter على ويندوز.
