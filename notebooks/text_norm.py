import re
_DIAC = re.compile(r"[ً-ْـ]")           # tashkeel + tatweel
_OUTLET = re.compile(r"\s+-\s+[^-]{2,45}$")              # trailing " - اليوم السابع" (Google News adds the outlet)
def normalize_ar(t, strip_outlet=True):
    t = str(t)
    if strip_outlet: t = _OUTLET.sub("", t)
    t = _DIAC.sub("", t)
    t = re.sub("[إأآا]", "ا", t); t = t.replace("ى", "ي").replace("ة", "ه")
    t = t.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()

class Pre:                      # picklable preprocessor (a lambda cannot be saved with joblib)
    def __init__(self, strip=True): self.strip = strip
    def __call__(self, t): return normalize_ar(t, self.strip)
