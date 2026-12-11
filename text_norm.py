import re
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import Normalizer

_DIAC = re.compile(r"[\u064B-\u0652\u0640]")           # tashkeel + tatweel
_OUTLET = re.compile(r"\s+-\s+[^-]{2,45}$")              # trailing " - اليوم السابع"


def normalize_ar(t, strip_outlet=True, keep_qmark=False):
    t = str(t)
    if strip_outlet:
        t = _OUTLET.sub("", t)
    t = _DIAC.sub("", t)
    t = re.sub(r"(?<=[ء-ي])\.(?=[ء-ي])", "", t)
    t = re.sub("[إأآا]", "ا", t).replace("ى", "ي").replace("ة", "ه")
    t = t.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    t = re.sub(r"https?://\S+", " ", t)
    if keep_qmark:
        t = t.replace("؟", " QMARK ").replace("?", " QMARK ")
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


class Pre:
    """Picklable Arabic text preprocessor."""
    def __init__(self, strip=True, keep_qmark=False):
        self.strip = strip
        self.keep_qmark = keep_qmark

    def __call__(self, t):
        return normalize_ar(t, self.strip, self.keep_qmark)


EG_PLACES_NORM = [normalize_ar(x, False) for x in [
    "القاهرة", "الجيزة", "الإسكندرية", "الدقهلية", "البحر الأحمر", "البحيرة", "الفيوم", "الغربية",
    "الإسماعيلية", "المنوفية", "المنيا", "القليوبية", "الوادي الجديد", "السويس", "أسوان", "أسيوط",
    "بني سويف", "بورسعيد", "دمياط", "جنوب سيناء", "شمال سيناء", "سوهاج", "قنا", "كفر الشيخ",
    "مطروح", "الأقصر", "الشرقية", "سانت كاترين", "شرم الشيخ", "دهب", "الغردقة", "سفاجا",
    "مرسى علم", "رأس غارب", "حلايب", "شلاتين", "أبو سمبل", "نخل", "العين السخنة", "السخنة",
    "سيناء", "رأس سدر", "الطور", "طور سيناء", "نويبع", "طابا", "القصير", "الصحراء الشرقية",
    "وادي الرملة", "وادي وثير", "العريش", "أبو زنيمة", "الحسنة", "الزعفرانة", "كوم أمبو", "إدفو",
    "وادي حوضين", "وادي الجمال", "السواحل الشمالية", "الدلتا", "القنطرة", "رأس البر", "بلطيم"
]]
OTHER_COUNTRIES_NORM = [normalize_ar(x, False) for x in [
    "ليبيا", "السودان", "إسرائيل", "تركيا", "الأردن", "السعودية", "اليمن", "غزة",
    "سوريا", "المغرب", "تونس", "الجزائر", "إثيوبيا", "الإثيوبية", "أفريقيا", "الصومال",
    "باكستان", "الهند", "إندونيسيا", "عمان", "الإمارات", "العراق", "الكويت", "البحرين",
    "إيطاليا", "إسبانيا", "أمريكا", "أوروبا", "فلسطين", "لبنان", "غانا", "كوت ديفوار",
    "المكسيك", "البرازيل", "الصين", "نيجيريا", "كينيا", "مكة", "جدة", "الرياض", "تعز"
]]
NILE_POLITICS_NORM = [normalize_ar(x, False) for x in [
    "سد النهضة", "السد الإثيوبي", "النيل الأزرق", "إثيوبيا", "أثيوبيا", "دولتي المصب",
    "التفريغ", "الممر الأوسط", "حصة مصر", "السنة المائية", "فيضان النيل", "نهر النيل"
]]
EVENT_KW = [normalize_ar(x, False) for x in [
    "ضربت", "اجتاحت", "خلفت", "خلف", "غرق", "غارقة", "جرفت", "تسببت", "شهدت", "وفاة", "وفيات",
    "ضحايا", "قتيلا", "أضرار", "انقطاع", "إغلاق", "غلق", "إنقاذ", "انتشال", "انهيار", "تجتاح",
    "تغرق", "تضرر", "محاصرة", "تعطيل الدراسة", "كسح", "رفع آثار", "فتح الطريق", "تضرب", "تداعيات",
    "نزح المياه", "ازالة اثار", "غرقت"
]]
WARNING_KW = [normalize_ar(x, False) for x in [
    "تحذر", "تحذير", "يحذر", "يحذران", "محتملة", "متوقعة", "توقعات", "الأرصاد", "استعداد",
    "استعدادات", "تتجهز", "جاهزية", "رفع درجة", "ترفعان درجة", "طوارئ", "الطوارئ", "منخفض",
    "حالة الطقس", "طقس مصر", "موجة", "مناشدة", "درجات الحرارة", "غدا", "الأيام المقبلة",
    "خلال ساعات", "تستعد", "تطهر", "تحسبا", "خريطة الطقس", "ملامح", "يتفقد", "تتابع اعمال",
    "اعمال الحماية", "سدود الحماية", "برابخ", "مخرات السيول", "تطهر وتزيل"
]]
ANALYSIS_KW = [normalize_ar(x, False) for x in [
    "هل", "كيف", "لماذا", "متى", "تعرف", "أسباب", "دراسة", "الحقيقة", "حقيقة", "بالأرقام",
    "تقرير", "خبير", "خبراء", "قصة", "حكاية", "تحليل", "مقارنة", "تكشف", "ما سر",
    "النينيو", "التغير المناخي", "تغير المناخ", "الحلقة", "كارثة طبيعية", "تاريخ", "وثائقي"
]]


class DomainFeats(BaseEstimator, TransformerMixin):
    """Domain cue features for Arabic flood headlines."""
    def fit(self, X, y=None):
        return self

    def transform(self, X):
        rows = []
        for raw in X:
            s = str(raw)
            t = normalize_ar(s, strip_outlet=True, keep_qmark=False)
            tq = normalize_ar(s, strip_outlet=True, keep_qmark=True)
            has_q = 1.0 if ("؟" in s or "?" in s or "QMARK" in tq) else 0.0
            n_eg_loc = sum(1 for k in EG_PLACES_NORM if k in t)
            n_other = sum(1 for k in OTHER_COUNTRIES_NORM if k in t)
            n_nile = sum(1 for k in NILE_POLITICS_NORM if k in t)
            n_ev = sum(1 for k in EVENT_KW if k in t)
            n_wa = sum(1 for k in WARNING_KW if k in t)
            n_an = sum(1 for k in ANALYSIS_KW if k in t)
            has_egypt = 1.0 if (re.search(r"(?<![ء-ي])[وبلك]?مصر(?![ء-ي])", t) or n_eg_loc > 0) else 0.0
            is_foreign = 1.0 if (n_other > 0 and n_eg_loc == 0) else 0.0
            is_condolence = 1.0 if any(k in t for k in ["تعزي", "تضامنها", "مصر تعزي"]) else 0.0
            is_light_or_offtopic = 1.0 if any(k in t for k in ["امطار خفيفه", "شعاب مرجانيه", "السياحه البيئيه", "احدث اخبار"]) else 0.0
            is_plan_infra = 1.0 if any(k in t for k in ["خزان", "حصاد", "خطه", "مشروعات", "البحيرات الصناعيه", "بحيرات وحواجز"]) else 0.0
            has_num_list = 1.0 if re.match(r"^\s*\d+\s+", t) else 0.0
            rows.append([
                has_q,
                min(n_eg_loc, 3) / 3.0,
                min(n_other, 3) / 3.0,
                min(n_nile, 3) / 3.0,
                min(n_ev, 4) / 4.0,
                min(n_wa, 4) / 4.0,
                min(n_an, 3) / 3.0,
                has_egypt,
                is_foreign,
                is_condolence,
                is_light_or_offtopic,
                is_plan_infra,
                has_num_list,
                min(len(t), 300) / 300.0,
            ])
        return np.array(rows, dtype="float32")


class LSATransformer(BaseEstimator, TransformerMixin):
    """Unsupervised char-ngram LSA fitted on train + unlabelled pool."""
    def __init__(self, extra_texts=None, n_components=40):
        self.extra_texts = extra_texts
        self.n_components = n_components

    def fit(self, X, y=None):
        all_t = list(X) + (list(self.extra_texts) if self.extra_texts is not None else [])
        self.pipe_ = Pipeline([
            ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2,
                                      sublinear_tf=True, preprocessor=Pre(True, False))),
            ("svd", TruncatedSVD(n_components=self.n_components, random_state=42)),
            ("norm", Normalizer()),
        ])
        self.pipe_.fit(all_t)
        return self

    def transform(self, X):
        return self.pipe_.transform(X)
