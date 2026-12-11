@echo off
chcp 65001 >nul
set "ROOT=%~dp0"

if not exist "%ROOT%.venv\Scripts\jupyter-lab.exe" (
  echo [1/3] Installing JupyterLab + notebook libraries ^(first run only^)...
  "%ROOT%.venv\Scripts\python.exe" -m pip install jupyterlab nbconvert ipykernel matplotlib scipy rasterio httpx
  "%ROOT%.venv\Scripts\python.exe" -m pip install torch --index-url https://download.pytorch.org/whl/cpu
)

"%ROOT%.venv\Scripts\python.exe" -c "import gensim, transformers, shap, imblearn, skimage" 2>nul
if errorlevel 1 (
  echo [2/3] Installing NLP / CV / course extras...
  "%ROOT%.venv\Scripts\python.exe" -m pip install gensim transformers shap imbalanced-learn scikit-image
)

echo.
echo   JupyterLab:  http://127.0.0.1:8888/lab
echo   Notebooks:   %ROOT%notebooks
echo   Stop:        Ctrl+C in this window
echo.

rem JupyterLab must start INSIDE the notebooks folder (the project path contains a space;
rem --notebook-dir misbehaves with it on Windows).
cd /d "%ROOT%notebooks"
start "" cmd /c "timeout /t 6 >nul & start http://127.0.0.1:8888/lab"
"%ROOT%.venv\Scripts\jupyter-lab.exe" --no-browser --IdentityProvider.token= --ServerApp.ip=127.0.0.1 --ServerApp.port=8888
pause
