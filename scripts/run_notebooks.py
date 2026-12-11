"""Run the FloodRadar notebooks top to bottom on your machine.

    python scripts/run_notebooks.py nlp          # ~1 min
    python scripts/run_notebooks.py ml           # long: the spatial-CV cell alone took >4 min on a small cloud CPU
    python scripts/run_notebooks.py cv           # needs internet (AWS Sentinel-1 STAC) + rasterio + torch
    python scripts/run_notebooks.py all

Executed copies are written next to the notebooks as *_executed.ipynb (git-ignored). Notebook outputs
(news_classifier.joblib, nlp_classifier_cv.json, export_for_app/ ...) are written into notebooks/ and do NOT
touch app/data; copy them there yourself if you want the app to use a retrained model.
"""
import sys, time
from pathlib import Path
import nbformat
from nbclient import NotebookClient

NB = Path(__file__).resolve().parents[1] / "notebooks"
FILES = {"ml": "FloodRadar_1_ML_risk_map.ipynb", "nlp": "FloodRadar_2_NLP_news.ipynb", "cv": "FloodRadar_3_CV_sentinel1.ipynb"}

def run(key):
    src = NB / FILES[key]
    nb = nbformat.read(src, as_version=4)
    client = NotebookClient(nb, timeout=None, kernel_name="python3", resources={"metadata": {"path": str(NB)}})
    t0 = time.time(); print(f"[{key}] running {src.name} ...", flush=True)
    client.execute()
    out = src.with_name(src.stem + "_executed.ipynb"); nbformat.write(nb, out)
    print(f"[{key}] done in {time.time()-t0:.0f}s -> {out.name}")

if __name__ == "__main__":
    which = sys.argv[1:] or ["all"]
    for k in (FILES if "all" in which else which):
        run(k)
