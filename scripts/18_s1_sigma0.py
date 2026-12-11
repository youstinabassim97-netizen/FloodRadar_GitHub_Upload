import os, json, datetime as dt, urllib.request, numpy as np, rasterio, xml.etree.ElementTree as ET
from rasterio.windows import Window
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
os.environ.setdefault("AWS_NO_SIGN_REQUEST", "YES")
STAC = "https://earth-search.aws.element84.com/v1/search"


def http(url):
    if url.startswith("s3://"):
        b, k = url[5:].split("/", 1)
        url = f"https://{b}.s3.amazonaws.com/{k}"
    return urllib.request.urlopen(url, timeout=120).read()


def q(lat, lon, d0, d1, half=0.6):
    body = {"collections": ["sentinel-1-grd"], "bbox": [lon - half, lat - half, lon + half, lat + half],
            "limit": 100, "datetime": f"{d0}T00:00:00Z/{d1}T23:59:59Z"}
    req = urllib.request.Request(STAC, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=90)).get("features", [])


def tod(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).time()


def window(it, lat, lon, half):
    p = it["properties"]; a, _, c, _, e, f = p["proj:transform"][:6]; h, w = p["proj:shape"]
    c0 = int((lon - half - c) / a); c1 = int((lon + half - c) / a)
    ra = (lat + half - f) / e; rb = (lat - half - f) / e
    r0 = int(min(ra, rb)); r1 = int(max(ra, rb))
    if c0 < 0 or r0 < 0 or c1 > w or r1 > h:
        return None
    if (c1 - c0) < 50 or (r1 - r0) < 50:
        return None
    return Window(c0, r0, c1 - c0, r1 - r0)


def calib(it):
    root = ET.fromstring(http(it["assets"]["schema-calibration-vv"]["href"]))
    vecs = []
    for cv in root.iter("calibrationVector"):
        line = int(cv.findtext("line"))
        px = [int(v) for v in cv.findtext("pixel").split()]
        sg = [float(v) for v in cv.findtext("sigmaNought").split()]
        vecs.append((line, np.array(px), np.array(sg)))
    vecs.sort()
    return vecs


def sigma0_db(it, win):
    vecs = calib(it)
    with rasterio.open(it["assets"]["vv"]["href"]) as ds:
        c0 = max(0, min(win.col_off, ds.width - 1)); r0 = max(0, min(win.row_off, ds.height - 1))
        c1 = min(ds.width, win.col_off + win.width); r1 = min(ds.height, win.row_off + win.height)
        if c1 - c0 < 20 or r1 - r0 < 20:
            return np.zeros((0, 0))
        win = Window(c0, r0, c1 - c0, r1 - r0)
        dn = ds.read(1, window=win).astype("float64")
    rows = np.arange(win.row_off, win.row_off + dn.shape[0])
    cols = np.arange(win.col_off, win.col_off + dn.shape[1])
    lines = np.array([v[0] for v in vecs])
    # nearest calibration line for each row
    idx = np.abs(rows[:, None] - lines[None, :]).argmin(axis=1)
    cal = np.empty_like(dn)
    for r in range(dn.shape[0]):
        _, px, sg = vecs[idx[r]]
        cal[r] = np.interp(cols, px, sg)
    s0 = (dn ** 2) / (cal ** 2)
    return 10 * np.log10(np.clip(s0, 1e-8, None))


def med3(a):
    if a.size == 0:
        return a
    from numpy.lib.stride_tricks import sliding_window_view
    p = np.pad(a, 1, mode="reflect")
    v = sliding_window_view(p, (3, 3))
    return np.median(v.reshape(a.shape[0], a.shape[1], 9), axis=2)


cases = [("Sharm El Sheikh", "2023-11-11", 27.864442, 34.295447),
         ("Hurghada", "2016-10-29", 27.222556, 33.830706),
         ("Dahab", "2023-11-11", 28.496363, 34.514565),
         ("Safaga", "2023-11-11", 26.763333, 33.938382),
         ("Marsa Alam", "2023-11-08", 25.069992, 34.893817)]
HALF = 0.06
out = {}
for name, ev, lat, lon in cases:
    evd = dt.date.fromisoformat(ev)
    pre = q(lat, lon, str(evd - dt.timedelta(days=40)), str(evd - dt.timedelta(days=1)))
    post = q(lat, lon, ev, str(evd + dt.timedelta(days=25)))
    cand = []
    for pi in pre:
        tp = tod(pi["properties"]["datetime"])
        for qi in post:
            tq = tod(qi["properties"]["datetime"])
            dm = abs((tq.hour * 60 + tq.minute) - (tp.hour * 60 + tp.minute))
            if dm > 20:
                continue
            gap = (dt.date.fromisoformat(qi["properties"]["datetime"][:10]) - evd).days
            cand.append((dm * 2 + gap, pi, qi, gap))
    cand.sort(key=lambda c: c[0])
    best = None
    for c in cand:
        if window(c[1], lat, lon, HALF) is not None and window(c[2], lat, lon, HALF) is not None:
            best = c; break
    if not best:
        out[name] = {"err": "no same-pass pair"}; print(name, "none"); continue
    _, pi, qi, gap = best
    wa = window(pi, lat, lon, HALF); wb = window(qi, lat, lon, HALF)
    if wa is None or wb is None:
        out[name] = {"err": "outside scene"}; print(name, "outside"); continue
    A = med3(sigma0_db(pi, wa)); B = med3(sigma0_db(qi, wb))
    if A.size == 0 or B.size == 0:
        out[name] = {"err": "empty read"}; print(name, "empty read"); continue
    n = min(A.shape[0], B.shape[0]); m = min(A.shape[1], B.shape[1]); A = A[:n, :m]; B = B[:n, :m]
    r = B - A
    land = A > -18
    wet = (B < -15) & (r < -3) & land
    from scipy import ndimage as ndi
    wet = ndi.binary_opening(wet, np.ones((3, 3)))
    wet = ndi.binary_closing(wet, np.ones((5, 5))) & land
    lab, nlab = ndi.label(wet)
    if nlab:
        sizes = ndi.sum(wet, lab, range(1, nlab + 1))
        wet = np.isin(lab, 1 + np.where(sizes >= 40)[0])
    if abs(float(np.median(A)) - float(np.median(B))) > 3:
        out[name] = dict(err="radiometric mismatch", pre_median=round(float(np.median(A)), 2),
                         post_median=round(float(np.median(B)), 2), pre_id=pi["id"], post_id=qi["id"])
        print(name, "skip: radiometric mismatch", out[name]); continue
    out[name] = dict(pre=pi["properties"]["datetime"][:19], post=qi["properties"]["datetime"][:19], days_after=int(gap),
                     land_px=int(land.sum()), flood_px=int(wet.sum()),
                     pct_flood=round(100 * float(wet.sum()) / max(int(land.sum()), 1), 3),
                     pre_sigma0_median=round(float(np.median(A)), 2), post_sigma0_median=round(float(np.median(B)), 2),
                     pre_id=pi["id"], post_id=qi["id"])
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.4))
    ax[0].imshow(A, cmap="Greys_r", vmin=-28, vmax=-2); ax[0].set_title(f"before {out[name]['pre'][:10]}", fontsize=9)
    ax[1].imshow(B, cmap="Greys_r", vmin=-28, vmax=-2); ax[1].set_title(f"after {out[name]['post'][:10]}", fontsize=9)
    ax[2].imshow(B, cmap="Greys_r", vmin=-28, vmax=-2)
    ax[2].imshow(np.where(wet, 1, np.nan), cmap="autumn", alpha=0.6)
    ax[2].set_title(f"new water: {out[name]['pct_flood']}% of land pixels", fontsize=9)
    for a_ in ax:
        a_.axis("off")
    fig.suptitle(f"Sentinel-1 sigma0 VV {name}, same pass, speckle-filtered, {gap} d after event", fontsize=10)
    fig.tight_layout(); fig.savefig(f"cv/s1/s0_{name.lower().replace(' ', '_')}.png", dpi=130); plt.close(fig)
    print(name, out[name])
json.dump(out, open("cv/s1/s1_sigma0_masks.json", "w"), indent=1)
