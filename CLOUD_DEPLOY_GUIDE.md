# دليل نشر «استوديو إعلانات PRO» على الإنترنت ومشاركته مع أصدقائك

لديك طريقتان جاهزتان لمشاركة التطبيق عبر رابط **`https://`** يعمل من أي هاتف أو حاسوب في العالم:

---

## الطريقة 1: النشر السحابي الدائم 24/7 (Render أو Railway — الموصى بها)

تم تجهيز كافة الملفات اللازمة تلقائياً:
- [Dockerfile](file:///d:/view/store_ad_studio/Dockerfile) (Chromium + FFmpeg + خطوط عربية + Gunicorn آمن بخيط متزامن `--workers 1 --threads 4`).
- [render.yaml](file:///d:/view/store_ad_studio/render.yaml) (إعداد Render بضغطة زر).
- [railway.json](file:///d:/view/store_ad_studio/railway.json) (إعداد Railway بضغطة زر).
- [.gitignore](file:///d:/view/store_ad_studio/.gitignore) و[.dockerignore](file:///d:/view/store_ad_studio/.dockerignore) (يحميان مفاتيحك الشخصية في `config.json` من الرفع).

### الخطوات على Render (أو Railway):
1. ارفع مجلد `d:\view\store_ad_studio` إلى مستودع جديد على **GitHub** (تأكد أن `config.json` لا يُرفع — محمي بـ `.gitignore`).
2. سجّل دخولاً في **render.com** (أو **railway.app**) واختر **New Web Service / Blueprint** وربط مستودع GitHub.
3. سيقرأ المنصة ملف `render.yaml` أو `Dockerfile` تلقائياً، وتتحقق من الصحة عبر `/api/health`.
4. (اختياري) من تبويب **Environment Variables** أضف مفاتيحك إن أردت:
   - `GEMINI_API_KEY`
   - `PIXABAY_API_KEY`
5. بعد اكتمال البناء، ستحصل على رابط عام مثل:  
   `https://store-ad-studio-pro.onrender.com`  
   أرسله لأصدقائك — ويمكنهم فتحه وتثبيته مباشرة كتطبيق موبايل (**إضافة إلى الشاشة الرئيسية**)!

---

## الطريقة 2: مشاركة فورية مجانية خلال دقيقة من حاسوبك (Cloudflare Quick Tunnel)

إذا أردت تجربة التطبيق مع أصدقائك **الآن فوراً** بدون رفع للسحابة (ما دام حاسوبك والخادم يعملان):
1. حمّل أداة `cloudflared.exe` المجانية من موقع Cloudflare وضعها بجانب المشروع (أو ثبّتها بـ `winget install Cloudflare.cloudflared`).
2. شغّل [share_online_tunnel.bat](file:///d:/view/store_ad_studio/share_online_tunnel.bat).
3. سيظهر لك رابط عام آمن ينتهي بـ `trycloudflare.com` — انسخه وأرسله لأصدقائك على واتساب!

---

## التحقق من حماية القرص والأمان
- يتم تلقائياً تنظيف الفيديوهات المؤقتة القديمة (`_cleanup_old_outputs`) عند تجاوز `30` ملفاً أو `12` ساعة حتى لا تمتلئ مساحة الخادم السحابي.
- مفاتيحك الشخصية لا تدخل المستودع ولا Docker image أبداً.
