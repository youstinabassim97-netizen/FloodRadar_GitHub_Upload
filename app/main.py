import asyncio, json, os, sqlite3, tempfile, time
from pathlib import Path
import numpy as np, pandas as pd, joblib, requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .nlp_rules import extract, PLACE_COORDS

BASE = Path(__file__).parent
DATA = BASE / "data"
DB = os.environ.get("FLOODRADAR_DB", str(Path(os.environ.get("FLOODRADAR_STATE", tempfile.gettempdir())) / "news.db"))
INTERVAL = int(os.environ.get("FETCH_INTERVAL_MIN", "60"))
CFG = dict(
    queries=[q for q in os.environ.get("NEWS_QUERIES", "سيول مصر;أمطار غزيرة سيناء;سيول البحر الأحمر;فيضان وادي مصر").split(";") if q],
    rss_urls=[u for u in os.environ.get("EXTRA_RSS_URLS", "").split(";") if u],
    gdelt=os.environ.get("ENABLE_GDELT", "1") == "1")
os.makedirs(os.path.dirname(DB), exist_ok=True)
LIVE = os.environ.get("ENABLE_LIVE_FETCH", "1") == "1"

app = FastAPI(title="FloodRadar", version="2.0")
G = np.load(DATA / "risk_grid.npz")
CLF = joblib.load(DATA / "news_classifier.joblib")
EVENTS_DF = pd.read_csv(DATA / "flood_inventory.csv").fillna("")
try:
    with open(DATA / "cv" / "s1_summary.json", encoding="utf-8") as _f:
        CV_SITES = {x["site"] for x in json.load(_f)}
except Exception:
    CV_SITES = set()
KINDS = {"E": "event", "W": "warning", "A": "analysis", "O": "other"}
state = {"last_fetch": None, "last_error": None, "last_new": 0}
_FORECAST_CACHE = {}  # (round(lat, 2), round(lon, 2)) -> (ts, payload)
_CACHE_TTL_SEC = 1800


def db():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS news(url TEXT, title TEXT PRIMARY KEY, source TEXT, published TEXT,
                 kind TEXT, place TEXT, in_egypt INTEGER, added REAL)""")
    return c


def lookup_risk(lat, lon):
    if lat is None or lon is None:
        return None
    r = int((float(lat) - float(G["lat0"])) / 0.01)
    c = int((float(lon) - float(G["lon0"])) / 0.01)
    if not (0 <= r < G["mask"].shape[0] and 0 <= c < G["mask"].shape[1]) or not G["mask"][r, c]:
        return None
    pct = round(float(G["pct"][r, c]) / 255 * 100, 1)
    band = "high" if pct >= 90 else "medium" if pct >= 70 else "low"
    pop_val = round(float(G["pop"][r, c]), 1) if "pop" in G else None
    return dict(
        risk_percentile=pct,
        band=band,
        model_score=round(float(G["prob"][r, c]), 3),
        hand_m=round(float(G["hand"][r, c]), 1),
        dist_channel_km=round(float(G["chan"][r, c]), 2),
        pop_2020_km2=pop_val,
    )


def classify(item, pred_kind=None):
    ex = extract(item["title"])
    raw_kind = pred_kind if pred_kind is not None else CLF.predict([item["title"]])[0]
    kind = KINDS[raw_kind]
    return (item["url"], item["title"], item["source"], item["published"], kind, ex["place"], int(ex["in_egypt"]), time.time())


def ingest(items):
    valid = [it for it in items if it.get("title")]
    if not valid:
        return 0
    c = db(); n = 0
    existing = {r[0] for r in c.execute("SELECT title FROM news").fetchall()}
    fresh = [it for it in valid if it["title"] not in existing]
    if not fresh:
        c.close()
        return 0
    preds = CLF.predict([it["title"] for it in fresh])
    for it, pk in zip(fresh, preds):
        try:
            c.execute("INSERT INTO news VALUES (?,?,?,?,?,?,?,?)", classify(it, pk)); n += 1
        except sqlite3.IntegrityError:
            pass
    c.commit(); c.close(); return n


def fetch_all():
    from ingest import default_adapters
    total, errs = 0, []
    for a in default_adapters(CFG):
        if not a.enabled:
            continue
        try:
            total += ingest(a.fetch())
        except Exception as e:
            errs.append(f"{a.name}: {type(e).__name__}")
    state.update(last_fetch=time.strftime("%Y-%m-%d %H:%M:%S"), last_new=total, last_error="; ".join(errs) or None)


async def loop():
    while True:
        await asyncio.to_thread(fetch_all)
        await asyncio.sleep(INTERVAL * 60)


def init_db():
    c = db()
    empty = c.execute("SELECT count(*) FROM news").fetchone()[0] == 0
    c.commit()
    c.close()
    if empty:
        seed = pd.read_csv(DATA / "seed_headlines.csv").drop_duplicates("title")
        ingest([dict(title=r.title, url=r.url, source=str(r.source), published=str(r.date)) for r in seed.itertuples()])


@app.on_event("startup")
async def start():
    init_db()
    if LIVE:
        asyncio.create_task(loop())


@app.get("/api/health")
def health():
    return {"ok": True, "live_fetch": LIVE, **state}


@app.post("/api/news/refresh")
def refresh_news():
    if not LIVE:
        return {"ok": False, "live_fetch": False, "note": "Live fetch disabled", **state}
    fetch_all()
    return {"ok": True, "live_fetch": True, **state}


@app.get("/api/risk/point")
def risk_point(lat: float, lon: float):
    rk = lookup_risk(lat, lon)
    if rk is None:
        raise HTTPException(404, "outside the study area (Sinai / Eastern Desert / Red Sea coast / Nile valley sample)")
    d2 = (EVENTS_DF["lat"].astype(float) - lat) ** 2 + (EVENTS_DF["lon"].astype(float) - lon) ** 2
    nearby_ev = int((d2 <= 0.15 ** 2).sum())
    return dict(
        lat=lat,
        lon=lon,
        nearby_historical_events=nearby_ev,
        **rk,
        note="Relative susceptibility (percentile within the study area), not a probability of flooding on a given day.",
    )


def _fetch_open_meteo(lat: float, lon: float):
    key = (round(lat, 2), round(lon, 2))
    now = time.time()
    cached = _FORECAST_CACHE.get(key)
    if cached and (now - cached[0]) < _CACHE_TTL_SEC:
        return cached[1]
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": round(lat, 4),
        "longitude": round(lon, 4),
        "daily": "precipitation_sum,rain_sum,precipitation_probability_max",
        "forecast_days": 7,
        "timezone": "Africa/Cairo",
    }
    r = requests.get(url, params=params, timeout=6)
    r.raise_for_status()
    daily = r.json().get("daily", {})
    dates = daily.get("time", [])
    precip = [float(x or 0.0) for x in daily.get("precipitation_sum", [])]
    prob_max = [int(x or 0) for x in daily.get("precipitation_probability_max", [])]
    days = [dict(date=d, precip_mm=round(p, 1), precip_prob_pct=pr) for d, p, pr in zip(dates, precip, prob_max)]
    payload = dict(
        source="Open-Meteo (ECMWF/ICON ~10 km)",
        max_daily_rain_mm=round(max(precip, default=0.0), 1),
        sum_7d_rain_mm=round(sum(precip), 1),
        days=days,
    )
    _FORECAST_CACHE[key] = (now, payload)
    return payload


@app.get("/api/risk/forecast")
def risk_forecast(lat: float, lon: float):
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(400, "invalid coordinates")
    rk = lookup_risk(lat, lon)
    out = dict(
        lat=lat,
        lon=lon,
        in_study_area=rk is not None,
        static_risk=rk,
        live_weather_available=False,
        dynamic_alert="unknown" if rk is None else rk["band"],
        disclaimer="Experimental overlay: combines static ML topographic susceptibility with live Open-Meteo 7-day forecast; NOT trained on daily storm runoff labels.",
    )
    if not LIVE:
        out["weather_note"] = "Live fetch disabled (ENABLE_LIVE_FETCH=0)"
        return out
    try:
        fc = _fetch_open_meteo(lat, lon)
        out["live_weather_available"] = True
        out["forecast"] = fc
        mx = fc["max_daily_rain_mm"]
        pct = rk["risk_percentile"] if rk else 50.0
        if mx >= 20.0 or (mx >= 8.0 and pct >= 85.0):
            out["dynamic_alert"] = "high_watch"
        elif mx >= 5.0 or (mx >= 2.0 and pct >= 70.0):
            out["dynamic_alert"] = "watch"
        else:
            out["dynamic_alert"] = "quiet"
    except Exception as e:
        out["weather_note"] = f"Live forecast unavailable ({type(e).__name__})"
    return out


@app.get("/api/risk/overlay")
def overlay():
    H, W = G["mask"].shape
    return dict(lat0=float(G["lat0"]), lon0=float(G["lon0"]), res=0.01, rows=H, cols=W)


@app.get("/api/events")
def events():
    return EVENTS_DF.to_dict("records")


@app.get("/api/news/extract")
def nlp_extract_endpoint(title: str):
    ex = extract(title)
    pred = CLF.predict([title])[0]
    rk = lookup_risk(ex["lat"], ex["lon"]) if ex["lat"] is not None else None
    return dict(title=title, ml_kind=KINDS[pred], **ex, risk=rk)


@app.get("/api/news")
def news(kind: str = "", egypt_only: int = 1, limit: int = 60):
    q, a = "SELECT url,title,source,published,kind,place,in_egypt FROM news WHERE 1=1", []
    if kind:
        q += " AND kind=?"; a.append(kind)
    else:
        q += " AND kind!='other'"
    if egypt_only:
        q += " AND in_egypt=1"
    q += " ORDER BY added DESC, rowid DESC LIMIT ?"; a.append(limit)
    c = db(); rows = c.execute(q, a).fetchall()
    counts = dict(c.execute("SELECT kind,count(*) FROM news GROUP BY kind").fetchall()); c.close()

    items = []
    for r in rows:
        item = dict(zip("url title source published kind place in_egypt".split(), r))
        # Re-resolve place/coordinates cleanly so existing DB rows gain geo + risk links
        ex = extract(item["title"])
        place = item["place"] or ex["place"]
        coords = PLACE_COORDS.get(place) if place else None
        lat = coords[0] if coords else ex["lat"]
        lon = coords[1] if coords else ex["lon"]
        rk = lookup_risk(lat, lon) if lat is not None else None
        item["place"] = place
        item["lat"] = lat
        item["lon"] = lon
        item["risk_percentile"] = rk["risk_percentile"] if rk else None
        item["risk_band"] = rk["band"] if rk else None
        item["cv_monitored"] = place in CV_SITES if place else False
        items.append(item)
    return dict(counts=counts, items=items)


@app.get("/api/accuracy")
def accuracy():
    with open(DATA / "nlp_classifier_cv.json", encoding="utf-8") as f:
        nlp = json.load(f)
    with open(DATA / "cv" / "s1_summary.json", encoding="utf-8") as f:
        cv = json.load(f)
    if (DATA / "model_metrics.json").exists():
        with open(DATA / "model_metrics.json", encoding="utf-8") as f:
            ml = json.load(f)
    else:   # v1 files
        with open(DATA / "risk_metrics_fullgrid.json", encoding="utf-8") as f:
            ml = json.load(f)
        with open(DATA / "leakage_ablation.json", encoding="utf-8") as f:
            ml["ablation"] = json.load(f)
    cmp_path = DATA / "cv" / "cv_method_comparison.csv"
    cvm = pd.read_csv(cmp_path).to_dict("records") if cmp_path.exists() else []
    bench_path = DATA / "cv_metrics.json"
    if bench_path.exists():
        with open(bench_path, encoding="utf-8") as f:
            bench = json.load(f)
    else:
        bench = {}
    return dict(ml=ml, nlp=nlp, cv=cv, cv_methods=cvm, cv_bench=bench)


app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
app.mount("/data", StaticFiles(directory=DATA), name="data")


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/accuracy")
def acc_page():
    return FileResponse(BASE / "static" / "accuracy.html")
