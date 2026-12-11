#!/usr/bin/env python3
"""Arabic flood headline extractor: place + coordinates + report type (with Arabic normalization)."""
import re

_DIAC = re.compile(r"[\u064B-\u0652\u0640]")


def _norm(s):
    s = _DIAC.sub("", str(s))
    s = re.sub(r"(?<=[ء-ي])\.(?=[ء-ي])", "", s)
    s = re.sub("[إأآا]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    return s


GOVS = {
    "القاهرة": "Cairo", "الجيزة": "Giza", "الإسكندرية": "Alexandria", "الدقهلية": "Dakahlia",
    "البحر الأحمر": "Red Sea", "البحيرة": "Beheira", "الفيوم": "Fayoum", "الغربية": "Gharbia",
    "الإسماعيلية": "Ismailia", "المنوفية": "Menoufia", "المنيا": "Minya", "القليوبية": "Qalyubia",
    "الوادي الجديد": "New Valley", "السويس": "Suez", "أسوان": "Aswan", "أسيوط": "Asyut",
    "بني سويف": "Beni Suef", "بورسعيد": "Port Said", "دمياط": "Damietta", "جنوب سيناء": "South Sinai",
    "شمال سيناء": "North Sinai", "سوهاج": "Sohag", "قنا": "Qena", "كفر الشيخ": "Kafr El Sheikh",
    "مطروح": "Matrouh", "الأقصر": "Luxor", "الشرقية": "Sharqia",
}
PLACES = {
    "سانت كاترين": "Saint Catherine", "شرم الشيخ": "Sharm El Sheikh", "دهب": "Dahab",
    "الغردقة": "Hurghada", "سفاجا": "Safaga", "مرسى علم": "Marsa Alam", "رأس غارب": "Ras Gharib",
    "حلايب": "Halayeb", "شلاتين": "Shalateen", "أبو سمبل": "Abu Simbel", "نخل": "Nakhl",
    "العين السخنة": "Ain Sokhna", "السخنة": "Ain Sokhna", "سيناء": "Sinai", "رأس سدر": "Ras Sedr",
    "الطور": "El Tor", "طور سيناء": "El Tor", "نويبع": "Nuweiba", "طابا": "Taba", "القصير": "El Quseir",
    "الصحراء الشرقية": "Eastern Desert", "وادي الرملة": "Wadi El Ramla", "وادي وثير": "Wadi Watir",
    "العريش": "El Arish", "الشيخ زويد": "Sheikh Zuweid", "رفح": "Rafah", "بئر العبد": "Bir El Abd",
    "الحسنة": "El Hasana", "أبو زنيمة": "Abu Zenima", "أبو رديس": "Abu Rudeis",
    "الزعفرانة": "Zaafarana", "كوم أمبو": "Kom Ombo", "إدفو": "Edfu",
    "وادي حوضين": "Wadi Hodin", "وادي الجمال": "Wadi El Gemal", "وادي فيران": "Wadi Feiran",
    "الخارجة": "Kharga", "الداخلة": "Dakhla", "سيوة": "Siwa", "الساحل الشمالي": "North Coast",
    "القنطرة": "Qantara", "رأس البر": "Ras El Bar", "بلطيم": "Baltim",
    "العاشر من رمضان": "10th of Ramadan", "الشروق": "El Shorouk", "رأس بناس": "Ras Banas",
}
# Verified coordinates (matching flood_inventory.csv where present, plus Egypt governorates/towns)
PLACE_COORDS = {
    "Saint Catherine": (28.567508, 33.953561),
    "Sharm El Sheikh": (27.864442, 34.295447),
    "Dahab": (28.496363, 34.514565),
    "Hurghada": (27.222556, 33.830706),
    "Safaga": (26.763333, 33.938382),
    "Marsa Alam": (25.069992, 34.893817),
    "Ras Gharib": (28.359444, 33.077778),
    "Halayeb": (22.165646, 36.673075),
    "Shalateen": (23.106183, 35.563942),
    "Abu Simbel": (22.337120, 31.625797),
    "Nakhl": (29.911454, 33.745987),
    "Ain Sokhna": (29.639610, 32.305741),
    "Sinai": (29.500000, 33.800000),
    "South Sinai": (28.567508, 33.953561),
    "North Sinai": (30.600000, 33.600000),
    "Ras Sedr": (29.596071, 32.729284),
    "El Tor": (28.241680, 33.622200),
    "Nuweiba": (29.035000, 34.661667),
    "Taba": (29.492821, 34.892366),
    "El Quseir": (26.104836, 34.279764),
    "Eastern Desert": (27.000000, 33.000000),
    "Wadi El Ramla": (29.850000, 32.350000),
    "Wadi Watir": (29.035000, 34.661667),
    "El Arish": (31.123641, 33.798352),
    "Sheikh Zuweid": (31.212000, 34.111000),
    "Rafah": (31.281000, 34.241000),
    "Bir El Abd": (31.018000, 33.010000),
    "El Hasana": (30.460000, 33.790000),
    "Abu Zenima": (29.046000, 33.101000),
    "Abu Rudeis": (28.894000, 33.185000),
    "Zaafarana": (29.112000, 32.651000),
    "Kom Ombo": (24.476248, 32.949523),
    "Edfu": (24.980278, 32.874722),
    "Wadi Hodin": (23.080000, 35.400000),
    "Wadi El Gemal": (24.650000, 35.090000),
    "Wadi Feiran": (28.716000, 33.617000),
    "Red Sea": (26.763333, 33.938382),
    "Aswan": (24.091071, 32.897306),
    "Sohag": (26.762463, 32.090994),
    "Qena": (26.240827, 32.908424),
    "Luxor": (25.702096, 32.647186),
    "Suez": (29.974498, 32.537086),
    "Ismailia": (30.604378, 32.277083),
    "Asyut": (27.183282, 31.185384),
    "Port Said": (31.265300, 32.301900),
    "Cairo": (30.044400, 31.235700),
    "Giza": (30.013100, 31.208900),
    "Alexandria": (31.200100, 29.918700),
    "Matrouh": (31.354300, 27.237300),
    "Minya": (28.109900, 30.750300),
    "Beni Suef": (29.066100, 31.099400),
    "Fayoum": (29.308400, 30.842800),
    "Qantara": (30.850000, 32.310000),
    "10th of Ramadan": (30.299000, 31.741000),
    "El Shorouk": (30.145000, 31.628000),
    "Ras Banas": (23.940000, 35.480000),
}
OTHER_COUNTRIES = {
    "ليبيا": "Libya", "السودان": "Sudan", "إسرائيل": "Israel", "تركيا": "Turkey",
    "الأردن": "Jordan", "السعودية": "Saudi Arabia", "اليمن": "Yemen", "غزة": "Gaza",
    "سوريا": "Syria", "المغرب": "Morocco", "تونس": "Tunisia", "الجزائر": "Algeria",
    "إثيوبيا": "Ethiopia", "العراق": "Iraq", "عمان": "Oman", "الإمارات": "UAE",
    "الصومال": "Somalia", "باكستان": "Pakistan", "الهند": "India", "غانا": "Ghana",
    "كوت ديفوار": "Ivory Coast", "فلسطين": "Palestine", "لبنان": "Lebanon",
}
EVENT = [
    "ضربت", "اجتاحت", "خلفت", "خلف", "غرق", "جرفت", "تسببت", "شهدت", "وفاة", "وفيات", "ضحايا",
    "أضرار", "انقطاع", "إغلاق", "غلق", "إنقاذ", "انتشال", "انهيار", "تجتاح", "تغرق", "تضرر", "محاصرة",
    "سيول جارفة", "سيول عارمة", "أمطار غزيرة", "تضرب", "تداعيات", "نزح المياه",
]
WARNING = [
    "تحذر", "تحذير", "يحذر", "محتملة", "متوقعة", "توقعات", "الأرصاد", "استعداد", "استعدادات",
    "منخفض", "حالة الطقس", "تتكرر", "موجة", "مناشدة", "درجات الحرارة", "طقس", "بيان", "موسم",
    "رفع درجة", "طوارئ", "يتفقد", "تتجهز", "برابخ", "أعمال الحماية",
]
ANALYSIS = [
    "هل", "كيف", "لماذا", "تعرف", "أسباب", "دراسة", "الحقيقة", "حقيقة", "بالأرقام",
    "تقرير", "خبير", "قصة", "حكاية", "تحليل", "الحلقة", "النينيو",
]

_GOVS_N = [(_norm(k), v) for k, v in GOVS.items()]
_PLACES_N = [(_norm(k), v) for k, v in PLACES.items()]
_OTHER_N = [(_norm(k), v) for k, v in OTHER_COUNTRIES.items()]
_EVENT_N = [_norm(k) for k in EVENT]
_WARN_N = [_norm(k) for k in WARNING]
_ANAL_N = [_norm(k) for k in ANALYSIS]
_FLOOD_N = [_norm(k) for k in ["سيول", "فيضان", "فيضانات", "امطار غزيره", "السيول"]]


def extract(title):
    t = _norm(title)
    gov = next((v for k, v in _GOVS_N if k in t), None)
    place = next((v for k, v in _PLACES_N if k in t), None)
    other = next((v for k, v in _OTHER_N if k in t), None)
    has_eg_word = bool(re.search(r"(?<![ء-ي])[وبلك]?مصر(?![ء-ي])", t))
    local_hit = (place or gov) is not None
    # Foreign flood condolences or foreign dam politics without a local Egyptian place are not Egypt floods
    is_condolence = ("تعزي" in t or "تضامن" in t or ("تل ابيب" in t and not local_hit)) and not local_hit
    has_eg = (has_eg_word or local_hit) and not is_condolence
    if other is not None and not local_hit and not has_eg_word:
        has_eg = False
    if other is not None and other in ("Israel", "Palestine", "Gaza") and not local_hit and ("تل ابيب" in t or "غزه" in t or "اسرائيل" in t):
        has_eg = False

    n_ev = sum(1 for k in _EVENT_N if k in t)
    n_wa = sum(1 for k in _WARN_N if k in t)
    n_an = sum(1 for k in _ANAL_N if k in t)
    flood_word = any(k in t for k in _FLOOD_N)
    if n_an >= 1 and n_an >= n_ev:
        kind = "analysis"
    elif n_wa >= 1 and n_wa >= n_ev:
        kind = "warning"
    elif n_ev >= 1 or flood_word:
        kind = "event"
    else:
        kind = "other"

    resolved = place or gov or ("Egypt (national)" if has_eg else (other or None))
    coords = PLACE_COORDS.get(resolved) if resolved else None
    return dict(
        place=resolved,
        place_is_local=local_hit,
        kind=kind,
        other_country=other,
        in_egypt=has_eg,
        lat=coords[0] if coords else None,
        lon=coords[1] if coords else None,
    )
