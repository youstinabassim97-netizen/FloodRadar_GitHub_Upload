# Licences and issues to settle before selling

Not legal advice. Check each item before a commercial launch.

## Data
| Source | Used for | Licence / terms | Action |
|---|---|---|---|
| Copernicus GLO-30 DEM | terrain features | Copernicus free, full and open; attribution required | credit "Contains Copernicus data" |
| HydroSHEDS v1 | flow accumulation, channels | CC BY 4.0 for HydroSHEDS products (verify the exact product page) | attribution |
| SoilGrids 2.0 | soil | CC BY 4.0 | attribution |
| ESA WorldCover 2021 | land cover | CC BY 4.0 | attribution |
| NASA POWER | rainfall climatology | NASA open data, acknowledge POWER | acknowledgement |
| Natural Earth | boundaries | public domain | none |
| Sentinel-1 (Element84 STAC, open AWS bucket) | CV module | Copernicus Sentinel data terms: free, commercial use allowed with attribution | credit "Contains modified Copernicus Sentinel data" |
| Flood inventory (HCSR report, DPRI Kyoto 2015, Dartmouth Flood Observatory, GLIDE/HDX, press) | labels | mixed. Facts (date, place) are low risk, but each source has its own terms. Dartmouth and press were used as facts only | review each; cite sources; do not ship their text |
| OSM Nominatim | geocoding of event place names (one-time, cached) | usage policy: max 1 request/s, identify your app, no bulk or commercial heavy use; OSM data is ODbL (attribution) | for production geocoding use a paid provider or self-host |

## Label provenance (state this to any buyer)
- ML risk labels: 62 flood-event points buffered into positive cells. They record where floods were reported,
  not the flooded area. Metrics therefore measure agreement with reported locations.
- NLP labels: 420 Arabic headlines labelled by one AI annotator in two passes (120 + 300). No human review yet.
  The held-out 105-row test set was never used for training, tuning or self-training.
- CV: no ground-truth masks. Only an event-versus-dry-control comparison, which is why the numbers are stated
  as flagged-area ratios rather than IoU or F1.

## News
- Google News RSS is for personal/feed-reader use. Its terms do not clearly permit commercial redistribution or
  heavy automated use. For a product, use outlet RSS feeds that allow it, or a licensed news API.
- Headlines and links are shown, not article text. Headlines can still be copyrighted in some cases. Link out, do not copy.
- Each outlet has its own terms (Al-Ahram, Youm7, Masrawy, Al Arabiya). Ask for permission for commercial display.
- GDELT: free, cite GDELT, limit 1 request per 5 s. In testing it returned HTTP 429 once and no Arabic results for a short query. Treat it as unproven here.

## Social media
- Scraping X, Facebook or Instagram breaks their terms. Do not do it.
- X API: recent search needs a paid tier. Pricing changes, check the current page. Redistribution of post text is restricted.
- Meta: no public keyword search API. Content Library is for approved researchers.
- Telegram public channels via the official API are the most practical social source. Check channel owners' terms.
- Arabic tweets for research exist only as ID lists that need paid hydration.
- Adapter slot exists (`ingest/social.py`) but nothing is connected.

## Questions a buyer will ask
1. Accuracy on real flood extents? Not measured. Labels are 72 documented events at 35 places, buffered into 6,785 positive
   cells (2.33% of 291,629), so metrics measure agreement with recorded flood locations. Honest score with 5-fold
   0.5-degree spatial-block CV and no lat/lon features: whole-grid OOF ROC-AUC 0.8381 (fold mean 0.839 +/- 0.052),
   PR-AUC 0.1807 at a 2.33% base rate, shuffled-labels check 0.492. Top 10% of cells by risk contain 57.9% of the positive cells.
2. Is it a forecast? No. It is a static susceptibility map. It does not use live rainfall, so it cannot warn of a coming storm.
   Next step: connect a rainfall forecast (e.g. GPM IMERG / ECMWF open data) to trigger alerts.
3. Satellite detection? Weak. One event (Sharm El Sheikh, Nov 2023) flags 3.34% of land against a 0.89% mean over
   four dry control dates (3.8x), but the worst control reaches 3.05% (1.1x) and no method in the notebook separates
   the event from it. 6-12 day revisit, floods end in hours, no ground truth. Needs labelled flood masks
   (On the global Sen1Floods11 benchmark, not Egypt, the LightUNet + HGB ensemble reaches test micro-IoU 0.6368 / F1 0.7781.)
4. News classifier? 420 gold labels from a single AI annotator; a 100-headline human check gives 77.0% raw agreement and
   Cohen's kappa 0.646. Held-out 105-headline test of the final TF-IDF + domain features + LSA soft ensemble: 0.819 accuracy /
   0.741 macro-F1 (keyword-rules baseline 0.571). Per-class F1 against the human check: E 0.86, O 0.84, W 0.56, A 0.40,
   so the rare classes (warnings, analysis) are weak. Place extraction is a dictionary of governorates and towns.
5. Liability: do not market it as a safety or early-warning system without validation and a disclaimer.
6. Security: no authentication, no rate limiting, SQLite storage. Fine for a demo, add auth and a real DB for customers.
