# تشغيل FloodRadar — خطوات سريعة

## أسهل طريقة (نقرة واحدة)
1. افتح فولدر المشروع:
   `C:\Users\LAPTOP\OneDrive\المستندات\Default Project\FloodRadar`
2. دوس دبل كليك على: **run_app.bat**
3. هيجهّز البيئة تلقائيًا (أول مرة بس) ويفتح المتصفح على:
   **http://127.0.0.1:8000**
4. لإيقاف التطبيق: اقفل نافذة الأوامر أو اضغط Ctrl+C.

## يدويًا (لو حبيت)
```bat
cd /d "C:\Users\LAPTOP\OneDrive\المستندات\Default Project\FloodRadar"
py -3.13 -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
ثم افتح: http://127.0.0.1:8000
وصفحة الدقة: http://127.0.0.1:8000/accuracy

## ملاحظات
- لازم Python 3.11+ (عندك 3.13 ✅). الإصدار 3.9 لا يعمل مع scikit-learn المطلوب.
- أول تشغيل بياخد دقائق لتثبيت المكتبات، بعدها يفتح فورًا.
- التطبيق محلي فقط (127.0.0.1) — مفيش بيانات بتطلع بره جهازك.
